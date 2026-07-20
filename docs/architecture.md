# Architecture

```mermaid
flowchart TB
    subgraph Source
      A[NESO Historic Demand CSV]
      B[NESO One-second Frequency CSV]
    end
    subgraph Ingestion
      C[Python CKAN downloader]
      D[HDFS raw/demand]
      E[HDFS raw/frequency]
    end
    subgraph Processing
      F[PySpark schema normalisation]
      G[Demand features]
      H[Frequency event features]
    end
    subgraph Storage
      I[Parquet fact_demand year/month]
      J[Parquet fact_frequency_event event_date]
      K[Parquet mart_daily_energy year/month]
      L[Hive external tables]
    end
    subgraph Analytics
      M[HiveQL business queries]
      N[Python forecast benchmark]
      O[R diagnostics]
      P[BI specifications]
      Q[Excel management report]
    end

    A --> C --> D --> F
    B --> C --> E --> F
    F --> G --> I --> L --> M
    F --> H --> J --> L
    I --> K --> P
    I --> N --> Q
    I --> O --> Q
```

## Zone design

| Zone | Path | Purpose |
|---|---|---|
| Raw demand | `/projects/gb_gridpulse/raw/demand` | Immutable official demand CSV files |
| Raw frequency | `/projects/gb_gridpulse/raw/frequency` | Immutable one-second frequency CSV files |
| Gold demand | `/projects/gb_gridpulse/gold/fact_demand` | Partitioned demand fact table |
| Gold frequency | `/projects/gb_gridpulse/gold/fact_frequency_event` | Partitioned second-level frequency table |
| Gold daily mart | `/projects/gb_gridpulse/gold/mart_daily_energy` | Dashboard-ready daily aggregate |
| Exports | `/projects/gb_gridpulse/exports` | Optional CSV extracts for downstream tools |

## Warehouse entities

- `fact_demand`: one row per settlement date and settlement period.
- `fact_frequency_event`: one row per frequency second, with event flags and event IDs.
- `mart_daily_energy`: one row per date for management reporting.

The date and settlement-period attributes remain in the fact table for this compact portfolio implementation. A larger production warehouse could separate conformed dimensions.
