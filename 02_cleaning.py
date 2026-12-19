"""
F1 data cleaning
----------------
Reads  : Data/Raw/f1_raw_results.csv
Writes : Data/Clean/f1_clean.csv

Save this file in the project root:  f1-project/02_cleaning.py
"""

import os
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "Data", "Raw", "f1_raw_results.csv")
CLEAN_DIR = os.path.join(BASE, "Data", "Clean")
OUT = os.path.join(CLEAN_DIR, "f1_clean.csv")
os.makedirs(CLEAN_DIR, exist_ok=True)

df = pd.read_csv(RAW)
print("Raw shape:", df.shape)

# ---------------------------------------------------------------- 1. basics
# remove exact duplicate driver-race rows (safety net)
df = df.drop_duplicates(subset=["Year", "Round", "Abbreviation"]).copy()
# one consistent name per driver (e.g. 'Sergio Perez' vs 'Sergio Pérez')
names_per_code = df.groupby("Abbreviation")["FullName"].nunique()
print("Drivers with more than one spelling:", list(names_per_code[names_per_code > 1].index))
latest_name = df.sort_values(["Year", "Round"]).groupby("Abbreviation")["FullName"].last()
df["FullName"] = df["Abbreviation"].map(latest_name)

# drop columns we don't need
df = df.drop(columns=["BroadcastName", "FirstName", "LastName", "CountryCode"],
             errors="ignore")

# ---- drivers who withdrew before the race (never started) ---------------
withdrawn = (df["ClassifiedPosition"].astype(str) == "W") & df["Position"].isna()
if withdrawn.any():
    print(f"Dropping {int(withdrawn.sum())} withdrawn driver(s) who never started:")
    print(df.loc[withdrawn, ["Year", "Round", "EventName", "Abbreviation",
                             "Status"]].to_string())
    df = df[~withdrawn].copy()

# ---- handle missing Position / Laps (can happen in some races) ----------
missing_pos = df["Position"].isna()
missing_laps = df["Laps"].isna()
print(f"Rows with missing Position: {int(missing_pos.sum())}, "
      f"missing Laps: {int(missing_laps.sum())}")
if missing_pos.any():
    print(df.loc[missing_pos, ["Year", "Round", "EventName", "Abbreviation",
                               "ClassifiedPosition", "Status"]].to_string())

# Fill a missing Position: use ClassifiedPosition if it is a number, otherwise
# place the driver after the last known position in that race (keeps row order).
for race_key, g in df.groupby(["Year", "Round"]):
    idx = g.index[g["Position"].isna()]
    if len(idx) == 0:
        continue
    next_pos = g["Position"].max()
    next_pos = 0 if pd.isna(next_pos) else int(next_pos)
    for i in idx:
        cp = str(df.at[i, "ClassifiedPosition"])
        if cp.isdigit():
            df.at[i, "Position"] = int(cp)
        else:
            next_pos += 1
            df.at[i, "Position"] = next_pos

df["Laps"] = df["Laps"].fillna(0)

# proper integer types
for col in ["Position", "Laps"]:
    df[col] = df[col].astype(int)
df["Points"] = df["Points"].fillna(0).astype(float)

# hex colour with '#', handy for Power BI
df["TeamColor"] = "#" + df["TeamColor"].astype(str).str.lstrip("#")

# readable race key + sort order
df["RaceKey"] = df["Year"].astype(str) + "-R" + df["Round"].astype(str).str.zfill(2)

# ------------------------------------------------------ 2. times -> seconds
def to_seconds(series):
    return pd.to_timedelta(series, errors="coerce").dt.total_seconds()

for col in ["Q1", "Q2", "Q3"]:
    df[f"{col}_sec"] = to_seconds(df[col])

# Race 'Time': winner = total race time, others = gap to the winner
df["Time_sec"] = to_seconds(df["Time"])
df["RaceTime_sec"] = np.where(df["Position"] == 1, df["Time_sec"], np.nan)
df["GapToWinner_sec"] = np.where(df["Position"] > 1, df["Time_sec"], np.nan)
df = df.drop(columns=["Q1", "Q2", "Q3", "Time", "Time_sec"])

# best qualifying lap (fastest of whichever sessions the driver set)
df["BestQuali_sec"] = df[["Q1_sec", "Q2_sec", "Q3_sec"]].min(axis=1)

# ----------------------------------------------------- 3. team consolidation
TEAM_MAP = {

    "Mercedes": "Mercedes",
    "Ferrari": "Ferrari",
    "McLaren": "McLaren",
    "Williams": "Williams",
    "Haas F1 Team": "Haas",
    "Racing Point": "Aston Martin",
    "Aston Martin": "Aston Martin",
    "Renault": "Alpine",
    "Alpine F1 Team": "Alpine",
    "Red Bull": "Red Bull Racing",
    "Toro Rosso": "RB",
    "AlphaTauri": "RB",
    "RB": "RB",
    "Alfa Romeo Racing": "Sauber",
    "Alfa Romeo": "Sauber",
    "Kick Sauber": "Sauber",
}
df["TeamGroup"] = df["TeamName"].map(TEAM_MAP).fillna(df["TeamName"])

# ------------------------------------------------------------ 4. grid fixes
# GridPosition 0 = pit-lane start. Treat as last on the grid for that race.
df["PitLaneStart"] = (df["GridPosition"] == 0).astype(int)
field_size = df.groupby("RaceKey")["Abbreviation"].transform("size")
df["GridAdj"] = np.where(df["GridPosition"] == 0, field_size, df["GridPosition"])
df["GridAdj"] = pd.Series(df["GridAdj"], index=df.index).fillna(field_size)
df["GridAdj"] = df["GridAdj"].astype(int)

# --------------------------------------------------------- 5. quali stage
# Q2/Q3 are empty when a driver was knocked out earlier - that is not 'missing'.
def quali_stage(row):
    if pd.notna(row["Q3_sec"]):
        return "Reached Q3"
    if pd.notna(row["Q2_sec"]):
        return "Out in Q2"
    if pd.notna(row["Q1_sec"]):
        return "Out in Q1"
    return "No time set"

df["QualiStage"] = df.apply(quali_stage, axis=1)

# ----------------------------------------------------- 6. derived metrics
df["PositionsGained"] = df["GridAdj"] - df["Position"]
df["IsWin"] = (df["Position"] == 1).astype(int)
df["IsPodium"] = (df["Position"] <= 3).astype(int)
df["IsPoints"] = (df["Points"] > 0).astype(int)
df["IsPole"] = (df["QualiPosition"] == 1).astype(int)

# DNF = not classified with a finishing number (ClassifiedPosition is R, D, E, W, F, N)
df["IsDNF"] = (~df["ClassifiedPosition"].astype(str).str.isdigit()).astype(int)

def dnf_category(row):
    status = str(row["Status"]).lower()
    if row["IsDNF"] == 0:
        return "Finished"
    if "disqualif" in status:
        return "Disqualified"
    if any(k in status for k in ["collision", "accident", "spun", "damage", "puncture"]):
        return "Accident / Collision"
    if "did not start" in status or "withdrew" in status:
        return "Did not start"
    return "Mechanical / Other"

df["DNFCategory"] = df.apply(dnf_category, axis=1)

# ------------------------------------------------------------ 7. final sort
df = df.sort_values(["Year", "Round", "Position"]).reset_index(drop=True)

# ------------------------------------------------------------ 8. checks
print("\nClean shape:", df.shape)
print("\nRaces per year:")
print(df.groupby("Year")["Round"].nunique().to_string())
print("\nTeams after consolidation:", sorted(df["TeamGroup"].unique()))
print("\nQuali stage counts:")
print(df["QualiStage"].value_counts().to_string())
print("\nDNF categories:")
print(df["DNFCategory"].value_counts().to_string())
print("\nPit-lane starts:", int(df["PitLaneStart"].sum()))
print("Wins per race (should be 1):", df.groupby("RaceKey")["IsWin"].sum().unique())
print("\nRemaining nulls (only where expected):")
nulls = df.isna().sum()
print(nulls[nulls > 0].to_string())

df.to_csv(OUT, index=False)
print("\nSaved:", OUT)
