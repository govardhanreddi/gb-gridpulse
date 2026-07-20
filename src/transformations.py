"""Reusable schema normalisation and feature engineering for GB GridPulse.

The functions accept both the repository's portable sample schema and the
column names published in NESO Historic Demand and System Frequency CSV files.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

import numpy as np
import pandas as pd

DEMAND_ALIASES = {
    "settlement_date": ("settlement_date", "settlementdate"),
    "settlement_period": ("settlement_period", "settlementperiod"),
    "national_demand_mw": ("national_demand_mw", "nd"),
    "transmission_demand_mw": ("transmission_demand_mw", "tsd"),
    "wind_mw": ("wind_mw", "embedded_wind_generation"),
    "solar_mw": ("solar_mw", "embedded_solar_generation"),
    "pumped_storage_mw": (
        "pumped_storage_mw",
        "pump_storage_pumping",
        "pumped_storage_pumping",
    ),
    "interconnector_flow_mw": ("interconnector_flow_mw",),
}

FREQUENCY_ALIASES = {
    "timestamp_gmt": ("timestamp_gmt", "dtm", "timestamp", "datetime"),
    "frequency_hz": ("frequency_hz", "f", "frequency"),
}

REQUIRED_DEMAND_COLUMNS = {
    "settlement_date",
    "settlement_period",
    "national_demand_mw",
    "wind_mw",
    "solar_mw",
}
REQUIRED_FREQUENCY_COLUMNS = {"timestamp_gmt", "frequency_hz"}


def canonical_column_name(name: str) -> str:
    """Convert a source heading to lowercase snake_case."""
    value = re.sub(r"[^a-zA-Z0-9]+", "_", str(name).strip()).strip("_")
    return value.lower()


def _rename_aliases(frame: pd.DataFrame, aliases: dict[str, Iterable[str]]) -> pd.DataFrame:
    df = frame.copy()
    df.columns = [canonical_column_name(c) for c in df.columns]
    rename_map: dict[str, str] = {}
    for target, candidates in aliases.items():
        if target in df.columns:
            continue
        for candidate in candidates:
            candidate = canonical_column_name(candidate)
            if candidate in df.columns:
                rename_map[candidate] = target
                break
    return df.rename(columns=rename_map)


def normalise_demand(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalise a sample or official NESO demand frame to the project schema."""
    df = _rename_aliases(frame, DEMAND_ALIASES)

    missing = REQUIRED_DEMAND_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing demand columns after normalisation: {sorted(missing)}")

    # Official files publish several individual interconnector *_FLOW fields.
    if "interconnector_flow_mw" not in df.columns:
        flow_columns = [
            c for c in df.columns
            if c.endswith("_flow") and c not in {"interconnector_flow_mw"}
        ]
        if flow_columns:
            numeric_flows = df[flow_columns].apply(pd.to_numeric, errors="coerce").fillna(0)
            df["interconnector_flow_mw"] = numeric_flows.sum(axis=1)
        else:
            df["interconnector_flow_mw"] = 0.0

    if "transmission_demand_mw" not in df.columns:
        df["transmission_demand_mw"] = df["national_demand_mw"]
    if "pumped_storage_mw" not in df.columns:
        df["pumped_storage_mw"] = 0.0

    # Parse ISO dates first, then fall back to day-first mixed source formats.
    parsed_dates = pd.to_datetime(
        df["settlement_date"], errors="coerce", format="%Y-%m-%d"
    )
    unresolved = parsed_dates.isna()
    if unresolved.any():
        parsed_dates.loc[unresolved] = pd.to_datetime(
            df.loc[unresolved, "settlement_date"],
            errors="coerce",
            format="mixed",
            dayfirst=True,
        )
    df["settlement_date"] = parsed_dates.dt.normalize()

    numeric_columns = [
        "settlement_period",
        "national_demand_mw",
        "transmission_demand_mw",
        "wind_mw",
        "solar_mw",
        "pumped_storage_mw",
        "interconnector_flow_mw",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["renewable_mw"] = df["wind_mw"].fillna(0) + df["solar_mw"].fillna(0)
    demand_positive = df["national_demand_mw"] > 0
    df["renewable_share_proxy"] = np.where(
        demand_positive,
        df["renewable_mw"] / df["national_demand_mw"],
        np.nan,
    )
    df["net_demand_proxy_mw"] = df["national_demand_mw"] - df["renewable_mw"]
    df["year"] = df["settlement_date"].dt.year.astype("Int64")
    df["month"] = df["settlement_date"].dt.month.astype("Int64")

    preferred = [
        "settlement_date",
        "settlement_period",
        "national_demand_mw",
        "transmission_demand_mw",
        "wind_mw",
        "solar_mw",
        "pumped_storage_mw",
        "interconnector_flow_mw",
        "renewable_mw",
        "renewable_share_proxy",
        "net_demand_proxy_mw",
        "year",
        "month",
    ]
    extras = [c for c in df.columns if c not in preferred]
    return df[preferred + extras]


def normalise_frequency(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalise sample or official NESO frequency columns and flag band breaches."""
    df = _rename_aliases(frame, FREQUENCY_ALIASES)
    missing = REQUIRED_FREQUENCY_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing frequency columns after normalisation: {sorted(missing)}")

    df["timestamp_gmt"] = pd.to_datetime(df["timestamp_gmt"], errors="coerce", utc=True)
    df["frequency_hz"] = pd.to_numeric(df["frequency_hz"], errors="coerce")
    df = df.sort_values("timestamp_gmt").reset_index(drop=True)

    df["frequency_deviation_hz"] = (df["frequency_hz"] - 50.0).abs()
    df["outside_statutory_band"] = (
        (df["frequency_hz"] < 49.5) | (df["frequency_hz"] > 50.5)
    )
    df["event_direction"] = np.select(
        [df["frequency_hz"] < 49.5, df["frequency_hz"] > 50.5],
        ["low", "high"],
        default="within_band",
    )
    df["event_date"] = df["timestamp_gmt"].dt.date

    # Group consecutive out-of-band seconds into sequential operational events.
    previous_state = df["outside_statutory_band"].shift(fill_value=False)
    event_start = df["outside_statutory_band"] & ~previous_state
    sequence = event_start.cumsum()
    df["event_id"] = np.where(
        df["outside_statutory_band"],
        "EVT-" + sequence.astype(str).str.zfill(6),
        pd.NA,
    )
    return df


def summarise_daily_energy(demand: pd.DataFrame) -> pd.DataFrame:
    """Create a daily decision mart from a normalised demand frame."""
    return (
        demand.groupby("settlement_date", as_index=False)
        .agg(
            peak_demand_mw=("national_demand_mw", "max"),
            avg_demand_mw=("national_demand_mw", "mean"),
            avg_renewable_share=("renewable_share_proxy", "mean"),
            peak_net_demand_mw=("net_demand_proxy_mw", "max"),
        )
        .sort_values("settlement_date")
    )


def summarise_frequency_events(frequency: pd.DataFrame) -> pd.DataFrame:
    """Collapse consecutive out-of-band seconds into event-level records."""
    events = frequency.loc[frequency["outside_statutory_band"]].copy()
    columns = [
        "event_id",
        "event_direction",
        "event_start_gmt",
        "event_end_gmt",
        "duration_seconds",
        "minimum_frequency_hz",
        "maximum_frequency_hz",
        "maximum_deviation_hz",
    ]
    if events.empty:
        return pd.DataFrame(columns=columns)

    summary = (
        events.groupby(["event_id", "event_direction"], as_index=False)
        .agg(
            event_start_gmt=("timestamp_gmt", "min"),
            event_end_gmt=("timestamp_gmt", "max"),
            duration_seconds=("timestamp_gmt", "size"),
            minimum_frequency_hz=("frequency_hz", "min"),
            maximum_frequency_hz=("frequency_hz", "max"),
            maximum_deviation_hz=("frequency_deviation_hz", "max"),
        )
        .sort_values("event_start_gmt")
    )
    return summary[columns]
