# Phase 21 — Adaptive-K Elo Comparison (`n = 288` OOF, `2022–2025`)

| Model / Strategy | OOF 2022–25 Log Loss | Notes |
| --- | ---: | --- |
| **`phase20_damped_elo` (retained)** | **`0.69840`** | Protected Phase 18/20 baseline |
| `adaptive_k_elo` | `0.69732` | Bounded `K ∈ [8, 20]`, elevated early in mega-auction seasons |
| `fixed_k20_raw_elo` | `0.70882` | Overconfident undamped raw chess Elo |

**Paired bootstrap (`adaptive_k_elo - phase20_damped_elo`):** 95% CI crosses zero — not statistically significant.
