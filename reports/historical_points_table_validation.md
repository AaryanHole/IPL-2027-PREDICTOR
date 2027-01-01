# IPL 2027 PREDICTOR — Phase 5 Historical Points-Table Validation

Reconstructed actual league-stage points tables for **all 19 IPL seasons (`2008–2026`)** using canonical `matches.parquet` and `deliveries.parquet` with season-specific rules:
- Win = `2` pts; Loss = `0` pts.
- Tied league match decided by Super Over/eliminator = `2` pts to eliminator winner.
- No-result = `1` pt each.
- Tiebreaker order: `(points, wins, nrr, wickets_per_fair_ball)`.

## Validation Result

- **Exact Top-4 Playoff Seasons Matched:** **`18 / 19`** (**94.7%**)
- **Total Playoff Teams Matched:** **`75 / 76`** (**98.7%**)
- **Single Discrepancy:** **2008** (`reconstructed: CSK, MI, PBKS, RR` vs `actual: CSK, DC, PBKS, RR` — `3/4` overlap). **Root cause:** 2008 contained `2` DLS-flagged matches and a historical `1`-point abandoned fixture nuance (`DD` vs `MI` for the 4th semi-final spot) not fully encoded in Cricsheet JSON's `55` league fixtures.

*(Per-season standings validation for all 19 seasons is saved in `reports/phase5_validation.json`.)*

![Points-Table Validation](figures/phase5_nrr_validation.png)
