# IPL 2027 PREDICTOR — Phase 2 Temporal Validation & Leakage Prevention Report

---

## 1. Anti-Leakage Architecture

All five Phase 2 feature tables are generated using **strict same-date batching** inside `src/feature_engineering/feature_pipeline.py`:

1. Matches are sorted deterministically by `(date ASC, match_id ASC)`.
2. Matches are grouped by calendar `date`.
3. For every `date = d`:
   - **READ / SNAPSHOT Phase:** Compute Elo, team strength, rolling windows (5/10), batting/bowling/phase rates, player histories, venue profiles, and head-to-head stats for **all** matches on `date == d` using **only** state accumulated from matches with `date < d`.
   - **COMMIT / UPDATE Phase:** Only after every match on `date == d` has been snapshotted and frozen, commit outcomes and regular-innings delivery aggregates from `date == d` into state (including batched Elo delta accumulation from pre-day ratings).

This enforces:
- **Zero current-match leakage:** Target match outcome and deliveries are never present during feature computation.
- **Zero same-date (double-header) leakage:** Match 2 on day `d` cannot observe Match 1's outcome or runs on day `d`.
- **Zero future leakage:** No future matches, future player stats, or end-of-season standings enter earlier rows.
- **Strict target separation:** Target columns are prefixed `target_*` and placed at the end of `historical_feature_dataset.parquet`.

---

## 2. Automated Temporal & Regression Checks (`tests/test_phase2_features.py`)

Verified tests:
- `test_expected_score_and_update`: Exact Elo expected score & post-match update formula.
- `test_no_result_skips_update`: No-result matches do not mutate Elo.
- `test_season_regression_toward_mean`: Inter-season regression pulls 25% toward 1500.
- `test_legal_balls_and_super_over_excluded`: Wides/no-balls excluded from legal balls & bowling economy denominator; Super Over deliveries excluded from regular stats.
- `test_same_date_and_current_match_exclusion`: Synthetic double-header (`M2`, `M3` on `2024-04-02`) proves `M3` sees identical pre-day Elo, prior counts, venue counts, and team win rates as `M2` — ignoring `M2`'s loss.
- `test_future_match_modification_does_not_alter_past_features`: Flipping `M3`'s outcome produces zero change in any feature for `M1` or `M2`.
- `test_reproducibility`: Two consecutive pipeline runs produce bit-identical DataFrames (`pd.testing.assert_frame_equal`).
- `test_chronological_ordering_and_elo_zero_sum_delta`: Full 1,243-match table is monotonically ordered by date and every match's Elo delta sums to `0.0` (`atol=1e-9`).
- `test_first_match_has_no_prior_history`: First IPL match (`2008-04-18`) has `0` prior team/venue matches and `1500.0` Elo for both teams.

---

## 3. Recommended Phase 3 Chronological Validation Protocol

When training predictive models in Phase 3:
- **Never** use random train/test split or shuffled K-fold across matches/seasons.
- Use **expanding-window chronological CV** by `season_year`:
  - Fold 1: Train 2008–2021 → Validate 2022
  - Fold 2: Train 2008–2022 → Validate 2023
  - Fold 3: Train 2008–2023 → Validate 2024
  - Fold 4: Train 2008–2024 → Validate 2025
  - Final Holdout Test: **2026** (never tuned on)
- Fit all imputers, scalers, and calibration models strictly inside each training fold.
