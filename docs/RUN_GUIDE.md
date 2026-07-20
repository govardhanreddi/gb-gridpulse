# Run guide

## 1. Local demonstration

The local demo uses the bundled synthetic sample files and does not require Spark.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run_demo.py
pytest -q
```

Expected output includes a data-quality JSON report, daily energy summary, event-level frequency summary, forecast comparison, feature importance and charts under `outputs/`.

## 2. Inspect official NESO resources

```powershell
python src/download_data.py --years 2025 2026 --frequency-limit 1 --list-only
```

The one-second frequency resources are large, so the downloader limits them by default.

## 3. Download official data

```powershell
python src/download_data.py --years 2025 2026 --frequency-limit 1
```

Files are written under `data/raw/`, which is excluded from Git.

## 4. Validate a downloaded file locally

```powershell
python src/validate_data.py `
  --demand "data/raw/<demand-file>.csv" `
  --frequency "data/raw/<frequency-file>.csv"
```

The validator accepts the official NESO headings and maps them to the repository schema.

## 5. Run Spark locally

```powershell
spark-submit src/spark_etl.py `
  --demand-input "data/raw/demand_*.csv" `
  --frequency-input "data/raw/frequency_*.csv" `
  --output-root "data/processed"
```

## 6. Run on HDFS

Execute `sql/hdfs_commands.sh`, then:

```bash
spark-submit src/spark_etl.py \
  --demand-input "hdfs:///projects/gb_gridpulse/raw/demand/*.csv" \
  --frequency-input "hdfs:///projects/gb_gridpulse/raw/frequency/*.csv" \
  --output-root "hdfs:///projects/gb_gridpulse/gold" \
  --summary-output "hdfs:///projects/gb_gridpulse/exports/daily_energy_summary"
```

## 7. Register Hive tables

```bash
hive -f sql/hive_schema.sql
hive -f sql/business_queries.sql
```

## 8. R diagnostics

```bash
Rscript r/time_series_validation.R
```

## 9. BI implementation

Use the curated Parquet/Hive data rather than the raw CSV files. The exact pages, measures and visual validation checks are documented under `dashboard/`.
