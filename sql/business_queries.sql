USE gb_gridpulse;

-- BQ1: How do peak demand and renewable contribution change by month?
SELECT
  year,
  month,
  ROUND(MAX(national_demand_mw), 1) AS peak_demand_mw,
  ROUND(AVG(renewable_share_proxy) * 100, 2) AS avg_renewable_share_pct,
  ROUND(MAX(net_demand_proxy_mw), 1) AS peak_net_demand_mw
FROM fact_demand
GROUP BY year, month
ORDER BY year, month;

-- BQ2: Which settlement periods create the highest net-demand pressure?
SELECT
  CAST(settlement_period AS INT) AS settlement_period,
  ROUND(AVG(net_demand_proxy_mw), 1) AS avg_net_demand_mw,
  ROUND(PERCENTILE_APPROX(net_demand_proxy_mw, 0.95), 1) AS p95_net_demand_mw,
  COUNT(*) AS observations
FROM fact_demand
GROUP BY CAST(settlement_period AS INT)
ORDER BY p95_net_demand_mw DESC;

-- BQ3: On which dates were there out-of-band frequency seconds?
SELECT
  event_date,
  COUNT(*) AS out_of_band_seconds,
  COUNT(DISTINCT event_id) AS consecutive_events,
  ROUND(MIN(frequency_hz), 3) AS minimum_frequency_hz,
  ROUND(MAX(frequency_hz), 3) AS maximum_frequency_hz,
  ROUND(MAX(frequency_deviation_hz), 3) AS maximum_deviation_hz
FROM fact_frequency_event
WHERE outside_statutory_band = TRUE
GROUP BY event_date
ORDER BY event_date;

-- BQ4: What is the event mix by direction?
SELECT
  event_direction,
  COUNT(*) AS out_of_band_seconds,
  COUNT(DISTINCT event_id) AS consecutive_events,
  ROUND(AVG(frequency_deviation_hz), 4) AS avg_deviation_hz
FROM fact_frequency_event
WHERE outside_statutory_band = TRUE
GROUP BY event_direction
ORDER BY out_of_band_seconds DESC;

-- BQ5: How does demand behave during low embedded-renewable periods?
SELECT
  year,
  month,
  ROUND(AVG(national_demand_mw), 1) AS avg_demand_mw,
  ROUND(AVG(net_demand_proxy_mw), 1) AS avg_net_demand_mw,
  ROUND(AVG(renewable_share_proxy) * 100, 2) AS avg_renewable_share_pct,
  COUNT(*) AS observations
FROM fact_demand
WHERE renewable_share_proxy < 0.15
GROUP BY year, month
ORDER BY year, month;
