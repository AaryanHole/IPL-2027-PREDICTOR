# IPL 2027 PREDICTOR — Phase 8 Prediction Uncertainty Decomposition

Distinguishes **5 separate uncertainty sources** instead of conflating Monte Carlo sampling error with real-world uncertainty:
1. **Monte Carlo sampling uncertainty** (Wilson 95% CI half-width at `n = 20,000`: ~`±0.44–0.48 pp`)
2. **Match probability uncertainty** (`logit_scale = 0.70` variance test)
3. **Player availability uncertainty** (proportional overseas/unknown debut volatility)
4. **Squad strength uncertainty** (rating noise `σ = 45` Elo pts)
5. **Model selection uncertainty** (Elo-only vs Squad-aware hybrid)

Top-3 teams (exact verified ranges from `reports/phase8_validation.json`):
- **`RCB`:** base `13.93%` | MC sampling `±0.48 pp` | **Total spread `2.13 pp`** | Plausible range **`[12.62% – 14.75%]`**
- **`GT`:** base `11.62%` | MC sampling `±0.44 pp` | **Total spread `2.12 pp`** | Plausible range **`[10.71% – 12.82%]`**
- **`SRH`:** base `11.54%` | MC sampling `±0.44 pp` | **Total spread `0.71 pp`** | Plausible range **`[10.82% – 11.54%]`**
