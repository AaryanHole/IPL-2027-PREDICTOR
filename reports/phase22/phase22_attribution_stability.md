# Phase 22 — Attribution Stability Across Time

Top-5 permutation importance features (`mean_log_loss_increase`) across chronological windows:

| Feature | `2022–2023` | `2024–2025` | `2026` Holdout |
| --- | ---: | ---: | ---: |
| `innings_is_second` | 0.35029 (±0.00474) | 0.39507 (±0.00412) | 0.57245 (±0.00562) |
| `rr_diff` | 0.27977 (±0.00883) | 0.32098 (±0.01129) | 0.26035 (±0.00943) |
| `runs_scored` | 0.27907 (±0.00383) | 0.28304 (±0.00521) | 0.25109 (±0.00203) |
| `resources_ratio` | 0.11213 (±0.00258) | 0.13411 (±0.00419) | 0.14809 (±0.00634) |
| `current_run_rate` | — (5th: `runs_needed` `0.09933`) | 0.09055 (±0.00179) | 0.12705 (±0.00041) |

The top-4 ranking (`innings_is_second`, `rr_diff`, `runs_scored`, `resources_ratio`) is completely stable across `2022–2023`, `2024–2025`, and the locked `2026` holdout.
