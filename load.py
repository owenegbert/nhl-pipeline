"""
LOAD: read the raw JSON files from extract.py and load them into DuckDB.

Creates (or fully replaces) three tables in data/nhl.duckdb, schema "raw":
    raw.games          one row per finished game
    raw.plays          one row per play (event) in every game
    raw.roster_spots   one row per player per game

Transformation is kept to a minimum here on purpose: flatten the JSON,
keep the API's values as they are. Cleaning happens later in dbt (ELT).

Usage:
    python load.py
"""

import json
from pathlib import Path

import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/nhl.duckdb")


def name(obj):
    """NHL names come as {"default": "..."} objects."""
    return obj.get("default") if isinstance(obj, dict) else obj


def read_pbp_files():
    for path in sorted((RAW_DIR / "pbp").glob("*.json")):
        yield json.loads(path.read_text())


def build_tables():
    games, plays, roster = [], [], []

    for pbp in read_pbp_files():
        game_id = pbp.get("id")
        home = pbp.get("homeTeam", {})
        away = pbp.get("awayTeam", {})

        games.append({
            "game_id": game_id,
            "season": pbp.get("season"),
            "game_type": pbp.get("gameType"),
            "game_date": pbp.get("gameDate"),
            "game_state": pbp.get("gameState"),
            "home_team_id": home.get("id"),
            "home_team_abbrev": home.get("abbrev"),
            "home_score": home.get("score"),
            "away_team_id": away.get("id"),
            "away_team_abbrev": away.get("abbrev"),
            "away_score": away.get("score"),
        })

        for play in pbp.get("plays", []):
            details = play.get("details") or {}   # some plays have no details
            period = play.get("periodDescriptor") or {}
            plays.append({
                "game_id": game_id,
                "event_id": play.get("eventId"),
                "sort_order": play.get("sortOrder"),
                "type_code": play.get("typeCode"),
                "type_desc_key": play.get("typeDescKey"),
                "period_number": period.get("number"),
                "period_type": period.get("periodType"),
                "time_in_period": play.get("timeInPeriod"),
                "time_remaining": play.get("timeRemaining"),
                "situation_code": play.get("situationCode"),
                "home_team_defending_side": play.get("homeTeamDefendingSide"),
                "event_owner_team_id": details.get("eventOwnerTeamId"),
                "x_coord": details.get("xCoord"),
                "y_coord": details.get("yCoord"),
                "zone_code": details.get("zoneCode"),
                "shot_type": details.get("shotType"),
                "shooting_player_id": details.get("shootingPlayerId"),
                "scoring_player_id": details.get("scoringPlayerId"),
                "assist1_player_id": details.get("assist1PlayerId"),
                "goalie_in_net_id": details.get("goalieInNetId"),
            })

        for spot in pbp.get("rosterSpots", []):
            roster.append({
                "game_id": game_id,
                "player_id": spot.get("playerId"),
                "team_id": spot.get("teamId"),
                "first_name": name(spot.get("firstName")),
                "last_name": name(spot.get("lastName")),
                "position_code": spot.get("positionCode"),
            })

    return pd.DataFrame(games), pd.DataFrame(plays), pd.DataFrame(roster)


def load():
    games, plays, roster = build_tables()
    if games.empty:
        raise SystemExit("No play-by-play files found. Run extract.py first.")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table, df in [("games", games), ("plays", plays), ("roster_spots", roster)]:
        con.register("df", df)
        con.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM df")
        con.unregister("df")
        count = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchall()[0][0]
        print(f"raw.{table}: {count:,} rows")
    con.close()


if __name__ == "__main__":
    load()
