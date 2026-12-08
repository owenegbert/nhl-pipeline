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

python extract.py --start 2025-10-07 --end 2026-04-20
python load.py
cd nhl_dbt && dbt build
```

## Data Validation

Validation: Compared 2025–26 goal totals with official NHL stats. The first run was too high (Caufield 57 vs. 51 official) because shootout attempts and early playoff games were included. After excluding shootouts and filtering to regular-season games, MacKinnon (53) and Caufield (51) match official totals exactly.

the DAG now assumes the project lives in ~/Downloads/nhl-pipeline. If you move the folder, update that one line. A production setup would read the path from an Airflow Variable or an environment variable instead, which is worth adding to your "What I'd do next" list.



## Data source

The NHL's public web API (`api-web.nhle.com`). It is undocumented and can change without notice. The community reference at https://github.com/Zmalski/NHL-API-Reference lists the endpoints. NHL terms allow non-commercial, personal use.
