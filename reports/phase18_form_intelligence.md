# Phase 18 — Historical Form Intelligence

Module: `src/prediction/phase18/form_intelligence.py`

Engineered strictly pre-match antisymmetric form & consistency differentials:
- `p18_recency_wr_diff`: exponentially recency-weighted win rate (`50%` last5, `30%` last10, `20%` career).
- `p18_form_momentum_diff`: form acceleration (`last5 - career`).
- `p18_runs_consistency_diff` & `p18_wkts_consistency_diff`: negative rolling std (higher = more consistent).
- `p18_runs_form_diff` & `p18_econ_form_diff`: recent scoring vs bowling economy differentials.
- `p18_death_net_diff`: death batting RPO minus death bowling economy.
- `p18_experience_diff`: `log1p(matches_prior)` differential.

**Finding:** Adding form features slightly **worsened** 2022–2025 OOF Log Loss (`0.70038` vs `0.69840` Elo baseline), confirming high season-to-season noise and mega-auction turnover in T20 cricket.
