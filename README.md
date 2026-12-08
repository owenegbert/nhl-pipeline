# NHL Play-by-Play Data Pipeline

A daily pipeline that pulls NHL play-by-play data from the league's public API, loads it into DuckDB, models it with dbt, and runs on a schedule with Airflow. As of December 2026 it holds about 1,390 games and 434,000 play events, covering the full 2025-26 season plus the current season as games are played.

## Why I built this

I've spent about six years as an analyst in sales and revenue operations, mostly on the receiving end of data pipelines: querying Snowflake, building dashboards, and figuring out why a number looked off. I wanted to build the other side, the part that gets data in, cleans it up and makes sure it can be trusted before anyone looks at it.

I picked hockey because I played it from youth leagues through college, and I share Devils season tickets with my dad. It also helps to know the sport when you're checking whether the data is right. A shot from 150 feet or a game with 12 shot attempts doesn't look like a coding problem to most people, but it jumps out if you've played.

## How it works

```
NHL API  ->  extract.py  ->  raw JSON  ->  load.py  ->  DuckDB (raw)  ->  dbt (staging -> marts)  ->  tests
                         \___________________ scheduled daily by Airflow ___________________/
```

1. **Extract** (`extract.py`): calls the NHL's `score` endpoint for each day, keeps finished regular season and playoff games, and saves each game's play-by-play as raw JSON. It skips games already on disk, so it's safe to rerun.
2. **Load** (`load.py`): flattens the JSON into three tables: `raw.games`, `raw.plays` and `raw.roster_spots`. I kept transformation out of this step on purpose so the raw layer stays close to what the API sent.
3. **Transform** (`nhl_dbt/`): dbt models clean the raw tables and build the analysis tables.
4. **Test**: 31 dbt tests run on every build, plus a freshness check on the source data.
5. **Orchestrate** (`airflow/dags/nhl_daily.py`): Airflow runs extract, load, freshness check and dbt build every morning at 5 AM Eastern.

## Data model

| Model | Layer | One row per | Notes |
|---|---|---|---|
| `stg_games` | staging | game | Teams, final score, season, game type |
| `stg_plays` | staging | play | Every event in every game, with a `play_id` key |
| `stg_players` | staging | player | Most recent roster entry for each player |
| `fct_shots` | mart | unblocked shot attempt | Distance and angle to the net, strength state, goal flag |
| `fct_player_game` | mart | player per game | Shot attempts, shots on goal, goals, average shot distance |
| `dim_players` | mart | player | Name, position, position group |

A few things in `fct_shots` took some figuring out:

- **Which net was the shot aimed at?** The API gives x/y coordinates with the nets at x = 89 and x = -89, and a field saying which side the home team is defending that period. Teams switch ends every period, so the model uses that field and the shooting team to pick the right net before calculating distance and angle.
- **Strength state.** Each play has a four-digit `situationCode`: away goalie in net, away skaters, home skaters, home goalie in net. `1451` means the home team has a 5-on-4 power play. The model flips that to the shooting team's point of view and labels each shot 5v5, power play, shorthanded, empty net or other even strength.
- **Blocked shots are left out.** Their coordinates mark where the shot was blocked, not where it was taken.

## Checking the data against official stats

Passing tests doesn't mean the numbers are right, so I compared my 2025-26 goal totals to the official league leaders.

| Player | My first run | After the fix | Official |
|---|---|---|---|
| Nathan MacKinnon | 56 | 53 | 53 |
| Cole Caufield | 57 | 51 | 51 |

The first run was too high, which meant something was being counted that shouldn't be. Two things:

- **Shootout attempts.** They show up in the play-by-play as shots and goals, but they don't count toward player stats. They were also being labeled as power plays, since a shootout is one skater against no skaters on paper. Excluding the shootout period dropped the power play row by 816 shots and 270 goals.
- **Early playoff games.** My date range ran into April, so I added `game_type` to the models to filter to the regular season.

That comparison is now built into the tests (see below), so the same kind of problem should fail the build instead of waiting for me to notice.

## Tests and monitoring

On top of standard not-null, unique and relationship tests, I wrote checks based on things that can't happen in a real game:

- No team has more goals in `fct_shots` than its final score.
- Every game has at least 40 unblocked shot attempts. Fewer almost always means an incomplete download.
- No shot happens after its period ends.
- No shot is more than 200 feet from the net.
- Each player has one row per game in `fct_player_game`.

There's also a **source freshness** check: it warns if no new games have loaded in 3 days and fails after 6. To make sure the tests actually catch problems, I broke the data on purpose (lowered a final score, deleted plays, added an impossible timestamp) and confirmed each one failed.

## Scheduling and alerts

The Airflow DAG runs four tasks in order: `extract -> load -> check_freshness -> dbt_build`. If one fails, the rest don't run, so bad data never reaches the models.

- Each task retries twice, 5 minutes apart, before it counts as failed.
- After the final retry fails, a callback sends an alert to Slack, or a Mac notification if no Slack webhook is set.
- Each run pulls the last two days of games, so a missed run catches up on its own. `extract.py` skips games it already has, so there's no duplicate work.
- Only one run at a time, so two runs can't write to DuckDB at once.

## Problems I ran into

- **Airflow couldn't find my Python environment.** The DAG worked out the project folder by counting up from its own file location, and that broke because the file had ended up nested two folders too deep. I moved the file and changed the DAG to point at the project folder directly.
- **Airflow schedules in UTC.** A run I triggered manually at 11 PM Eastern counted as the next day, so it pulled a different day of games than I expected. That's part of why the extract now pulls a two-day window.
- **dbt was building my tests as models.** I had created the test files inside the `models` folder by accident. dbt treats any `.sql` file there as a model, so the tests ran as views and could never fail. I only caught it because a test I deliberately broke kept passing.

## Known limitations

- `load.py` rebuilds all raw tables every run. Fine for a couple of seasons, but it would get slow with more history.
- When a team pulls its goalie for an extra attacker, those shots are labeled power play even though it's 6-on-5.
- A few goals come through without coordinates, so per-player totals can be slightly below official numbers.
- The DAG assumes the project lives in `~/Downloads/nhl-pipeline`.
- Airflow runs locally in standalone mode, so scheduled runs only happen when my laptop is awake.
- The NHL API is undocumented and could change without notice.

## What I'd do next

- Load only new games instead of rebuilding everything (incremental loads).
- Add a Snowflake target so the same dbt project runs on DuckDB or Snowflake.
- Build an expected goals (xG) model on `fct_shots`.
- Add shift data to get time on ice and line combinations.
- Run `dbt build` in GitHub Actions on every push.
- Read the project path from an environment variable instead of hardcoding it.

## Running it

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python extract.py --start 2025-10-01 --end 2026-04-20
python load.py
cd nhl_dbt
dbt build
dbt source freshness
```

To run it on a schedule, install Airflow 3.4 in a separate environment, point it at this project's DAG folder and start it:

```bash
export AIRFLOW__CORE__DAGS_FOLDER="$HOME/Downloads/nhl-pipeline/airflow/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
airflow standalone
```

## Project structure

```
extract.py                   pull games from the NHL API
load.py                      load raw JSON into DuckDB
airflow/dags/nhl_daily.py    daily Airflow DAG with retries and alerts
nhl_dbt/
  models/staging/            cleaned versions of the raw tables
  models/marts/              fct_shots, fct_player_game, dim_players
  tests/                     hockey-specific data tests
```

## Data source

The NHL's public web API at `api-web.nhle.com`. It isn't officially documented; the community reference at https://github.com/Zmalski/NHL-API-Reference lists the endpoints. This is a personal, non-commercial project.