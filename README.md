# nj-devils-playoff-explorer
Interactive NJ Devils analytics dashboard and Monte Carlo playoff odds simulator built with Chart.js and JavaScript.
# NJ Devils Analytics & Playoff Odds Explorer

An interactive, zero-backend NHL analytics dashboard and Monte Carlo playoff simulator built for the **2026–27 New Jersey Devils** season, hosted on GitHub Pages.

🔗 **Live Dashboard:** [codysteffen-sys.github.io/nj-devils-playoff-explorer](https://codysteffen-sys.github.io/nj-devils-playoff-explorer/)

> **Data Snapshot:** Verified through **Game #41 (Dec 29, 2026 @ Utah Mammoth)** — New Jersey enters the midpoint of the season at **27-14-0 (54 PTS, 2nd in the Metropolitan Division)** with 41 games remaining.

---

## Preview

![NJ Devils Dashboard](preview.png)


---

## Key Features

### 1. Playoff Odds & What-If Simulator
* **Client-Side Monte Carlo Engine:** Simulates the remaining 41 games of the 2026–27 season across **1,000, 5,000, or 10,000 runs** directly in the browser.
* **Interactive Sliders & Presets:** Adjust rest-of-season Goals For/Game (GF/G), Goals Against/Game (GA/G), and the Eastern Conference playoff cutoff, or apply one-click historical Devils season presets.
* **MoneyPuck-Inspired Outcome Tiers:** Visualizes simulated probabilities across **Home Ice (104+ pts)**, **Playoff Berth**, and **Miss Playoffs** alongside a 2-point bin distribution histogram.
* **ClinchSports-Inspired Clinch Path & Quick Record Tester:** Displays the exact points and pace needed to reach the cutoff and lets users test any exact remaining `W-L-OTL` finish.
* **Metropolitan Division Standings:** Snapshot table with visual Points % progress bars.

### 2. Top Devils vs. The NHL
* **League-Wide Context:** Highlights where New Jersey ranks across the 32-team NHL (2nd in Goals For, 4th in 5v5 xGF%, 13th in Goals Against).
* **Star Spotlight Cards:** Filterable breakdowns (Skaters, Defense, Goaltending) for **Jack Hughes** (T-6th NHL Points, T-2nd GWG), **Nico Hischier** (T-11th Goals), **Arseny Gritsyuk** (T-6th EV Goals), **Luke Hughes** (T-2nd Defensemen Goals, T-5th +/-), **Connor Hellebuyck** (T-7th Wins), and **Timo Meier** (11th Shots).
* **NHL Leader Benchmark Chart:** Interactive horizontal bar chart comparing Devils stars directly against NHL leaderboard pacesetters across Points, Defensemen Goals, Game-Winning Goals, and Goalie Wins.

### 3. Multi-Season Trend Explorer (2021–22 through 2026–27)
* **Interactive Chart Switcher:** Toggle between **Points & 95-Pt Playoff Line**, **Offense vs. Defense (GF/G vs. GA/G)**, and **Goal Differential Impact**.
* **Momentum vs. Reality Insight Cards:** Clickable callouts linking historical turning points directly to the relevant chart views.
* **Sortable 6-Season Table:** Full year-over-year standings, scoring rates, goal differentials, and postseason outcomes.

### 4. Full 2026–27 Roster & Goalie Tandem Tracker
* **Goalie Spotlight:** Side-by-side stat cards for **Connor Hellebuyck** (`16-6-0`, `2.57 GAA`, `.901 SV%`) and **Jake Allen** (`9-6-0`, `3.30 GAA`, `.874 SV%`).
* **Filterable Skater Analytics:** Top 10 Goals & Assists stacked chart, position filters (All / Forwards / Defensemen), live player search, and a sortable 16-player table with inline Devils-Red data bars.

### 5. NJ Devils Jersey Theme System
* **Home Jersey (Dark) / Away Jersey (Light) Toggle:** Switches the entire interface and dynamically re-themes every Chart.js visualization while maintaining accessible contrast.

---

## Methodology

Single-game win probability is estimated from team scoring rates using an NHL-calibrated **Pythagorean Expectation** (exponent $2.05$):

$$P(\text{Win}) = \frac{\text{GF}^{2.05}}{\text{GF}^{2.05} + \text{GA}^{2.05}}$$

For each simulated season across New Jersey's remaining 41 games:
1. Each game incorporates a **22% overtime/shootout frequency** based on historical NHL averages.
2. Regulation outcomes (~78%) award `2` points for a win and `0` for a loss; OT/SO outcomes (~22%) award `2` points for a win and `1` point for an OT/SO loss.
3. Remaining simulated points are added to NJD's current **54 points**, and the distribution is evaluated against the user-selected playoff cutoff (default: **95 points**).

---

## Tech Stack & Architecture

* **Frontend:** Single-file static HTML5 (`index.html`) — zero build step, zero backend required
* **Styling:** Tailwind CSS (CDN) + custom CSS variables for Dark/Light jersey theming
* **Data Visualization:** Chart.js 4.x with a custom vertical cutoff-line plugin
* **Logic:** Vanilla ES6 JavaScript (Monte Carlo simulation engine, dynamic sorting, live filtering)
* **Hosting:** GitHub Pages

---

## Running Locally

Because the entire application is self-contained in a single file:

1. Clone or download this repository.
2. Open `index.html` directly in any modern web browser.

---

## Data Sources & Credits

* **Data Verification:** 2026–27 standings, NHL leaderboards, skater statistics, goalie records, and 2021–22 through 2025–26 historical totals were verified through December 29, 2026 using Hockey-Reference, NHL.com, and Puckwired.
* **Development Note:** Built as an interactive data analytics portfolio project by Cody Steffen in collaboration with Gemini (which generated the front-end code while Cody guided the project concept, data verification, and sports analytics UX design).
