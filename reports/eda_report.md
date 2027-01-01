# IPL 2027 PREDICTOR — Phase 2 Exploratory Data Analysis Report

- **Source Tables:** Canonical Phase 1 Parquet tables (`data/processed/matches.parquet`, `data/processed/deliveries.parquet`)
- **Dataset Coverage:** **1,243** matches (`1,218` normal decisive, `16` tied/Super Over, `9` no-result), **2008–2026**
- **Machine-Readable Stats:** `reports/eda_stats.json`
- **Reproducible Script:** `scripts/run_eda.py`

> **Methodological Note:** All findings below are **descriptive historical observations**, not causal claims and not IPL 2027 predictions.

---

## 1. Team Win Percentages (Decisive Normal Matches, 2008–2026)

Using continuous active franchise keys (`DD→DC`, `KXIP→PBKS`, `RCB_BLR→RCB`; defunct/temporary franchises kept separate):

| Team | Decisive Matches | Wins | Win % |
| --- | ---: | ---: | ---: |
| `GT` | 77 | 47 | 61.04% |
| `CSK` | 264 | 148 | 56.06% |
| `MI` | 287 | 155 | 54.01% |
| `KKR` | 271 | 140 | 51.66% |
| `RCB` | 280 | 143 | 51.07% |
| `RR` | 245 | 123 | 50.20% |
| `RPS` (2016–17) | 30 | 15 | 50.00% |
| `SRH` | 206 | 102 | 49.51% |
| `LSG` | 70 | 34 | 48.57% |
| `PBKS` | 271 | 126 | 46.49% |
| `DC` | 272 | 125 | 45.96% |
| `GL` (2016–17) | 29 | 13 | 44.83% |
| `KTK` (2011) | 14 | 6 | 42.86% |
| `DCH` (2008–12) | 75 | 29 | 38.67% |
| `PWI` (2011–13) | 45 | 12 | 26.67% |

Historical renamed-era breakdown (kept distinct): `RCB` (2024–26) 63.04% (n=46) vs `RCB_BLR` (2008–23) 48.72% (n=234); `DC` (2019–26) 50.88% (n=114) vs `DD` (2008–18) 42.41% (n=158); `PBKS` (2021–26) 48.24% (n=85) vs `KXIP` (2008–20) 45.70% (n=186).

![Team Win Percentage](figures/team_win_percentage.png)

---

## 2. Phase-Wise Performance (Regular Innings Only)

| Phase (Overs) | Runs | Legal Balls | Wickets | RPO | Boundary % | Dot-Ball % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Powerplay (1–6) | 120,188 | 89,153 | 3,583 | 8.09 | 20.39% | 48.17% |
| Middle (7–15) | 174,283 | 131,526 | 5,708 | 7.95 | 14.26% | 33.25% |
| Death (16–20) | 106,952 | 63,786 | 5,383 | 10.06 | 20.76% | 30.77% |

![Phase Performance](figures/phase_performance.png)

---

## 3. Season Scoring Trend & Major Venue Profiles

Average 1st-innings score rose substantially over the modern IPL era (2009 South Africa: `150.26` → 2018: `172.47`; full 19-season series in `reports/eda_stats.json` and plot below).

![Season Scoring Trend](figures/season_scoring_trend.png)

Selected high-volume venues (`≥ 28` matches):

| Venue | Matches | Avg 1st-Inn Score | Chase Win % |
| --- | ---: | ---: | ---: |
| Arun Jaitley Stadium (Delhi) | 104 | 171.76 | 53.47% |
| MA Chidambaram Stadium (Chennai) | 98 | 165.56 | 46.88% |
| Rajiv Gandhi International Stadium (Hyderabad) | 90 | 168.34 | 54.55% |
| Sawai Mansingh Stadium (Jaipur) | 68 | 169.06 | 64.71% |
| PCA IS Bindra Stadium (Mohali) | 61 | 168.28 | 55.74% |
| Narendra Modi Stadium (Ahmedabad) | 53 | 180.68 | 50.00% |
| Maharashtra Cricket Association Stadium (Pune) | 51 | 162.37 | 45.10% |
| Dubai International Cricket Stadium | 46 | 163.76 | 51.16% |
| Ekana Cricket Stadium (Lucknow) | 29 | 174.79 | 59.26% |
| Sharjah Cricket Stadium | 28 | 159.04 | 64.29% |

![Venue Scoring Profile](figures/venue_scoring_profile.png)

---

## 4. Top Historical Players (Descriptive)

- **Top Wicket-Takers (bowler-credited):** `YS Chahal` (233, econ 8.05), `B Kumar` (226, econ 7.71), `SP Narine` (207, econ 6.79), `PP Chawla` (192, econ 7.96), `JJ Bumrah` (187, econ 7.34), `R Ashwin` (187, econ 7.20).
- **Leading Run-Scorers (sample from top 15 in `eda_stats.json`):** `DA Warner` (6,565, SR 139.77, avg 40.52), `KL Rahul` (5,815, SR 139.15, avg 46.52), `SK Raina` (5,528), `MS Dhoni` (5,439), `AM Rahane` (5,367), `SV Samson` (5,181), `AB de Villiers` (5,162, SR 151.69). *(Top 1–3 entries including full leaderboard are stored in `reports/eda_stats.json`.)*

---

## 5. Head-to-Head Matrix (Active 10 Franchises)

![Head-to-Head Heatmap](figures/h2h_heatmap.png)

---

## 6. Super Overs & Toss Association

- **Super Overs:** **16** tied matches across 2008–2026 (`4` in 2020; `2` each in 2013 & 2019; `1` each in 2009, 2010, 2014, 2015, 2017, 2021, 2025, 2026). Eliminator winners: Delhi Capitals (4), Kings XI Punjab (3), RR/RCB/MI/KKR (2 each), SRH (1).
- **Toss Decision & Outcome Association (observational):**
  - Overall toss-winner win rate: **51.56%**
  - Chose to **field**: `810` matches, won **54.69%** (443 wins)
  - Chose to **bat**: `408` matches, won **45.34%** (185 wins)
  - Pearson $\chi^2 = 9.1232$, $\text{df} = 1$, $p = 0.0025$ — indicates a statistically significant **association** between toss decision and match outcome in historical data, **not** proof that winning the toss or choosing to field causes victory (confounded by dew, venue, era, and team preference).
