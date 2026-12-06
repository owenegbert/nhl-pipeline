# NHL Game Data Pipeline

An end-to-end data pipeline for NHL play-by-play data: extract from the public NHL API, load into a warehouse, transform and test with dbt, and orchestrate with Airflow.

> Work in progress. Rewrite this README as you build: what it does, how to run it, what you learned.

## Pipeline

1. **Extract** (`extract.py`): pulls finished games and their play-by-play from `api-web.nhle.com`, saving raw JSON.
2. **Load** (`load.py`): flattens the JSON into `raw.games`, `raw.plays` and `raw.roster_spots` in DuckDB.
3. **Transform** (`nhl_dbt/`): dbt models clean the raw tables and build `fct_shots`, one row per unblocked shot with distance and angle to the net.
4. **Test**: dbt tests check keys, relationships and impossible values.
5. **Orchestrate**: Airflow DAG (coming in Phase 5).

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python extract.py --start 2026-11-01 --end 2026-11-07
python load.py
cd nhl_dbt && dbt build
```

## Data source

The NHL's public web API (`api-web.nhle.com`). It is undocumented and can change without notice. The community reference at https://github.com/Zmalski/NHL-API-Reference lists the endpoints. NHL terms allow non-commercial, personal use.
