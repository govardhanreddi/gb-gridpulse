# Technology evidence matrix

This file distinguishes implemented components from specifications so the portfolio remains accurate.

| Technology | Status | Repository evidence |
|---|---|---|
| Python | Implemented | `src/*.py`, `run_demo.py` |
| pandas / NumPy | Implemented | Local transformations and summaries |
| scikit-learn | Implemented | `src/analytics.py` |
| PySpark | Implemented in code | `src/spark_etl.py` |
| Hadoop HDFS | Command workflow included | `sql/hdfs_commands.sh` |
| Hive | Schema and queries included | `sql/*.sql` |
| R | Implemented in script | `r/time_series_validation.R` |
| Jupyter | Implemented | `notebooks/01_exploration.ipynb` |
| Excel | Implemented | `reports/GB_GridPulse_Portfolio_Report.xlsx` |
| Power BI | Build specification only | `dashboard/power_bi_build_guide.md` |
| Tableau | Build specification only | `dashboard/tableau_build_guide.md` |
| DbSchema | Not claimed | Warehouse model is documented with Mermaid instead |

For a CV, use wording such as “developed PySpark ETL code and Hive warehouse definitions” unless you also add cluster execution logs or screenshots.
