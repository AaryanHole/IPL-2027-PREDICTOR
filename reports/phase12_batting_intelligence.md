# Phase 12 — Batting Strategy Intelligence

Package: `src/strategy_intelligence/batting/`

- Uses `supp_bat_pos` (`295,732 / 295,732` populated) across canonical Cricsheet deliveries.
- Applies **empirical Bayes shrinkage** (`60`-ball prior weight) toward position-group priors (`top_1_3`: `132` SR, `middle_4_5`: `128` SR, `finisher_6_plus`: `134` SR) so small-sample outliers never dominate role classifications.
- Phase profile splits (`powerplay`, `middle`, `death`) report run rate, strike rate, shrunk SR, boundary %, balls per boundary, dot %, balls per wicket, and confidence tier.
- Sample chronological check (`RCB`, `before_date=2026-01-01`): death-over batting SR **`165.87`**.
