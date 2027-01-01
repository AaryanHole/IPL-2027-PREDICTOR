# IPL 2027 PREDICTOR — Phase 7 Data Acquisition Report

## 1. Official Timeline & Verified Status
- **Retention announcement:** November 18, 2026 (`184` players retained across 10 franchises).
- **Mini-auction:** December 16, 2026 at ITC Grand Goa (`68` players bought for ₹223.25 Cr).
- **Tournament window:** March 27 – May 30, 2027 (`10` franchises, `74` matches expected).
- **Official match-by-match fixture schedule:** **NOT YET PUBLISHED** as of `2027-01-01` → explicitly marked `unavailable_not_yet_published`; illustrative 70-match proxy preserved as fallback.

## 2. Verified Squad Snapshot Coverage (`src/data_processing/ipl2027/`)
- **Total verified player entries recorded:** **131** across all 10 franchises (`0` duplicates across teams).
- **Matched to canonical Cricsheet `player_id`:** **102 / 131 (`77.86%`)**.
- **Uncapped / newly acquired players (no IPL history):** **29** (stats preserved as `NULL`, never fabricated or zeroed).
- **Sources:** `https://www.iplt20.com/`, Wikipedia 2027 IPL overview, and cross-checked sports coverage (Wisden, Crex, NDTV, CricketWorld).
- **Note:** Unverified bench additions (especially for `PBKS` and `RR` partial lists) are omitted rather than invented.
