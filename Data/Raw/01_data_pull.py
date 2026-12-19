"""
F1 data pull (2019-2024) using FastF1
-------------------------------------
- Resumable: skips rounds already saved in the CSV
- Saves after every round, so nothing is lost if it stops
- Waits and retries automatically when the API rate limit (500 calls/h) is hit

Place this file anywhere inside your project. It expects:
    f1-project/Data/Raw/01_data_pull.py   (this file)
and writes to:
    f1-project/Data/Raw/f1_raw_results.csv
"""

import os
import shutil
import time

import fastf1
import pandas as pd
from fastf1.exceptions import RateLimitExceededError

# ------------------------------------------------------------------ settings
YEARS = range(2019, 2025)      # 2019 ... 2024
WAIT_MIN = 10                  # minutes to wait when rate limited
SLEEP_BETWEEN_ROUNDS = 1       # seconds, be gentle with the API

# Old file from your first run (copied automatically if no CSV exists yet)
OLD_CSV = r"C:\Users\hi\OneDrive\Desktop\m\New folder\f1_raw_results.csv"

# ------------------------------------------------------------------- paths
HERE = os.path.dirname(os.path.abspath(__file__))
# project root = 2 levels above Data/Raw  ->  f1-project/
BASE = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(BASE, "f1_cache")
OUT = os.path.join(HERE, "f1_raw_results.csv")

os.makedirs(CACHE, exist_ok=True)
fastf1.Cache.enable_cache(CACHE)

print("Project root :", BASE)
print("Cache folder :", CACHE)
print("Saving to    :", OUT)

# Reuse the data you already pulled, if it is not in place yet
if not os.path.exists(OUT) and os.path.exists(OLD_CSV):
    shutil.copy(OLD_CSV, OUT)
    print("Copied your existing CSV into the project folder.")

# ----------------------------------------------------------- load existing
if os.path.exists(OUT):
    raw = pd.read_csv(OUT)
else:
    raw = pd.DataFrame()

done = set(zip(raw["Year"], raw["Round"])) if len(raw) else set()
print(f"Already have {len(done)} rounds\n")


# ----------------------------------------------------------------- helpers
def with_retry(fn):
    """Call fn(); if the API rate limit is hit, wait and try again."""
    while True:
        try:
            return fn()
        except RateLimitExceededError:
            print(f"  Rate limit hit. Waiting {WAIT_MIN} min, then resuming...")
            time.sleep(WAIT_MIN * 60)


def pull_round(year, rnd):
    """Download race + qualifying for one round and merge them."""
    race = fastf1.get_session(year, rnd, "R")
    race.load(laps=False, telemetry=False, weather=False, messages=False)

    quali = fastf1.get_session(year, rnd, "Q")
    quali.load(laps=False, telemetry=False, weather=False, messages=False)

    r = race.results.drop(columns=["Q1", "Q2", "Q3"], errors="ignore").copy()
    q = quali.results[["Abbreviation", "Position", "Q1", "Q2", "Q3"]].rename(
        columns={"Position": "QualiPosition"}
    )
    m = r.merge(q, on="Abbreviation", how="left")

    m["Year"] = year
    m["Round"] = rnd
    m["EventName"] = race.event["EventName"]
    m["Country"] = race.event["Country"]
    return m.drop(columns=["HeadshotUrl"], errors="ignore")


# -------------------------------------------------------------------- main
failed = []

try:
    for year in YEARS:
        schedule = with_retry(
            lambda: fastf1.get_event_schedule(year, include_testing=False)
        )

        for rnd in schedule["RoundNumber"]:
            rnd = int(rnd)

            if (year, rnd) in done:
                continue

            try:
                m = with_retry(lambda: pull_round(year, rnd))
                raw = pd.concat([raw, m], ignore_index=True)
                raw.to_csv(OUT, index=False)  # save after every round
                done.add((year, rnd))
                print(f"OK   {year} R{rnd:<2} {m['EventName'].iloc[0]}  "
                      f"(total rounds: {len(done)})")
            except Exception as e:
                failed.append((year, rnd))
                print(f"FAIL {year} R{rnd}: {str(e)[:120]}")

            time.sleep(SLEEP_BETWEEN_ROUNDS)

except KeyboardInterrupt:
    print("\nStopped by user. Progress is saved - run again to resume.")

# ----------------------------------------------------------------- summary
print("\n" + "=" * 50)
print("Rounds per year (expected: 2019=21, 2020=17, 2021=22, "
      "2022=22, 2023=22, 2024=24)")
print(raw.groupby("Year")["Round"].nunique())
print("Total rows:", len(raw))
print("Failed rounds:", failed if failed else "none")
print("File saved at:", OUT)