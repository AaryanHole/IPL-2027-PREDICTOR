# Phase 20 — Paired Bootstrap Statistical Tests (`n = 288`, `2,000` resamples, `seed = 42`)

| Comparison (`B - A`) | Δ Log Loss | 95% Paired CI | Statistically Significant? |
| --- | ---: | :---: | :---: |
| `raw_elo_k10_r75` − `raw_elo_k20_r25` (default raw) | **`-0.01263`** | `[-0.02190, -0.00406]` | **Yes** (CI < 0) |
| `raw_elo_k10_r75` − `phase18_damped_elo` | `-0.00221` | `[-0.00489, +0.00043]` | **No** (CI includes 0) |

Reducing `K` (`20 → 10`) and raising season regression (`0.25 → 0.75`) genuinely fixes **raw** Elo overconfidence, but does **not** statistically outperform the Phase 18 LogReg-damped Elo baseline.
