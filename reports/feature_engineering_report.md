# IPL 2027 PREDICTOR — Phase 2 Feature Engineering Report

- **Generated (UTC):** `2027-01-01T15:42:22.251442+00:00`
- **Pipeline:** `scripts/run_feature_engineering.py` → `src/feature_engineering/feature_pipeline.py`
- **Inputs:** Canonical Phase 1 Parquet tables (`data/processed/matches.parquet`, `data/processed/deliveries.parquet`)
- **Feature Stats JSON:** `reports/feature_stats.json`

---

## 1. Output Datasets (`data/processed/`)

| Table | Rows | Columns | Parquet Size | Description |
| --- | ---: | ---: | ---: | --- |
| `elo_history.parquet` | 1,243 | 13 | 0.10 MB | Pre-match Elo, expected win probability, post-match Elo & delta |
| `team_match_features.parquet` | 2,486 | 45 | 0.57 MB | 2 rows per match; team-level pre-match strength, form, phase & H2H |
| `player_match_features.parquet` | 26,703 | 32 | 1.78 MB | Pre-match historical stats & inferred role for every player appearance |
| `venue_features.parquet` | 1,243 | 16 | 0.11 MB | Pre-match venue scoring, chase bias, phase RPO & dot/boundary rates |
| `historical_feature_dataset.parquet` | 1,243 | 109 | 0.78 MB | Match-level modeling table (`t1_*`, `t2_*`, `diff_*`, `h2h_*`, `venue_*`, `target_*`) |

**Total Phase 2 Parquet footprint:** ~3.34 MB.

---

## 2. Explicit Elo Parameters

- **Initial Rating ($R_0$):** `1500.0`
- **Update Factor ($K$):** `24.0`
- **Logistic Scale:** `400.0`
- **Between-Season Regression ($\alpha$):** `0.25` (pulled 25% toward `1500.0` on first match of a new season)
- **No-result matches:** Skipped (`elo_updated = False`, delta = `0.0`).
- **Ties:** Treated as `0.5 / 0.5`.

Post-2026 informational Elo snapshot (Top 5):
1. `RCB`: **1589.02** (last match: `2026-05-31`)
2. `GT`: **1544.70** (last match: `2026-05-31`)
3. `RPS`: **1533.88** (last match: `2017-05-21`, defunct)
4. `SRH`: **1530.57** (last match: `2026-05-27`)
5. `DC`: **1504.36** (last match: `2026-05-24`)

---

## 3. Feature Availability & Expected Missingness

Null values occur strictly when insufficient **prior** history exists (no forward-filling or future imputation):
- `elo_history.parquet`: **0.00%** nulls across all 13 columns.
- `team_match_features.parquet`: career/rolling team stats null in **0.60%** of rows (debut matches), consistency std dev in **1.81%** ($< 3$ prior innings), H2H in **6.68%**, team-venue in **13.52%**.
- `venue_features.parquet`: **3.14%** nulls (first match ever played at each of the 36 stadiums).
- `player_match_features.parquet`: higher expected nulls for specialist roles / debutants (e.g., `bat_sr_prior` 23.81% below 30 balls faced; `bowl_econ_prior` 38.18% below 30 legal balls bowled).
- `historical_feature_dataset.parquet`: team rolling differentials null in **0.88%–1.05%** of matches (debut matchups); `target_team1_win` null in **0.72%** (9 no-result matches).

---

## 4. Known Limitations

- Phase 2 uses historical appearances only; it does **not** incorporate IPL 2027 squad auctions, retentions, injuries, or schedule.
- Playing-XI-aggregated team features (weighted by confirmed IPL 2027 lineups) will be layered in during Phase 3/4 once squad data is available or modeled via historical baselines.
- Elo uses neutral home advantage (`0.0`) by default; venue/home-advantage calibration is deferred to Phase 3 modeling & CV.
