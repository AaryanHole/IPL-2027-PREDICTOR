# IPL 2027 PREDICTOR — Phase 1 Data Quality Report

- **Overall Validation Status:** `PASS`
- **Checks Summary:** **14 passed, 0 warnings, 0 failed** (total 14)
- **Source Verification JSON:** `reports/phase1_validation.json`

---

## 1. Automated Validation Matrix

| # | Check | Status | Actual Result |
| ---: | --- | :---: | --- |
| 1 | `match_id_uniqueness` | PASS | 1,243 unique match IDs, 0 duplicates |
| 2 | `delivery_match_referential_integrity` | PASS | 0 orphan deliveries, 0 orphan officials |
| 3 | `valid_season_values` | PASS | 0 invalid `season_year` values (all in 2008–2026) |
| 4 | `valid_innings_identifiers` | PASS | 0 invalid innings numbers (all in 1–6) |
| 5 | `delivery_ordering` | PASS | 0 duplicate canonical `(match_id, innings_number, over_number, delivery_in_over)` slots |
| 6 | `runs_consistency` | PASS | 0 total runs mismatches; 0 extras component mismatches |
| 7 | `super_over_separation` | PASS | 175 Super Over deliveries across 16 matches; 0 low-innings anomalies |
| 8 | `legal_ball_calculations` | PASS | 284,630 legal balls; 11,102 non-legal (wides/no-balls); 0 flag errors |
| 9 | `team_normalization_consistency` | PASS | 0 unknown teams; 18 canonical historical franchise IDs |
| 10 | `venue_normalization_consistency` | PASS | 0 unknown venues; 36 canonical stadium IDs |
| 11 | `player_identity_consistency` | PASS | 809 unique players; 0 duplicate IDs; 0 missing registry IDs; 3 multi-name variants |
| 12 | `missing_values_documented` | PASS | Documented below |
| 13 | `supplementary_enrichment_coverage` | PASS | 100.0000% (295,732 / 295,732); 0 conflicts rejected |
| 14 | `source_to_output_conservation` | PASS | Matches 1,243/1,243; Deliveries 295,732/295,732; Runs sum conserved |

---

## 2. Documented Missing Values (Canonical `matches`)

All missing values reflect genuine source absence (encoded as `NULL`, never sentinel strings):

| Field | Null Count | Explanation |
| --- | ---: | --- |
| `city_raw` | 51 | Omitted in certain older Cricsheet JSON files (primarily UAE venues where venue name identifies location; `city_canonical` fills cleanly from stadium mapping) |
| `player_of_match` | 9 | Matches with `no_result` outcome (abandoned without award) |
| `winner_raw` | 25 | 16 tied matches (resolved via Super Over/eliminator) + 9 no-result matches |
| `stage` | 1,169 | League-stage matches (only playoff/knockout matches carry `stage`) |
| `match_number` | 74 | Playoff / stage-named matches without a league match number |
| `result_method` | 1,220 | Normal completed matches (23 matches used `D/L` adjusted method) |

---

## 3. Player Identity Notes

- **809** unique players extracted from `info.players` + `info.registry.people`.
- **100%** of players possess an official Cricsheet registry ID (`0` fallback IDs needed).
- **3** players appeared under multiple name spellings sharing the same verified registry ID (recorded in `name_variants`).

---

## 4. Known Scope Limitations / Unresolved Items

- IPL 2027 confirmed squads, auction/retention results, injuries, and schedule are not yet available in the historical archives (covers through `2026-05-31`).
- No ML features, models, or predictions have been constructed yet (strictly deferred to Phase 2+).
