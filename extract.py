"""
EXTRACT: pull finished NHL games and their play-by-play from the public NHL API.

Saves raw JSON files exactly as the API returns them:
    data/raw/scores/<date>.json     one file per day (list of games)
    data/raw/pbp/<game_id>.json     one file per finished game (every play)

Safe to re-run: games already downloaded are skipped.

Usage:
    python extract.py                                  # yesterday's games
    python extract.py --start 2026-11-01 --end 2026-11-07
"""

import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path

import requests

BASE_URL = "https://api-web.nhle.com/v1"
RAW_DIR = Path("data/raw")
FINISHED_STATES = {"OFF", "FINAL"}   # gameState values for completed games
GAME_TYPES = {2, 3}                  # 2 = regular season, 3 = playoffs
PAUSE_SECONDS = 0.5                  # be polite: no published rate limit

session = requests.Session()
session.headers["User-Agent"] = "nhl-pipeline (personal portfolio project)"


def get_json(path: str, retries: int = 3) -> dict:
    """GET a path from the NHL API and return parsed JSON, retrying on server errors."""
    url = f"{BASE_URL}/{path}"
    for attempt in range(1, retries + 1):
        resp = session.get(url, timeout=20)  # requests follows redirects by default
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            wait = 2 ** attempt
            print(f"  {resp.status_code} from {url}, retrying in {wait}s")
            time.sleep(wait)
            continue
        # A 404 comes back as an HTML page, so fail loudly instead of parsing it
        raise RuntimeError(f"GET {url} failed with HTTP {resp.status_code}")
    raise RuntimeError(f"GET {url} failed after {retries} attempts")


def save_json(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def extract(start: date, end: date) -> None:
    new_games = 0
    skipped = 0
    for day in daterange(start, end):
        scores = get_json(f"score/{day.isoformat()}")
        save_json(scores, RAW_DIR / "scores" / f"{day.isoformat()}.json")

        for game in scores.get("games", []):
            if game.get("gameType") not in GAME_TYPES:
                continue
            if game.get("gameState") not in FINISHED_STATES:
                continue

            pbp_path = RAW_DIR / "pbp" / f"{game['id']}.json"
            if pbp_path.exists():
                skipped += 1
                continue

            pbp = get_json(f"gamecenter/{game['id']}/play-by-play")
            save_json(pbp, pbp_path)
            new_games += 1
            time.sleep(PAUSE_SECONDS)

        print(f"{day}: {len(scores.get('games', []))} games listed")

    print(f"Done. {new_games} new games downloaded, {skipped} already on disk.")


def parse_args():
    yesterday = date.today() - timedelta(days=1)
    parser = argparse.ArgumentParser(description="Download NHL play-by-play data.")
    parser.add_argument("--start", type=date.fromisoformat, default=yesterday)
    parser.add_argument("--end", type=date.fromisoformat, default=None)
    args = parser.parse_args()
    args.end = args.end or args.start
    return args


if __name__ == "__main__":
    args = parse_args()
    extract(args.start, args.end)
