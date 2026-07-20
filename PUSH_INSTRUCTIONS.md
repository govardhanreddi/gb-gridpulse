# Push this repository to GitHub

## Repository details

- Repository name: `gb-gridpulse`
- Visibility: Public
- Description: `Big-data analytics for GB electricity demand, renewable generation and frequency stability.`
- Website: leave blank unless a live dashboard is deployed

Recommended topics, entered individually:

`python` `pyspark` `hadoop` `hive` `sql` `energy-analytics` `time-series` `machine-learning` `data-engineering`

## Windows PowerShell

From the extracted repository folder:

```powershell
git init
git add .
git commit -m "Build GB GridPulse energy analytics pipeline"
git branch -M main
git remote add origin https://github.com/govardhanreddi/gb-gridpulse.git
git push -u origin main
```

Create the empty public repository on GitHub before running `git remote add origin`. Do not ask GitHub to create another README or `.gitignore`.

## Verify before pushing

```powershell
python run_demo.py
pytest -q
git status
```

The runtime files under `outputs/`, official downloads under `data/raw/`, local Spark outputs under `data/processed/` and virtual environments are excluded by `.gitignore`.
