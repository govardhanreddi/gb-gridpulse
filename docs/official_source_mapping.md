# Official NESO source mapping

## Historic Demand Data

Source: https://www.neso.energy/data-portal/historic-demand-data

| Official heading | Curated heading | Handling |
|---|---|---|
| `SETTLEMENT_DATE` | `settlement_date` | Parsed to date |
| `SETTLEMENT_PERIOD` | `settlement_period` | Numeric validation from 1 to 50 |
| `ND` | `national_demand_mw` | Cast to double |
| `TSD` | `transmission_demand_mw` | Cast to double |
| `EMBEDDED_WIND_GENERATION` | `wind_mw` | Cast to double |
| `EMBEDDED_SOLAR_GENERATION` | `solar_mw` | Cast to double |
| `PUMP_STORAGE_PUMPING` | `pumped_storage_mw` | Optional; defaults to zero when absent |
| individual `*_FLOW` fields | `interconnector_flow_mw` | Numerically summed when a combined field is absent |

NESO describes `ND` as national demand and `TSD` as transmission system demand. Embedded wind and solar are estimates for generation connected to distribution networks.

## System Frequency Data

Source: https://www.neso.energy/data-portal/system-frequency-data

| Official heading | Curated heading | Handling |
|---|---|---|
| `dtm` | `timestamp_gmt` | Parsed to timestamp |
| `f` | `frequency_hz` | Cast to double |

NESO publishes these files at one-second resolution. The project marks values strictly below 49.5 Hz or above 50.5 Hz as outside the statutory band; values exactly on the boundaries are not marked outside.
