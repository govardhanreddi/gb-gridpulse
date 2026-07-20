CREATE DATABASE IF NOT EXISTS gb_gridpulse;
USE gb_gridpulse;

CREATE EXTERNAL TABLE IF NOT EXISTS fact_demand (
  settlement_date DATE,
  settlement_period DOUBLE,
  national_demand_mw DOUBLE,
  transmission_demand_mw DOUBLE,
  wind_mw DOUBLE,
  solar_mw DOUBLE,
  pumped_storage_mw DOUBLE,
  interconnector_flow_mw DOUBLE,
  renewable_mw DOUBLE,
  renewable_share_proxy DOUBLE,
  net_demand_proxy_mw DOUBLE
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION '/projects/gb_gridpulse/gold/fact_demand';

CREATE EXTERNAL TABLE IF NOT EXISTS fact_frequency_event (
  timestamp_gmt TIMESTAMP,
  frequency_hz DOUBLE,
  frequency_deviation_hz DOUBLE,
  outside_statutory_band BOOLEAN,
  event_direction STRING,
  event_id STRING
)
PARTITIONED BY (event_date DATE)
STORED AS PARQUET
LOCATION '/projects/gb_gridpulse/gold/fact_frequency_event';

CREATE EXTERNAL TABLE IF NOT EXISTS mart_daily_energy (
  settlement_date DATE,
  peak_demand_mw DOUBLE,
  avg_demand_mw DOUBLE,
  avg_renewable_share DOUBLE,
  peak_net_demand_mw DOUBLE
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION '/projects/gb_gridpulse/gold/mart_daily_energy';

MSCK REPAIR TABLE fact_demand;
MSCK REPAIR TABLE fact_frequency_event;
MSCK REPAIR TABLE mart_daily_energy;
