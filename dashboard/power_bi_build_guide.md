# Power BI implementation specification

This repository does not claim to include a `.pbix` file. The following specification is designed so the dashboard can be built consistently from the curated Hive/Parquet marts.

## Data model

- `FactDemand`: import `fact_demand`.
- `FactFrequency`: import `fact_frequency_event`.
- `DailyEnergy`: import `mart_daily_energy`.
- `Date`: create a calendar table and relate it to settlement/event dates.

Use single-direction, one-to-many relationships from `Date` to the fact tables.

## Measures

```DAX
Peak Demand MW = MAX(FactDemand[national_demand_mw])

Average Demand MW = AVERAGE(FactDemand[national_demand_mw])

Average Renewable Share % =
DIVIDE(SUM(FactDemand[renewable_mw]), SUM(FactDemand[national_demand_mw]))

Peak Net Demand MW = MAX(FactDemand[net_demand_proxy_mw])

Out-of-Band Seconds =
CALCULATE(
    COUNTROWS(FactFrequency),
    FactFrequency[outside_statutory_band] = TRUE()
)

Frequency Events =
CALCULATE(
    DISTINCTCOUNT(FactFrequency[event_id]),
    FactFrequency[outside_statutory_band] = TRUE()
)

Minimum Frequency Hz = MIN(FactFrequency[frequency_hz])
Maximum Frequency Hz = MAX(FactFrequency[frequency_hz])
```

## Pages

### 1. Executive overview
- KPI cards: Peak Demand, Average Renewable Share, Peak Net Demand, Frequency Events.
- Line chart: daily peak and average demand.
- Line chart: daily renewable-share proxy.
- Commentary box stating that embedded wind and solar form a proxy, not total renewable generation.

### 2. Demand pressure
- Heat map: settlement period by weekday, colour by average net demand.
- Line chart: P95 net demand by settlement period.
- Slicers: year, month and weekday.

### 3. Frequency monitoring
- Timeline: frequency Hz with 49.5 and 50.5 reference lines.
- Event table: event ID, start, end, direction, duration and maximum deviation.
- Cards: out-of-band seconds and distinct events.

### 4. Forecast benchmark
- Import `outputs/forecast_results.csv` after running the benchmark.
- Plot actual, naive lag-1 and Random Forest predictions.
- Table: MAE and MAPE for each model.
- Display a visible “synthetic sample” warning until official data is used.

## Validation checklist

- Verify percentages are formatted as percentages, not decimals.
- Confirm date filters affect all pages.
- Check that exactly 49.5 and 50.5 Hz are not counted as outside the band.
- Reconcile dashboard row counts with Hive query outputs.
