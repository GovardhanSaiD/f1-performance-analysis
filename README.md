# f1-performance-analysis
End-to-end f1 analysis: Python, Pandas, and PowerBI (2019 - 2024)
# F1 Performance Analysis, 2019-2024
 
An end-to-end data analysis project: pulling Formula 1 race data with Python, cleaning it with pandas, exploring it, and presenting the results in a four-page Power BI dashboard.
 
![Overview page](powerbi/screenshots/overview.png)
 
## Business questions
 
1. How much does starting position decide a race result?
2. Which teams dominated each season, and how did that change over time?
3. How reliable is each team, and why do drivers retire?
4. How costly is a poor qualifying session?
5. Which drivers gain the most places during a race?
 
## Data
 
- **Source:** [FastF1](https://github.com/theOehrly/Fast-F1) Python library (official F1 timing data)
- **Scope:** 6 seasons (2019-2024), 128 races, 2,557 driver results
- **Grain:** one row per driver per race, with race result, grid position, qualifying position and Q1/Q2/Q3 times
 
## Process
 
| Step | What I did | File |
|---|---|---|
| 1. Collect | Pulled race and qualifying results for every round. Handled the API rate limit with automatic retries and saved progress after every round | `Data/Raw/01_data_pull.py` |
| 2. Clean | Converted lap times to seconds, merged renamed teams (e.g. Renault to Alpine, Toro Rosso / AlphaTauri to RB), unified driver name spellings, handled pit-lane starts and withdrawn drivers, created derived columns | `02_cleaning.py` |
| 3. Explore | Answered the business questions with pandas and matplotlib | `03_eda.py` |
| 4. Visualise | Built a four-page interactive Power BI report with DAX measures | `powerbi/f1_dashboard.pbix` |
 
### Data cleaning highlights
 
- 2 drivers who withdrew before the race (never started) were excluded
- 42 pit-lane starts (grid position 0) were treated as last on the grid
- Blank Q2/Q3 times mean the driver was knocked out earlier, not missing data, so I added a `QualiStage` column
- 12 raw team names were consolidated into 10 constructors
- The same driver appeared under different name spellings across seasons, which would have split their stats in two, so names were unified
 
## Key findings
 
- **Pole position matters.** Pole-sitters win about half of races (50.0%), and pole converts to a win 52.3% of the time. A P2 starter wins 23.4% of the time.
- **A bad qualifying session is costly.** Drivers who reach Q3 finish around P7 on average and score points 77% of the time. Drivers knocked out in Q1 average P15 and score points only 13% of the time.
- **Red Bull's dominance peaked in 2023.** They won 50% of races in 2021, 77% in 2022 and 95% in 2023, and Verstappen scored 530 race points against 260 for second-placed Perez.
- **Reliability varies widely.** Mercedes had the lowest DNF rate (6.6%) and Williams the highest (18.4%). Of all retirements, mechanical or other causes account for 196, accidents and collisions for 106.
- **Overall DNF rate was 12.3%.**
 
## Dashboard
 
| Overview | Drivers |
|---|---|
| ![Overview](powerbi/screenshots/overview.png) | ![Drivers](powerbi/screenshots/drivers.png) |
 
| Teams | Grid vs finish |
|---|---|
| ![Teams](powerbi/screenshots/teams.png) | ![Grid vs finish](powerbi/screenshots/grid_vs_finish.png) |
 
A Year slicer is synced across all pages. Open `powerbi/f1_dashboard.pbix` in Power BI Desktop (Ctrl+click on the navigation tiles to follow links).
 
## Tech stack
 
Python (pandas, matplotlib, FastF1), Power BI, DAX
 
## How to reproduce
 
```bash
pip install fastf1 pandas matplotlib
python Data/Raw/01_data_pull.py   # downloads the data (the API has an hourly limit, so this can take a while)
python 02_cleaning.py             # writes Data/Clean/f1_clean.csv
python 03_eda.py                  # writes charts to /charts
```
 
Then open the Power BI file and refresh the data source to point at `Data/Clean/f1_clean.csv`.
 
## Project structure
 
```
f1-project/
├── 02_cleaning.py
├── 03_eda.py
├── charts/                 EDA charts
├── Data/
│   ├── Raw/                01_data_pull.py and the raw CSV
│   └── Clean/              cleaned CSV used by Power BI
└── powerbi/
    ├── f1_dashboard.pbix
    ├── f1_dark_theme.json
    ├── f1_measures.dax.txt
    └── screenshots/
```
 
## Limitations
 
- Points are **race points only**. Sprint-race points are not in the data, so season totals can differ slightly from the official championship tables.
- DNF rate includes crashes and collisions, so it is not a pure measure of car reliability.
- Average positions gained covers finishers only, and drivers starting at the back have more room to gain places than front-runners, so it is not a direct measure of driver skill.
 
## Possible next steps
 
- Compare each driver against their teammate to separate driver skill from car performance
- Add a simple model to predict podium chances from grid position and qualifying stage
 
## Author
 
D. Govardhan Sai,
https://www.linkedin.com/in/govardhansai-dakoju/ | govardhansaidakoju@gmail.com 
