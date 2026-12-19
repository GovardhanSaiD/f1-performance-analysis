# %% [markdown]
# # F1 2019-2024: Exploratory Data Analysis
# Reads `Data/Clean/f1_clean.csv`, answers 6 questions, and saves each chart
# to the `charts/` folder (use them in your README and Power BI report).
#
# Run the whole file with the ▶ button, or run cell by cell (`# %%` cells need
# the Jupyter extension in VS Code).
#
# Install once:  pip install matplotlib pandas

# %% Setup
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

try:
    BASE = os.path.dirname(os.path.abspath(__file__))
except NameError:                      # running as an interactive cell
    BASE = os.getcwd()

CLEAN = os.path.join(BASE, "Data", "Clean", "f1_clean.csv")
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

df = pd.read_csv(CLEAN)

plt.rcParams.update({
    "figure.figsize": (10, 5.5),
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "font.size": 11,
})

# one colour per team (team colours change by year, so fix one per group)
TEAM_COLORS = {
    "Mercedes": "#00D2BE", "Red Bull Racing": "#1E41FF", "Ferrari": "#DC0000",
    "McLaren": "#FF8700", "Alpine": "#0090FF", "Aston Martin": "#006F62",
    "Williams": "#005AFF", "RB": "#6692FF", "Sauber": "#52E252", "Haas": "#B6BABD",
}

def save(name):
    path = os.path.join(CHARTS, name)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    print("saved ->", path)

print(df.shape, "| seasons:", sorted(df["Year"].unique()))
print("Note: 'Points' are race points only (sprint points are not included).")

# %% Q1. How much does starting position decide the result?
finishers = df[df["IsDNF"] == 0]

by_grid = (finishers[finishers["GridAdj"] <= 20]
           .groupby("GridAdj")["Position"].mean())

fig, ax = plt.subplots()
ax.plot(by_grid.index, by_grid.values, marker="o", color="#DC0000", label="Average finish")
ax.plot([1, 20], [1, 20], ls="--", color="grey", label="Finish = start")
ax.set_xlabel("Grid position")
ax.set_ylabel("Average finishing position (finishers only)")
ax.set_title("Q1. Where you start is roughly where you finish")
ax.set_xticks(range(1, 21))
ax.legend()
save("q1_grid_vs_finish.png")

win_by_grid = df.groupby("GridAdj")["IsWin"].mean().loc[1:6] * 100
fig, ax = plt.subplots()
ax.bar(win_by_grid.index.astype(str), win_by_grid.values, color="#1E41FF")
ax.set_xlabel("Grid position")
ax.set_ylabel("% of races won")
ax.set_title("Q1b. Win rate by starting position")
for i, v in enumerate(win_by_grid.values):
    ax.text(i, v + 0.8, f"{v:.0f}%", ha="center")
save("q1b_win_rate_by_grid.png")

print(f"\nPole-sitter wins {win_by_grid.loc[1]:.1f}% of races; "
      f"P2 starters win {win_by_grid.loc[2]:.1f}%.")

# %% Q2. Who gains (and loses) the most places?
MIN_RACES = 40
g = (finishers.groupby("FullName")
     .agg(races=("Round", "size"), avg_gain=("PositionsGained", "mean"))
     .query("races >= @MIN_RACES")
     .sort_values("avg_gain"))

top = pd.concat([g.head(8), g.tail(8)])
colors = ["#DC0000" if v < 0 else "#2E8B57" for v in top["avg_gain"]]

fig, ax = plt.subplots(figsize=(10, 7))
ax.barh(top.index, top["avg_gain"], color=colors)
ax.axvline(0, color="black", lw=0.8)
ax.set_xlabel("Average positions gained vs grid (finishers only)")
ax.set_title(f"Q2. Biggest gainers and losers (min {MIN_RACES} races)")
save("q2_positions_gained.png")

print("\nTop gainers:\n", g.tail(5).round(2).to_string())
print("\nBiggest losers:\n", g.head(5).round(2).to_string())

# %% Q3. Which team dominated each season?
team_year = (df.groupby(["Year", "TeamGroup"])["Points"].sum()
             .unstack("TeamGroup").fillna(0))

fig, ax = plt.subplots()
for team in team_year.columns:
    ax.plot(team_year.index, team_year[team], marker="o",
            label=team, color=TEAM_COLORS.get(team, "grey"), lw=2)
ax.set_title("Q3. Constructor points by season")
ax.set_ylabel("Points (race points only)")
ax.set_xticks(team_year.index)
ax.legend(ncol=2, fontsize=9)
save("q3_team_points_by_year.png")

wins = df.groupby(["Year", "TeamGroup"])["IsWin"].sum().unstack().fillna(0)
share = (wins.div(wins.sum(axis=1), axis=0) * 100).round(0)
print("\nRace-win share by team (%):")
print(share.loc[:, (share > 0).any()].to_string())

# %% Q4. Reliability: DNF rate by team and cause
dnf_team = (df.groupby("TeamGroup")["IsDNF"].mean() * 100).sort_values()

fig, ax = plt.subplots()
ax.barh(dnf_team.index, dnf_team.values,
        color=[TEAM_COLORS.get(t, "grey") for t in dnf_team.index])
ax.set_xlabel("% of race starts ending in a DNF")
ax.set_title("Q4. DNF rate by team, 2019-2024")
save("q4_dnf_rate_by_team.png")

causes = (df[df["IsDNF"] == 1]["DNFCategory"].value_counts())
fig, ax = plt.subplots(figsize=(7, 5))
ax.bar(causes.index, causes.values, color="#555555")
ax.set_ylabel("Number of DNFs")
ax.set_title("Q4b. Why drivers retire")
plt.xticks(rotation=15)
save("q4b_dnf_causes.png")

print("\nDNF rate by team (%):\n", dnf_team.round(1).to_string())

# %% Q5. Does pole matter more at some circuits?
poles = df[df["IsPole"] == 1]
circuit = (poles.groupby("EventName")
           .agg(poles=("IsWin", "size"), converted=("IsWin", "sum")))
circuit["pole_win_pct"] = circuit["converted"] / circuit["poles"] * 100
circuit = circuit[circuit["poles"] >= 4].sort_values("pole_win_pct")

show = pd.concat([circuit.head(8), circuit.tail(8)])
fig, ax = plt.subplots(figsize=(10, 7))
ax.barh(show.index, show["pole_win_pct"], color="#FF8700")
ax.set_xlabel("% of poles converted to a win")
ax.set_title("Q5. Pole-to-win conversion by circuit (min 4 poles)")
save("q5_pole_conversion_by_circuit.png")

overall = poles["IsWin"].mean() * 100
print(f"\nOverall pole-to-win conversion: {overall:.1f}%")

# %% Q6. Driver standings by season
champs = (df.groupby(["Year", "FullName"])["Points"].sum().reset_index()
          .sort_values(["Year", "Points"], ascending=[True, False]))
top3 = champs.groupby("Year").head(3)
print("\nTop 3 drivers per season (race points only):")
print(top3.to_string(index=False))

best = champs.groupby("Year").head(1).set_index("Year")
fig, ax = plt.subplots()
ax.bar(best.index.astype(str), best["Points"], color="#DC0000")
for i, (name, pts) in enumerate(zip(best["FullName"], best["Points"])):
    ax.text(i, pts + 5, name.split()[-1], ha="center")
ax.set_ylabel("Points")
ax.set_title("Q6. Points leader each season")
save("q6_points_leader_by_year.png")

# %% Q7. Qualifying knock-outs: how much does it hurt?
stage = (df.groupby("QualiStage")
         .agg(drivers=("Position", "size"),
              avg_finish=("Position", "mean"),
              points_rate=("IsPoints", "mean")))
stage["points_rate"] = (stage["points_rate"] * 100).round(1)
stage["avg_finish"] = stage["avg_finish"].round(1)
print("\nOutcome by qualifying stage:\n", stage.to_string())

plt.show()
