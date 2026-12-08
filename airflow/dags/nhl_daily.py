"""
Daily NHL pipeline: pull the last two days of games, load them into DuckDB,
check the data is fresh, then rebuild and test the dbt models.

Runs every morning at 5:00 AM Eastern (10:00 UTC).
If any task fails after its retries, notify_failure sends an alert.
"""

import json
import os
import subprocess
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag

PROJECT = Path.home() / "Downloads" / "nhl-pipeline"
PYTHON = PROJECT / ".venv" / "bin" / "python"
DBT = PROJECT / ".venv" / "bin" / "dbt"


def notify_failure(context):
    """Alert when a task fails for good: Slack if a webhook is set, else a Mac notification."""
    ti = context["ti"]
    message = f"NHL pipeline failed: task '{ti.task_id}' in run {context['run_id']}. Check the Airflow logs."

    webhook = os.environ.get("SLACK_WEBHOOK_URL")
    if webhook:
        request = urllib.request.Request(
            webhook,
            data=json.dumps({"text": message}).encode(),
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=10)
    else:
        subprocess.run(
            ["osascript", "-e", f'display notification "{message}" with title "Airflow: nhl_daily"'],
            check=False,
        )


default_args = {
    "retries": 2,                         # try a failed task two more times
    "retry_delay": timedelta(minutes=5),  # wait 5 minutes between tries
    "on_failure_callback": notify_failure,  # alert only after the last retry fails
}


@dag(
    dag_id="nhl_daily",
    schedule="0 10 * * *",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["nhl"],
)
def nhl_daily():
    extract = BashOperator(
        task_id="extract",
        cwd=str(PROJECT),
        bash_command=f'"{PYTHON}" extract.py --start ' + "{{ macros.ds_add(ds, -2) }} --end {{ macros.ds_add(ds, -1) }}",
    )

    load = BashOperator(
        task_id="load",
        cwd=str(PROJECT),
        bash_command=f'"{PYTHON}" load.py',
    )

    check_freshness = BashOperator(
        task_id="check_freshness",
        cwd=str(PROJECT / "nhl_dbt"),
        bash_command=f'"{DBT}" source freshness',
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd=str(PROJECT / "nhl_dbt"),
        bash_command=f'"{DBT}" build',
    )

    extract >> load >> check_freshness >> dbt_build


nhl_daily()