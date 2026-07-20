"""Run the complete lightweight GB GridPulse demonstration pipeline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from analytics import evaluate_forecast, save_forecast_outputs
from transformations import (
    normalise_demand,
    normalise_frequency,
    summarise_daily_energy,
    summarise_frequency_events,
)
from validate_data import validate_demand, validate_frequency


def main() -> None:
    output = ROOT / "outputs"
    output.mkdir(exist_ok=True)

    demand_path = ROOT / "data/sample/demand_sample.csv"
    frequency_path = ROOT / "data/sample/frequency_sample.csv"

    quality = {
        "demand": validate_demand(demand_path),
        "frequency": validate_frequency(frequency_path),
        "sample_data_notice": "Synthetic demonstration data; not operational performance evidence.",
    }
    (output / "data_quality_report.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")

    demand = normalise_demand(pd.read_csv(demand_path))
    frequency = normalise_frequency(pd.read_csv(frequency_path))
    daily = summarise_daily_energy(demand)
    events = summarise_frequency_events(frequency)

    daily.to_csv(output / "daily_energy_summary.csv", index=False)
    events.to_csv(output / "frequency_event_summary.csv", index=False)

    metrics, forecast_results, importance = evaluate_forecast(pd.read_csv(demand_path))
    save_forecast_outputs(metrics, forecast_results, importance, output)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(daily["settlement_date"], daily["peak_demand_mw"], marker="o", label="Peak demand")
    ax.plot(daily["settlement_date"], daily["avg_demand_mw"], marker="o", label="Average demand")
    ax.set_title("Synthetic sample demand trend")
    ax.set_xlabel("Settlement date")
    ax.set_ylabel("Demand (MW)")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output / "daily_demand_trend.png", dpi=160)
    plt.close(fig)

    print("GB GridPulse demo completed")
    print(f"Demand rows validated: {quality['demand']['rows']}")
    print(f"Frequency rows validated: {quality['frequency']['rows']}")
    print(f"Out-of-band seconds: {quality['frequency']['outside_statutory_band_seconds']}")
    print(f"Consecutive frequency events: {len(events)}")
    print("\nIllustrative forecast benchmark:")
    print(metrics.round(3).to_string(index=False))
    print(f"\nOutputs written to: {output}")


if __name__ == "__main__":
    main()
