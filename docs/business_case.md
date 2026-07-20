# Business case

## Primary users

- Grid operations analysts
- Renewable integration teams
- Energy-market and flexibility analysts
- Reporting managers who need concise daily KPIs

## Decisions supported

- Identify dates and half-hour periods with high demand or net-demand pressure.
- Distinguish individual abnormal frequency seconds from sustained events.
- Review low-renewable conditions before reserve or flexibility planning.
- Compare a machine-learning benchmark with a transparent naive forecast.
- Supply traceable management outputs from curated marts instead of raw files.

## Success measures

| Measure | Evidence in repository |
|---|---|
| Official schema compatibility | Automated tests for NESO `ND/TSD` and `dtm/f` headings |
| Reproducible quality checks | JSON report and validation exceptions |
| Transparent model evaluation | Time-based split and lag-1 baseline comparison |
| Distributed data path | PySpark ETL, HDFS paths and Hive external tables |
| Executive communication | Excel report, screenshots and BI build specifications |

## Responsible interpretation

The project deliberately labels sample metrics as illustrative. A production recommendation would require multi-year official data, operational context, model monitoring and stakeholder validation.
