# Phase 19 — Calibration & Murphy Brier Decomposition

Murphy (1973) decomposition of `elo_baseline` (`K=20, reg=0.25`) on **`2010–2025`**:

- **Brier Score:** `0.25176`
- **Reliability (calibration error — lower better):** **`0.00299`** (already sharply calibrated)
- **Resolution (separation power — higher better):** **`0.00022`** (near zero)
- **Uncertainty (irreducible variance):** **`0.24998`** (near theoretical maximum `0.250`)

**Scientific Takeaway:** The modest pre-match accuracy is fundamentally a **low-resolution / high-irreducible-variance** property of franchise T20 cricket — *not* poor calibration or missing model complexity.
