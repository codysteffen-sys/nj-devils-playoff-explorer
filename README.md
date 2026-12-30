# NJ Devils Analytics & Playoff Odds Explorer

An interactive, auto-updating NHL analytics dashboard and Monte Carlo playoff simulator built for the **2026–27 New Jersey Devils** season, hosted on GitHub Pages and powered by an automated Python + GitHub Actions data pipeline.

🔗 **Live Dashboard:** [codysteffen-sys.github.io/nj-devils-playoff-explorer](https://codysteffen-sys.github.io/nj-devils-playoff-explorer/)

> **Live Data Pipeline:** Stats, Metropolitan Division standings, NHL leaderboards, and remaining games automatically refresh every morning after NHL games via GitHub Actions and the public NHL Web API (look for the green **Auto-Synced** badge in the dashboard header).

---

## Preview

![NJ Devils Analytics & Playoff Odds Explorer](preview.png)

---

## Automated Data Pipeline (ETL)

Rather than relying on static manual updates, this project runs a lightweight, zero-cost automated data pipeline right inside GitHub:

1. **Extract (`scripts/fetch_nhl_data.py`):** A pure Python 3 script (standard library only—zero external dependencies) queries the official public NHL APIs (`api-web.nhle.com` and `api.nhle.com/stats/rest`) for live standings, NJD schedule/results, skater & goalie stats, and 32-team league leaderboards.
2. **Transform:** Calculates team league rankings, competition-style player ranks (including ties), Points %, 82-game pace, and Devils-vs.-NHL leader benchmarks, writing a clean `data.json` snapshot.
3. **Load & Deploy (`.github/workflows/update-stats.yml`):** A scheduled GitHub Actions workflow runs daily after NHL games (and supports one-click manual triggers), commits updated `data.json` files back to `main`, and automatically triggers a GitHub Pages refresh.
4. **Resilient Frontend (`index.html`):** Fetches `./data.json` on load to hydrate every chart and table dynamically, with an embedded verified snapshot as an automatic offline fallback.

---

## Key Features

### 1. Playoff Odds & What-If Simulator
* **Client-Side Monte Carlo Engine:** Simulates the Devils' remaining regular-season games across **1,000, 5,000, or 10,000 runs** directly in the browser.
* **Interactive Sliders & Presets:** Adjust rest-of-season Goals For/Game (GF/G), Goals Against/Game (GA/G), and the Eastern Conference playoff cutoff, or apply one-click historical Devils season presets.
* **MoneyPuck-Inspired Outcome Tiers:** Visualizes simulated probabilities across **Home Ice (104+ pts)**, **Playoff Berth**, and **Miss Playoffs** alongside a 2-point bin distribution histogram.
* **ClinchSports-Inspired Clinch Path & Quick Record Tester:** Displays the exact points and pace needed to reach the cutoff and lets users test any exact remaining `W-L-OTL` finish.
* **Metropolitan Division Standings:** Live standings table with visual Points % progress bars.

### 2. Top Devils vs. The NHL
* **League-Wide Context:** Highlights where New Jersey ranks across the 32-team NHL in Goals For, Goal Differential, Points %, and Goals Against.
* **Dynamic Star Spotlight Cards:** Filterable breakdowns (Skaters, Defense, Goaltending) showing where NJD's top performers rank league-wide.
* **NHL Leader Benchmark Chart:** Interactive horizontal bar chart comparing Devils stars directly against NHL leaderboard pacesetters across Points, Defensemen Goals, Game-Winning Goals, and Goalie Wins.

### 3. Multi-Season Trend Explorer (2021–22 through 2026–27)
* **Interactive Chart Switcher:** Toggle between **Points & 95-Pt Playoff Line**, **Offense vs. Defense (GF/G vs. GA/G)**, and **Goal Differential Impact**.
* **Momentum vs. Reality Insight Cards:** Clickable callouts linking historical turning points directly to the relevant chart views.
* **Sortable 6-Season Table:** Year-over-year standings, scoring rates, goal differentials, and postseason outcomes paired with live 2026–27 pacing.

### 4. Full 2026–27 Roster & Goalie Tandem Tracker
* **Goalie Spotlight:** Side-by-side stat cards for New Jersey's starting tandem (GP, Record, GAA, SV%, and Shutouts).
* **Filterable Skater Analytics:** Top 10 Goals & Assists stacked chart, position filters (All / Forwards / Defensemen), live player search, and a sortable skater table with inline Devils-Red data bars.

### 5. NJ Devils Jersey Theme System
* **Home Jersey (Dark) / Away Jersey (Light) Toggle:** Switches the entire interface and dynamically re-themes every Chart.js visualization while maintaining accessible contrast.

---

## Methodology

Single-game win probability is estimated from team scoring rates using an NHL-calibrated **Pythagorean Expectation** (exponent $2.05$):

$$P(\text{Win}) = \frac{\text{GF}^{2.05}}{\text{GF}^{2.05} + \text{GA}^{2.05}}$$

For each simulated season across New Jersey's remaining games:
1. Each game incorporates a **22% overtime/shootout frequency** based on historical NHL averages.
2. Regulation outcomes (~78%) award `2` points for a win and `0` for a loss; OT/SO outcomes (~22%) award `2` points for a win and `1` point for an OT/SO loss.
3. Remaining simulated points are added to NJD's live standings points, and the distribution is evaluated against the user-selected playoff cutoff (default: **95 points**).

---

## Project Structure

```text
nj-devils-playoff-explorer/
├── .github/workflows/
│   └── update-stats.yml      # Daily scheduled GitHub Actions ETL workflow
├── scripts/
│   └── fetch_nhl_data.py     # Zero-dependency Python NHL API data fetcher
├── data.json                 # Auto-generated live NHL stats & rankings
├── index.html                # Single-file interactive dashboard & simulator
└── README.md                 # Project documentation
```

---

## Tech Stack

* **Automation & Data Pipeline:** Python 3 (Standard Library), GitHub Actions CI/CD, NHL Web API (`api-web.nhle.com`)
* **Frontend:** Single-file static HTML5 (`index.html`), Vanilla ES6 JavaScript
* **Styling:** Tailwind CSS (CDN) + custom CSS variables for Dark/Light jersey theming
* **Data Visualization:** Chart.js 4.x with a custom vertical cutoff-line plugin
* **Hosting:** GitHub Pages

---

## Running Locally

1. Clone or download this repository.
2. *(Optional)* Run `python3 scripts/fetch_nhl_data.py` to pull the latest NHL stats into `data.json`.
3. Open `index.html` via a local web server (e.g., `python3 -m http.server`) to load live `data.json`, or open `index.html` directly to run with the built-in fallback snapshot.

---

## Data Sources & Credits

* **Live Data:** Automatically synced daily from the public NHL Web API (`api-web.nhle.com` & `api.nhle.com/stats/rest`). Historical 2021–22 through 2025–26 totals reflect final official NHL standings.
* **Development Note:** Built as an interactive data analytics portfolio project by Cody Steffen in collaboration with Gemini (which generated the application and pipeline code while Cody guided the project concept, data verification, automation workflow, and sports analytics UX design).
