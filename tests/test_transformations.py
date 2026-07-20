import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from transformations import (
    normalise_demand,
    normalise_frequency,
    summarise_frequency_events,
)
from validate_data import validate_demand


def test_official_demand_columns_are_mapped_and_flows_summed():
    raw = pd.DataFrame({
        "SETTLEMENT_DATE": ["01/01/2025"],
        "SETTLEMENT_PERIOD": [1],
        "ND": [30000],
        "TSD": [31000],
        "EMBEDDED_WIND_GENERATION": [4000],
        "EMBEDDED_SOLAR_GENERATION": [1000],
        "PUMP_STORAGE_PUMPING": [200],
        "IFA_FLOW": [500],
        "BRITNED_FLOW": [-100],
    })
    result = normalise_demand(raw)
    assert result.loc[0, "national_demand_mw"] == 30000
    assert result.loc[0, "interconnector_flow_mw"] == 400
    assert result.loc[0, "renewable_mw"] == 5000
    assert result.loc[0, "renewable_share_proxy"] == pytest.approx(1 / 6)


def test_official_frequency_columns_are_mapped():
    raw = pd.DataFrame({"dtm": ["2025-01-01 00:00:00"], "f": [49.9]})
    result = normalise_frequency(raw)
    assert result.loc[0, "frequency_hz"] == 49.9
    assert not bool(result.loc[0, "outside_statutory_band"])


def test_statutory_boundaries_are_not_flagged_as_outside():
    raw = pd.DataFrame({
        "timestamp_gmt": pd.date_range("2025-01-01", periods=4, freq="s"),
        "frequency_hz": [49.5, 50.5, 49.49, 50.51],
    })
    result = normalise_frequency(raw)
    assert result["outside_statutory_band"].tolist() == [False, False, True, True]


def test_consecutive_seconds_are_collapsed_into_events():
    raw = pd.DataFrame({
        "timestamp_gmt": pd.date_range("2025-01-01", periods=5, freq="s"),
        "frequency_hz": [50.0, 49.4, 49.3, 50.0, 50.6],
    })
    result = summarise_frequency_events(normalise_frequency(raw))
    assert len(result) == 2
    assert result["duration_seconds"].tolist() == [2, 1]


def test_sample_renewable_share_is_non_negative():
    raw = pd.read_csv("data/sample/demand_sample.csv")
    result = normalise_demand(raw)
    assert result["renewable_share_proxy"].ge(0).all()


def test_validation_accepts_clock_change_period_50(tmp_path):
    path = tmp_path / "demand.csv"
    pd.DataFrame({
        "settlement_date": ["2025-10-26"],
        "settlement_period": [50],
        "national_demand_mw": [30000],
        "wind_mw": [3000],
        "solar_mw": [0],
    }).to_csv(path, index=False)
    report = validate_demand(path)
    assert report["max_settlement_period"] == 50


def test_validation_rejects_period_above_50(tmp_path):
    path = tmp_path / "bad_demand.csv"
    pd.DataFrame({
        "settlement_date": ["2025-10-26"],
        "settlement_period": [51],
        "national_demand_mw": [30000],
        "wind_mw": [3000],
        "solar_mw": [0],
    }).to_csv(path, index=False)
    with pytest.raises(ValueError, match="invalid_settlement_periods"):
        validate_demand(path)
