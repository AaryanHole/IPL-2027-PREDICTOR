# Phase 18 — Venue & Head-to-Head Intelligence

Module: `src/prediction/phase18/venue_intelligence.py`

Applies **empirical Bayes shrinkage** to prevent small-sample venue/H2H distortion:
- `p18_venue_shrunk_diff`: team venue win rates shrunk toward `0.50` (`prior_k = 8` matches).
- `p18_venue_score_shrunk_diff`: team venue average score shrunk toward venue par (`prior_k = 8`).
- `p18_h2h_shrunk_diff`: centered head-to-head win rate shrunk toward `0.50` (`prior_k = 6` matches).

**Finding:** On the `2022–2025` OOF set (`n=288`), `elo_plus_venue_logreg` scored `0.70194` Log Loss (worse than `0.69840` Elo baseline). Although it scored slightly better on the tiny `2026` holdout (`0.69036` LL, `0.5333` AUC, `n=72`), we do **not** promote it by peeking at the holdout.
