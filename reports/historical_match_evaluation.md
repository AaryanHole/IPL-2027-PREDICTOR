# IPL 2027 PREDICTOR — Phase 5 Walk-Forward Match Evaluation

- **Experiment 2:** Individual decisive normal matches (`2010–2026`), **`n = 1,104`** matches.
- **Leakage protection:** Pre-match `elo_diff_pre` computed strictly prior to match date (`same-date isolated`).

| Model | n | Log Loss | Brier Score | ROC-AUC | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Phase 3 `elo_baseline`** | 1,104 | **0.69206** | **0.24946** | **0.52616** | **0.50453** |
| Coin-flip reference | 1,104 | 0.69315 | 0.25000 | 0.50000 | 0.50000 |

*(Full per-season metrics for both `phase3_elo_baseline` and `standard_logistic_elo` are recorded verbatim in `reports/phase5_validation.json`.)*

**Honest conclusion:** Across 17 seasons, historical Elo provides a **real but very modest edge** over a coin flip (`-0.00109` Log Loss improvement, `0.52616` AUC). T20 franchise cricket remains dominated by high match variance and squad turnover.

![Walk-Forward Match Evaluation](figures/phase5_match_eval_by_season.png)
