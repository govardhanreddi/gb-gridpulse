"""Data-quality checks for sample and official NESO extracts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from transformations import normalise_demand, normalise_frequency


def validate_demand(path: str | Path) -> dict[str, int | float]:
    raw = pd.read_csv(path)
    df = normalise_demand(raw)

    invalid_dates = int(df["settlement_date"].isna().sum())
    invalid_periods = int((~df["settlement_period"].between(1, 50)).sum())
    non_positive_demand = int((df["national_demand_mw"] <= 0).sum())
    negative_generation = int(((df["wind_mw"] < 0) | (df["solar_mw"] < 0)).sum())
    duplicate_keys = int(df.duplicated(["settlement_date", "settlement_period"]).sum())

    checks = {
        "rows": len(df),
        "null_cells": int(df.isna().sum().sum()),
        "duplicate_settlement_keys": duplicate_keys,
        "invalid_dates": invalid_dates,
        "invalid_settlement_periods": invalid_periods,
        "non_positive_demand_rows": non_positive_demand,
        "negative_generation_rows": negative_generation,
        "max_settlement_period": int(df["settlement_period"].max()),
    }
    failures = {k: v for k, v in checks.items() if k in {
        "duplicate_settlement_keys",
        "invalid_dates",
        "invalid_settlement_periods",
        "non_positive_demand_rows",
        "negative_generation_rows",
    } and v}
    if failures:
        raise ValueError(f"Demand validation failed: {failures}")
    return checks


def validate_frequency(path: str | Path) -> dict[str, int | float]:
    raw = pd.read_csv(path)
    df = normalise_frequency(raw)
    duplicate_timestamps = int(df.duplicated(["timestamp_gmt"]).sum())
    invalid_timestamps = int(df["timestamp_gmt"].isna().sum())
    invalid_frequency = int(df["frequency_hz"].isna().sum())
    implausible_frequency = int((~df["frequency_hz"].between(45, 55)).sum())

    checks = {
        "rows": len(df),
        "duplicate_timestamps": duplicate_timestamps,
        "invalid_timestamps": invalid_timestamps,
        "invalid_frequency_values": invalid_frequency,
        "implausible_frequency_values": implausible_frequency,
        "outside_statutory_band_seconds": int(df["outside_statutory_band"].sum()),
        "minimum_frequency_hz": float(df["frequency_hz"].min()),
        "maximum_frequency_hz": float(df["frequency_hz"].max()),
    }
    failures = {k: v for k, v in checks.items() if k in {
        "duplicate_timestamps",
        "invalid_timestamps",
        "invalid_frequency_values",
        "implausible_frequency_values",
    } and v}
    if failures:
        raise ValueError(f"Frequency validation failed: {failures}")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate GB GridPulse inputs")
    parser.add_argument("--demand", default="data/sample/demand_sample.csv")
    parser.add_argument("--frequency", default="data/sample/frequency_sample.csv")
    parser.add_argument("--output", default="outputs/data_quality_report.json")
    args = parser.parse_args()

    result = {
        "demand": validate_demand(args.demand),
        "frequency": validate_frequency(args.frequency),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
