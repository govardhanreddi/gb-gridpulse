# Curated data dictionary

## `fact_demand`

| Field | Type | Meaning |
|---|---|---|
| settlement_date | date | Electricity settlement date |
| settlement_period | integer | Half-hour settlement period; clock-change days may contain 46 or 50 periods |
| national_demand_mw | double | NESO national demand (`ND`) in MW |
| transmission_demand_mw | double | Transmission system demand (`TSD`) in MW |
| wind_mw | double | Estimated embedded wind generation in MW |
| solar_mw | double | Estimated embedded solar generation in MW |
| pumped_storage_mw | double | Pump-storage pumping value where available |
| interconnector_flow_mw | double | Sum of available individual interconnector flow fields |
| renewable_mw | double | `wind_mw + solar_mw` |
| renewable_share_proxy | double | Embedded wind and solar divided by national demand |
| net_demand_proxy_mw | double | National demand minus embedded wind and solar |
| year | integer | Partition key derived from settlement date |
| month | integer | Partition key derived from settlement date |

## `fact_frequency_event`

| Field | Type | Meaning |
|---|---|---|
| timestamp_gmt | timestamp | Frequency observation timestamp in GMT/UTC |
| frequency_hz | double | Measured system frequency |
| frequency_deviation_hz | double | Absolute difference from 50 Hz |
| outside_statutory_band | boolean | True only below 49.5 Hz or above 50.5 Hz |
| event_direction | string | `low`, `high` or `within_band` |
| event_id | string | Identifier joining consecutive out-of-band seconds |
| event_date | date | Partition key derived from timestamp |

## Interpretation caveat

`renewable_share_proxy` covers only the embedded wind and embedded solar fields available in the demand data. It is not equivalent to the total renewable share of GB generation.
