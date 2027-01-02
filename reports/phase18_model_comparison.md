# Phase 18 — Chronological Model Comparison & Ablation

All models trained with **antisymmetric augmentation** (`(X, y)` + `(-X, 1-y)`) to guarantee `P(A, B) + P(B, A) = 1.0`.

| Model | Features | OOF 2022–25 LL | OOF AUC | OOF ECE | 2026 Holdout LL | 2026 AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`elo_baseline` (retained)** | `1` | **`0.69840`** | `0.4700` | **`0.0027`** | `0.69131` | `0.5210` |
| `constrained_ensemble_50_50` | `5` | `0.69880` | `0.4635` | `0.0040` | `0.69428` | `0.4946` |
| `elo_plus_form_logreg` | `5` | `0.70038` | `0.4660` | `0.0079` | `0.69815` | `0.4675` |
| `elo_plus_venue_logreg` | `3` | `0.70194` | `0.4535` | `0.0044` | `0.69036` | `0.5333` |
| `phase18_hgb` | `12` | `0.70328` | `0.4829` | `0.0368` | `0.70870` | `0.4074` |
| `elo_plus_consistency_logreg` | `4` | `0.70720` | `0.4501` | `0.0150` | `0.69590` | `0.4543` |
| `phase18_full_logreg` | `12` | `0.71777` | `0.4309` | `0.0443` | `0.70005` | `0.4370` |

## Honest Conclusion
**Recommendation: `retain_elo_baseline`.** None of the expanded feature sets, gradient boosting, or the constrained 50/50 ensemble outperformed `elo_baseline` on unbiased `2022–2025` OOF Log Loss. We refuse to overfit or tune against the locked `2026` holdout.
