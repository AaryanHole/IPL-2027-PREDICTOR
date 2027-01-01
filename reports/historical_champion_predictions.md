# IPL 2027 PREDICTOR — Phase 5 Historical Champion Predictions (`2010–2026`)

Simulated pre-season using **strictly prior-season data** (`date < first_match_date(Y)`) and actual historical league schedules (`20,000` simulations per season).

| Season | Actual Champion | MC P(Champ) | Pre-Season Rank | MC Favorite | Playoff Match (of 4) | Pos MAE |
| ---: | :---: | ---: | ---: | :---: | ---: | ---: |
| 2010 | `CSK` | 13.76% | 2 | `DC` | 1 / 4 | 2.038 |
| 2011 | `CSK` | 12.38% | 2 | `MI` | 2 / 4 | 2.483 |
| 2012 | `KKR` | 9.50% | 7 | `MI` | 2 / 4 | 2.154 |
| 2013 | `MI` | 12.90% | 3 | `KKR` | 2 / 4 | 2.165 |
| 2014 | `KKR` | 11.04% | 7 | `MI` | 2 / 4 | 1.870 |
| 2015 | `MI` | 15.14% | 3 | `CSK` | 2 / 4 | 1.941 |
| 2016 | `SRH` | 12.30% | 4 | `MI` | 3 / 4 | 1.917 |
| 2017 | `MI` | **15.02%** | **1** | `MI` | 3 / 4 | 1.891 |
| 2018 | `CSK` | 14.44% | 2 | `MI` | 3 / 4 | 1.869 |
| 2019 | `MI` | 12.98% | 4 | `CSK` | 3 / 4 | 1.908 |
| 2020 | `MI` | **15.35%** | **1** | `MI` | 2 / 4 | 1.963 |
| 2021 | `CSK` | 13.22% | 2 | `MI` | 2 / 4 | 2.070 |
| 2022 | `GT` | 9.92% | 6 | `CSK` | **0 / 4** | 2.535 |
| 2023 | `CSK` | 8.46% | 9 | `GT` | 2 / 4 | 2.440 |
| 2024 | `KKR` | 5.67% | 10 | `CSK` | 1 / 4 | 2.712 |
| 2025 | `RCB` | 7.66% | 9 | `DC` | 2 / 4 | 2.517 |
| 2026 | `RCB` | **13.23%** | **1** | `RCB` | 2 / 4 | 2.413 |

## Key Observations
- **Top-1 Champion Hits:** **3 / 17** (`17.6%`: `2017 MI`, `2020 MI`, `2026 RCB`).
- **Top-3 Champion Coverage:** **9 / 17** (`52.9%`).
- **Weakest Era (`2022–2025`):** Every major miss coincided with **mega-auction resets, debut franchises (`GT` 2022), or scoring/Impact Player regime shifts** (`2022: 0/4 playoffs`, `2023: CSK #9`, `2024: KKR #10`, `2025: RCB #9`).

![Champion Probability History](figures/phase5_champion_prob_history.png)
![Champion Ranks](figures/phase5_champion_ranks.png)
![Playoff Coverage](figures/phase5_playoff_coverage.png)
