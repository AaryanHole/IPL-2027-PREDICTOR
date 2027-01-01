# Feature Dictionary — IPL 2027 PREDICTOR (Phase 2)

Every feature below is computed using **strictly completed matches with `date < target_date`** (same-date batching guarantees zero intra-day leakage). Columns prefixed with `target_` are **outcome labels only** and are **NOT** safe for pre-match prediction.

---

## 1. Elo Rating Features (`elo_history.parquet`, `historical_feature_dataset.parquet`)

| Feature Name | Type | Definition / Formula | Historical Data Required | Missing-Value Handling | Pre-Match Safe? |
| --- | --- | --- | --- | --- | :---: |
| `team1_elo_pre`, `team2_elo_pre` | float | Pre-match Elo rating ($R_0 = 1500$, $K = 24$, scale $= 400$, inter-season regression $\alpha = 0.25$ toward 1500) | Prior completed matches (`date < target_date`) | New team starts at `1500.0` | YES |
| `elo_diff_pre` | float | `team1_elo_pre - team2_elo_pre` | Prior completed matches | `0.0` when both new | YES |
| `team1_elo_expected` | float | Logistic win probability $1 / (1 + 10^{(R_2 - R_1)/400})$ | Prior completed matches | `0.5` when equal | YES |
| `team1_elo_post`, `team2_elo_post`, `elo_delta_team1` | float | Post-match Elo and update delta (`elo_history.parquet` only) | Includes target match result | N/A | **NO (post-match)** |

---

## 2. Team Strength, Batting, Bowling & Phase Features (`team_match_features.parquet`; prefixed `t1_`/`t2_` in `historical_feature_dataset.parquet`)

| Feature Name | Type | Definition / Formula | Historical Data Required | Missing-Value Handling | Pre-Match Safe? |
| --- | --- | --- | --- | --- | :---: |
| `matches_prior` / `decisive_prior` | int | Prior matches played / decisive (non-no-result) matches | `date < target_date` | `0` for debut | YES |
| `win_rate_career` | float | Prior wins (tie = 0.5) / prior decisive matches | `date < target_date` | `NULL` if 0 decisive | YES |
| `win_rate_last5`, `win_rate_last10` | float | Rolling win rate over last 5 / 10 decisive matches | `date < target_date` | `NULL` if 0 prior | YES |
| `runs_per_inn_career`, `runs_per_inn_last5`, `runs_per_inn_last10` | float | Mean regular-innings runs scored | `date < target_date` | `NULL` if 0 prior | YES |
| `runs_std_last10` | float | Sample std dev of runs scored (consistency) | $\ge 3$ prior innings | `NULL` if $< 3$ | YES |
| `bat_avg_career` | float | Total runs / wickets lost | `date < target_date` | `NULL` if 0 wickets | YES |
| `bat_sr_career` | float | `(runs / batter_balls) * 100` (wides excluded) | $\ge 30$ prior balls faced | `NULL` below threshold | YES |
| `bat_boundary_pct_career` | float | `(boundaries / batter_balls) * 100` | $\ge 30$ prior balls faced | `NULL` below threshold | YES |
| `bat_dismissal_rate_career` | float | `(wickets_lost / batter_balls) * 100` | $\ge 30$ prior balls faced | `NULL` below threshold | YES |
| `bat_pp_rpo`, `bat_mid_rpo`, `bat_death_rpo` | float | Phase batting run rate (`pp`: 0–5, `mid`: 6–14, `death`: 15–19) | `date < target_date` | `NULL` if 0 phase balls | YES |
| `wkts_per_inn_career`, `wkts_per_inn_last5`, `wkts_per_inn_last10` | float | Mean bowler-credited wickets per innings | `date < target_date` | `NULL` if 0 prior | YES |
| `wkts_std_last10` | float | Sample std dev of wickets taken (consistency) | $\ge 3$ prior innings | `NULL` if $< 3$ | YES |
| `bowl_econ_career`, `bowl_econ_last5`, `bowl_econ_last10` | float | `(bowler_runs / legal_balls) * 6` | $\ge 30$ balls (career) | `NULL` below threshold | YES |
| `bowl_sr_career` | float | `legal_balls / bowler_wickets` | `date < target_date` | `NULL` if 0 wickets | YES |
| `bowl_dot_pct_career` | float | `(dot_balls / legal_balls) * 100` | $\ge 30$ prior legal balls | `NULL` below threshold | YES |
| `bowl_boundary_conceded_pct` | float | `(boundaries_conceded / legal_balls) * 100` | $\ge 30$ prior legal balls | `NULL` below threshold | YES |
| `bowl_pp_econ`, `bowl_mid_econ`, `bowl_death_econ` | float | Phase bowling economy rate | `date < target_date` | `NULL` if 0 phase balls | YES |
| `venue_matches_prior`, `venue_win_rate_prior`, `venue_avg_score_prior` | int/float | Team's prior record and avg score at this stadium | `date < target_date` | `NULL` if 0 prior | YES |
| `h2h_matches_prior`, `h2h_win_rate_prior`, `h2h_win_rate_last5` | int/float | Prior head-to-head record vs opponent | `date < target_date` | `NULL` if 0 prior | YES |

---

## 3. Match-Level Differentials & Venue Features (`historical_feature_dataset.parquet`, `venue_features.parquet`)

- **Differentials:** `diff_win_rate_career`, `diff_win_rate_last5`, `diff_win_rate_last10`, `diff_runs_per_inn_last5`, `diff_bowl_econ_last5`, `diff_bat_sr_career`, `diff_bowl_econ_career`, `diff_bat_death_rpo`, `diff_bowl_death_econ` (`t1 - t2`, all **YES** pre-match safe).
- **Venue Snapshot (`venue_features.parquet`):** `venue_matches_prior`, `venue_decisive_prior`, `venue_chase_win_rate`, `venue_bat_first_win_rate`, `venue_avg_inn1_score`, `venue_avg_inn2_score`, `venue_avg_wickets_per_inn`, `venue_boundary_pct`, `venue_dot_pct`, `venue_pp_rpo`, `venue_mid_rpo`, `venue_death_rpo` (all **YES** pre-match safe).

---

## 4. Player Historical Features (`player_match_features.parquet`)

- `prior_matches`, `inferred_role_prior` (`batter`/`bowler`/`allrounder`/`insufficient_data` from prior ball share; **not** an assumed IPL 2027 squad role).
- Batting: `bat_innings_prior`, `bat_runs_prior`, `bat_balls_prior`, `bat_avg_prior`, `bat_sr_prior` ($\ge 30$ balls), `bat_boundary_pct_prior` ($\ge 30$ balls), `bat_runs_last5_mean`, `bat_sr_last5`, `bat_runs_std_last10`, `bat_pp_sr`, `bat_mid_sr`, `bat_death_sr`.
- Bowling: `bowl_innings_prior`, `bowl_wickets_prior`, `bowl_balls_prior`, `bowl_econ_prior` ($\ge 30$ balls), `bowl_sr_prior`, `bowl_dot_pct_prior` ($\ge 30$ balls), `bowl_wickets_last5_mean`, `bowl_econ_last5`, `bowl_wickets_std_last10`, `bowl_pp_econ`, `bowl_mid_econ`, `bowl_death_econ`.
- All **YES** pre-match safe.

---

## 5. Target / Outcome Columns (STRICTLY EXCLUDED from model inputs)

| Feature Name | Type | Description | Pre-Match Safe? |
| --- | --- | --- | :---: |
| `target_outcome_type` | string | `normal`, `tie`, or `no_result` | **NO (target)** |
| `target_winner_key` | string | Winning franchise key | **NO (target)** |
| `target_team1_win` / `target_win` | float | `1.0` win, `0.5` tie, `0.0` loss, `NULL` no result | **NO (target)** |
