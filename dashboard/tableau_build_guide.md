# Tableau operational-dashboard specification

This repository does not claim to include a Tableau workbook. Use the following build specification with curated data.

## Data sources

- `fact_demand`
- `fact_frequency_event`
- `mart_daily_energy`

## Calculated fields

```text
Renewable Share % = SUM([renewable_mw]) / SUM([national_demand_mw])

Band Status =
IF [frequency_hz] < 49.5 THEN "Low"
ELSEIF [frequency_hz] > 50.5 THEN "High"
ELSE "Within band"
END
```

## Worksheets

1. Half-hour demand heat map
2. Daily peak-demand line
3. Renewable-share proxy line
4. Net-demand pressure by settlement period
5. Frequency deviation timeline
6. Frequency-event detail table
7. Forecast actual-versus-predicted comparison

## Dashboard actions

- Date selection filters all operational views.
- Selecting a frequency event highlights its seconds on the timeline.
- Settlement-period selection filters demand and renewable views.

## Quality checks

- Add 49.5 and 50.5 reference lines.
- Keep demand (MW) and renewable share (%) on separate axes or charts.
- Show a data-source and synthetic-sample disclaimer in the footer.
