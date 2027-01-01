# IPL 2027 PREDICTOR — Phase 0 Comprehensive Dataset Audit

- **Generated (UTC):** `2027-01-01T15:20:03.542363+00:00`
- **Audit Script:** `scripts/audit_datasets.py` (Python stdlib, reproducible)
- **Repository Root:** relative (no hardcoded local paths)

---

## 1. Original ZIP Archives & Integrity (SHA-256)

| Archive Filename | Mapped Dataset | Compressed Size | Uncompressed Size | Entries | SHA-256 |
| --- | --- | ---: | ---: | ---: | --- |
| `archive (1).zip` | `ipl_extended_csv` | 5.95 MB | 103.84 MB | 1 | `AFA6DAF4E2D387A00C7BF6153C84C0AF8828E92475FB638FEF97FB43B8A65006` |
| `archive (2).zip` | `ipl_csv_bundle` | 3.29 MB | 52.15 MB | 2 | `4BB75AE85028BD9AD4C38EA5421075E80BD6D935DBFB367D1531BCA5381DA882` |
| `archive (3).zip` | `cricsheet_json` | 4.42 MB | 89.28 MB | 1244 | `1BD1B443D1894B39E3C5489CE613014B96BCCBB973C1C70610113C416C48878E` |

---

## 2. High-Level Dataset Summary

| Metric | Dataset A (Cricsheet JSON) | Dataset B (IPL CSV Bundle) | Dataset C (Extended IPL CSV) |
| --- | ---: | ---: | ---: |
| Directory | `C:/IPL-2027-PREDICTOR/data/raw/cricsheet_json` | `C:/IPL-2027-PREDICTOR/data/raw/ipl_csv_bundle` | `C:/IPL-2027-PREDICTOR/data/raw/ipl_extended_csv` |
| Extracted files | 1244 (1243 JSON, 1 other) | 2 CSV | 1 CSV |
| Uncompressed size | 89.28 MB | 52.15 MB | 103.84 MB |
| Total matches | 1243 | 1243 | 1243 |
| Unique match IDs | 1243 | 1243 | 1243 |
| Total deliveries | 295,732 (295,557 reg + 175 SO) | 295,732 | 295,732 |
| Columns / schema | Nested JSON (v1.0.0, 1.1.0) | 30 (info) + 28 (bbb) | 64 |
| Date range | 2008-04-18 to 2026-05-31 | 2008-04-18 to 2026-05-31 | 2008-04-18 to 2026-05-31 |
| Unique raw seasons | 19 | 19 | 19 |
| Unique team names | 19 | 19 | 19 |
| Unique venues | 60 | 41 | 60 |
| Missing winners | 25 | 25 | 25 |
| Tied matches | 16 | 16 | 16 |
| No-result matches | 9 | 9 | 9 |
| DLS / method matches | 23 | 23 | 23 |

---

## 3. Match ID Overlap & Cross-Dataset Consistency

- **Intersection across all three datasets:** `1243` matches
- **Dataset A only:** 0 []
- **Dataset B only:** 0 []
- **Dataset C only:** 0 []
- **A minus B:** 0 | **B minus A:** 0
- **A minus C:** 0 | **C minus A:** 0
- **B minus C:** 0 | **C minus B:** 0

| Comparison Pair | Shared Matches | Season Mismatches | Winner Mismatches | Venue Mismatches | Runs Mismatches | Delivery Count Mismatches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A (JSON) vs B (CSV Bundle) | 1243 | 0 | 0 | 845 | 0 | 0 |
| A (JSON) vs C (Extended CSV) | 1243 | 0 | 0 | 0 | 0 | 0 |
| B (CSV Bundle) vs C (Extended CSV) | 1243 | 0 | 0 | 845 | 0 | 0 |

> **Note on Venue Mismatches:** Dataset B (`ipl_match_info_data.csv`) often appends `, City` to the venue name (e.g., `M Chinnaswamy Stadium, Bangalore`), whereas Datasets A and C store `venue` and `city` separately.

---

## 4. Season-Wise Match Counts (Normalized Year)

| Season | Dataset A (JSON) | Dataset B (CSV Bundle) | Dataset C (Extended CSV) |
| --- | ---: | ---: | ---: |
| 2008 | 58 | 58 | 58 |
| 2009 | 57 | 57 | 57 |
| 2010 | 60 | 60 | 60 |
| 2011 | 73 | 73 | 73 |
| 2012 | 74 | 74 | 74 |
| 2013 | 76 | 76 | 76 |
| 2014 | 60 | 60 | 60 |
| 2015 | 59 | 59 | 59 |
| 2016 | 60 | 60 | 60 |
| 2017 | 59 | 59 | 59 |
| 2018 | 60 | 60 | 60 |
| 2019 | 60 | 60 | 60 |
| 2020 | 60 | 60 | 60 |
| 2021 | 60 | 60 | 60 |
| 2022 | 74 | 74 | 74 |
| 2023 | 74 | 74 | 74 |
| 2024 | 71 | 71 | 71 |
| 2025 | 74 | 74 | 74 |
| 2026 | 74 | 74 | 74 |

---

## 5. Duplicates, Missing Values & Validation Findings

### Dataset A: Cricsheet JSON
- Non-JSON files: `['README.txt']`
- Parse errors: `0`
- Duplicate match IDs: `0`
- Duplicate delivery slots `(innings_idx, over, ball_idx)`: `0`
- Exact duplicate deliveries: `0`
- Invalid records flagged: `0`
- Missing `info` fields:
  - `city`: 51
  - `player_of_match`: 9

### Dataset B: IPL CSV Bundle
- `ipl_match_info_data.csv` duplicate rows: `0`
- `ipl_match_info_data.csv` duplicate match IDs: `0`
- `ipl_match_ball_by_ball_data.csv` duplicate rows: `0`
- `ipl_match_ball_by_ball_data.csv` duplicate `(match_id, innings, over, ball_in_over)` keys: `0` *(Note: wides/no-balls can share the same over/ball number before re-bowling)*
- Innings distribution: `{'1': 153254, '2': 142303, '3': 86, '4': 77, '5': 8, '6': 4}`
- Info-only match IDs (no ball-by-ball rows): `[]`
- Ball-by-ball-only match IDs (no info row): `[]`

### Dataset C: Extended IPL CSV (`IPL.csv`)
- Duplicate full rows: `0`
- Duplicate `(match_id, innings, over, ball)` keys: `11075` *(Note: extras/re-bowled deliveries can legitimately repeat `ball` within an over)*
- Innings distribution: `{'1': 153254, '2': 142303, '3': 86, '4': 77, '5': 8, '6': 4}`
- Columns with missing values (blank or sentinel `NA`/`Unknown` > 0%):
  - `extra_type` (str): 279,505 blank + 0 sentinel (94.51%)
  - `wicket_kind` (str): 281,027 blank + 0 sentinel (95.03%)
  - `player_out` (str): 281,027 blank + 0 sentinel (95.03%)
  - `fielders` (str): 285,011 blank + 0 sentinel (96.37%)
  - `runs_target` (int): 153,429 blank + 0 sentinel (51.88%)
  - `review_batter` (str): 294,742 blank + 0 sentinel (99.67%)
  - `team_reviewed` (str): 294,742 blank + 0 sentinel (99.67%)
  - `review_decision` (str): 294,742 blank + 0 sentinel (99.67%)
  - `umpire` (str): 294,742 blank + 0 sentinel (99.67%)
  - `player_of_match` (str): 0 blank + 828 sentinel (0.28%)
  - `match_won_by` (str): 0 blank + 4,980 sentinel (1.68%)
  - `win_outcome` (str): 4,980 blank + 0 sentinel (1.68%)
  - `city` (str): 0 blank + 12,397 sentinel (4.19%)
  - `superover_winner` (str): 0 blank + 291,580 sentinel (98.6%)
  - `result_type` (str): 0 blank + 290,752 sentinel (98.32%)
  - `method` (str): 0 blank + 291,601 sentinel (98.6%)
  - `event_match_no` (int): 0 blank + 17,688 sentinel (5.98%)
  - `stage` (str): 0 blank + 278,044 sentinel (94.02%)
  - `match_number` (empty): 0 blank + 295,732 sentinel (100.0%)
  - `new_batter` (str): 281,569 blank + 0 sentinel (95.21%)
  - `power_surge_start` (empty): 295,732 blank + 0 sentinel (100.0%)
  - `next_batter` (str): 281,569 blank + 0 sentinel (95.21%)

---

## 6. Team Name Inconsistencies (Canonicalization Required in Phase 1)

| Team Name (Raw in Dataset A) | Appearances | Note |
| --- | ---: | --- |
| `Chennai Super Kings` | 266 | Active / consistent |
| `Deccan Chargers` | 75 | Defunct franchise (2008-2012) |
| `Delhi Capitals` | 120 | Formerly Delhi Daredevils |
| `Delhi Daredevils` | 161 | Renamed to Delhi Capitals in 2019 |
| `Gujarat Lions` | 30 | Temporary franchise (2016-2017) |
| `Gujarat Titans` | 77 | Active / consistent |
| `Kings XI Punjab` | 190 | Renamed to Punjab Kings in 2021 |
| `Kochi Tuskers Kerala` | 14 | Defunct franchise (2011) |
| `Kolkata Knight Riders` | 278 | Active / consistent |
| `Lucknow Super Giants` | 72 | Active / consistent |
| `Mumbai Indians` | 291 | Active / consistent |
| `Pune Warriors` | 46 | Defunct franchise (2011-2013) |
| `Punjab Kings` | 88 | Formerly Kings XI Punjab |
| `Rajasthan Royals` | 251 | Active / consistent |
| `Rising Pune Supergiant` | 16 | Variant spelling of Rising Pune Supergiants |
| `Rising Pune Supergiants` | 14 | Variant spelling of Rising Pune Supergiant |
| `Royal Challengers Bangalore` | 240 | Renamed to Royal Challengers Bengaluru in 2024 |
| `Royal Challengers Bengaluru` | 46 | Formerly Royal Challengers Bangalore |
| `Sunrisers Hyderabad` | 211 | Active / consistent |

---

## 7. Extra Columns in Dataset C vs Dataset B

Dataset C (`IPL.csv`) contains **42** columns not present in Dataset B:

`ball_no`, `balls_faced`, `bat_pos`, `batter`, `batter_balls`, `batter_runs`, `batting_partners`, `bowler_wicket`, `day`, `event_match_no`, `event_name`, `extra_type`, `fielders`, `match_won_by`, `month`, `new_batter`, `next_batter`, `non_striker_pos`, `overs`, `player_out`, `power_surge_start`, `review_batter`, `review_decision`, `runs_batter`, `runs_bowler`, `runs_extras`, `runs_not_boundary`, `runs_target`, `runs_total`, `striker_out`, `superover_winner`, `team_balls`, `team_reviewed`, `team_runs`, `team_type`, `team_wicket`, `umpire`, `umpires_call`, `valid_ball`, `wicket_kind`, `win_outcome`, `year`

Notable analytical additions include: `bat_pos`, `non_striker_pos`, `valid_ball`, `runs_bowler`, `runs_target`, `review_batter`/`review_decision`/`umpires_call` (DRS), `team_runs`, `team_balls`, `team_wicket`, `batter_runs`, `batter_balls`, `bowler_wicket`, `batting_partners`, `striker_out`, `new_batter`/`next_batter`, and `superover_winner`.

---

## 8. Primary Dataset Recommendation

1. **Primary Source of Truth — Dataset A (`data/raw/cricsheet_json/`):**
   - Official upstream Cricsheet JSON (versions 1.0.0 / 1.1.0), exact match-level hierarchy, zero CSV sentinel ambiguity (`'NA'`/`'Unknown'`), clean separation of `super_over` innings, explicit player `registry` IDs, officials, and outcome metadata.
2. **Supplementary Analytics Table — Dataset C (`data/raw/ipl_extended_csv/IPL.csv`):**
   - Rich pre-computed cumulative delivery state (`team_runs`, `team_wicket`, `batter_runs`, `batter_balls`, `bat_pos`, `runs_target`, DRS fields) useful for verification and feature cross-checking once parsed carefully for sentinel strings.
3. **Cross-Verification Source — Dataset B (`data/raw/ipl_csv_bundle/`):**
   - Useful lightweight tabular cross-check with `striker_id`/`non_striker_id`/`bowler_id` Cricsheet registry hashes and flat `ipl_match_info_data.csv`.

**Rule:** Never concatenate A, B, and C — they represent the same historical IPL matches. Use Dataset A as canonical and join only verified supplementary fields by `match_id`.

---

## 9. Machine Learning Data Quality & Leakage Analysis

### A. Pre-Match Prediction Features (SAFE before match start)
- Historical team strength (rolling Elo / Glicko / win rate up to `t - 1`).
- Recent team form (last 5 / 10 matches strictly before `date`).
- Historical batting & bowling strength (run rate, strike rate, economy, wicket rate, powerplay/death splits prior to match).
- Player consistency & form metrics computed exclusively from prior matches.
- Venue historical bias (average first-innings score, chase win %, spin/pace wicket ratios prior to match).
- Head-to-head statistics (strictly prior meetings, accounting for franchise renames).
- Confirmed squad composition / playing XI strength prior to match.

### B. In-Match Prediction Features (ONLY for live win-probability models)
- Current score, overs completed, balls remaining, wickets lost.
- Required run rate vs current run rate, target score.
- Current batter and bowler prior statistics and live match figures.

### C. Post-Match Information (STRICTLY FORBIDDEN in pre-match features)
- `winner` / `match_won_by` (target variable only).
- `win_outcome`, `winner_runs`, `winner_wickets`, `result_type`, `superover_winner`.
- `player_of_match`.
- Final innings totals, final wicket counts, or full-match aggregates (`team_runs` at end of innings).
- Future season stats, end-of-season points table rankings, or playoff qualification flags.

### Recommended Chronological Validation Strategy
- **Strict chronological split by season** (never random K-fold across matches/seasons).
- Recommended expanding-window evaluation (e.g., train on 2008–2021 → validate 2022; train 2008–2022 → validate 2023; train 2008–2023 → validate 2024; train 2008–2024 → validate 2025; final holdout test: **2026**).
- Recompute all encoders, Elo ratings, scalers, and rolling aggregations **strictly within each training window** to eliminate temporal leakage.

---

## 10. Additional Data Required for IPL 2027 Prediction

The current archives cover historical IPL matches through the end of the 2026 season (`2026-05-31`). To generate accurate IPL 2027 tournament winner probabilities, later phases will need:
1. **IPL 2027 confirmed squads & auction/retention outcomes** (players traded, released, retained, bought).
2. **Injury, availability, and workload updates** (national duty conflicts, withdrawals).
3. **IPL 2027 schedule, venues, and format** (home/away balance, playoff structure).
4. **Recent non-IPL T20 form (optional external data)** (T20Is, domestic T20 leagues between May 2026 and March 2027).
5. **Franchise rename & venue canonicalization mapping tables** (created in Phase 1).
