#!/usr/bin/env bash
set -euo pipefail

ROOT=/projects/gb_gridpulse

hdfs dfs -mkdir -p "$ROOT/raw/demand"
hdfs dfs -mkdir -p "$ROOT/raw/frequency"
hdfs dfs -mkdir -p "$ROOT/gold/fact_demand"
hdfs dfs -mkdir -p "$ROOT/gold/fact_frequency_event"
hdfs dfs -mkdir -p "$ROOT/gold/mart_daily_energy"
hdfs dfs -mkdir -p "$ROOT/exports"

hdfs dfs -put -f data/raw/demand_*.csv "$ROOT/raw/demand/"
hdfs dfs -put -f data/raw/frequency_*.csv "$ROOT/raw/frequency/"

hdfs dfs -ls -R "$ROOT"

cat <<'EOF'
Next command:
spark-submit src/spark_etl.py \
  --demand-input "hdfs:///projects/gb_gridpulse/raw/demand/*.csv" \
  --frequency-input "hdfs:///projects/gb_gridpulse/raw/frequency/*.csv" \
  --output-root "hdfs:///projects/gb_gridpulse/gold" \
  --summary-output "hdfs:///projects/gb_gridpulse/exports/daily_energy_summary"
EOF
