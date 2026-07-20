"""Demand-forecast benchmark for GB GridPulse.

The bundled metrics are illustrative because the repository sample is synthetic.
Use official NESO data before interpreting model performance operationally.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error

from transformations import normalise_demand

FEATURES = ["settlement_period", "day_of_week", "wind_mw", "solar_mw", "lag_1"]


def prepare_forecast_frame(frame: pd.DataFrame) -> pd.DataFrame:
    df = normalise_demand(frame)
    df = df.sort_values(["settlement_date", "settlement_period"]).copy()
    df["day_of_week"] = df["settlement_date"].dt.dayofweek
    df["lag_1"] = df["national_demand_mw"].shift(1)
    return df.dropna(subset=FEATURES + ["national_demand_mw"]).copy()


def evaluate_forecast(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = prepare_forecast_frame(frame)
    if len(df) < 20:
        raise ValueError("At least 20 valid rows are required for the forecast benchmark")

    split = max(int(len(df) * 0.8), 1)
    train, test = df.iloc[:split], df.iloc[split:].copy()
    if test.empty:
        raise ValueError("Time-based split produced no test rows")

    model = RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42)
    model.fit(train[FEATURES], train["national_demand_mw"])

    predictions = {
        "naive_lag_1": test["lag_1"].to_numpy(),
        "random_forest": model.predict(test[FEATURES]),
    }
    metric_rows = []
    for model_name, prediction in predictions.items():
        metric_rows.append({
            "model": model_name,
            "mae_mw": mean_absolute_error(test["national_demand_mw"], prediction),
            "mape_pct": mean_absolute_percentage_error(
                test["national_demand_mw"], prediction
            ) * 100,
            "test_rows": len(test),
        })

    results = test[[
        "settlement_date",
        "settlement_period",
        "national_demand_mw",
        "lag_1",
    ]].copy()
    results["naive_prediction_mw"] = np.round(predictions["naive_lag_1"], 1)
    results["random_forest_prediction_mw"] = np.round(predictions["random_forest"], 1)

    importance = pd.DataFrame({
        "feature": FEATURES,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)
    return pd.DataFrame(metric_rows), results, importance


def save_forecast_outputs(
    metrics: pd.DataFrame,
    results: pd.DataFrame,
    importance: pd.DataFrame,
    output_dir: str | Path,
) -> None:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(output / "forecast_metrics.csv", index=False)
    results.to_csv(output / "forecast_results.csv", index=False)
    importance.to_csv(output / "feature_importance.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(results))
    ax.plot(x, results["national_demand_mw"], label="Actual", linewidth=2)
    ax.plot(x, results["naive_prediction_mw"], label="Naive lag-1", linestyle="--")
    ax.plot(x, results["random_forest_prediction_mw"], label="Random forest", linestyle=":")
    ax.set_title("Illustrative demand forecast benchmark")
    ax.set_xlabel("Time-ordered test observation")
    ax.set_ylabel("Demand (MW)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output / "forecast_comparison.png", dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the GB GridPulse forecast benchmark")
    parser.add_argument("--input", default="data/sample/demand_sample.csv")
    parser.add_argument("--output", default="outputs")
    args = parser.parse_args()

    metrics, results, importance = evaluate_forecast(pd.read_csv(args.input))
    save_forecast_outputs(metrics, results, importance, args.output)
    print(metrics.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
