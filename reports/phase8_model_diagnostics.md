# IPL 2027 PREDICTOR — Phase 8 Model Generalization Diagnostics

## 1. Core Question
Why did `C_squad_only` achieve `0.68973` OOF Log Loss (`2022–2025`) yet only `0.4444` ROC-AUC on locked `2026`, while `A_elo_baseline` achieved `0.5210` AUC?

## 2. Empirical Evidence (`reports/phase8_validation.json`)
1. **Small-sample noise dominates a single 72-match season:**
   - Bootstrap 95% CI on `2026` ROC-AUC (`n = 72`, `2,000` resamples):
     - `A_elo_baseline`: `0.5210` **`[0.341, 0.621]`** (width `0.280` AUC)
     - `C_squad_only`: `0.4444` **`[0.302, 0.592]`** (width `0.290` AUC)
     - `D_elo_plus_squad`: `0.4280` **`[0.288, 0.577]`** (width `0.289` AUC)
   - Every model's confidence interval overlaps substantially — proving the `0.44` vs `0.52` difference is **statistically indistinguishable from sampling noise** on `n = 72`.
2. **Orthogonality (no multicollinearity bug):** `corr(elo_diff_pre, squad_diff) = 0.0533`.
3. **Prior-season squad proxy vs actual 2026 continuity:** Historical backtesting uses `Y-1` appearances, which capture mega-auction transitions better than franchise Elo (`2022–2025`) but add noise during stable retention years (`2026`).
4. **Conclusion:** Retain `A_elo_baseline` as the conservative default while reporting squad-aware and ensemble outputs as complementary sensitivity views.
