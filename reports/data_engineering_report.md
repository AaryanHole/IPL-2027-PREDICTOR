# IPL 2027 PREDICTOR — Phase 1 Data Engineering Report

- **Generated (UTC):** `2027-01-01T15:29:17.024234+00:00`
- **Primary Source:** `data/raw/cricsheet_json/` (1,243 match JSONs, schema v1.0.0 & v1.1.0)
- **Supplementary Source:** `data/raw/ipl_extended_csv/IPL.csv` (295,732 delivery rows)
- **Cross-Validation Reference:** `data/raw/ipl_csv_bundle/` (verified 100% match overlap in Phase 0)
- **Entry Point:** `scripts/run_ingestion.py` → `src/data_processing/pipeline.py`

---

## 1. Architecture

Modular pipeline under `src/data_processing/`:

| Module | Responsibility |
| --- | --- |
| `cricsheet_parser.py` | Parses Cricsheet JSON v1.0.0/v1.1.0 files; normalizes season labels (`2007/08` → `2008`, `2020/21` → `2020`) |
| `team_normalizer.py` | Maps 19 raw team names → 18 historical `franchise_id`s + `current_franchise_id` (keeps defunct/temporary franchises distinct) |
| `venue_normalizer.py` | Maps 60 raw venue strings → 36 canonical physical `venue_id`s (handles Dataset B `, City` suffixes; avoids merging distinct stadiums) |
| `match_processor.py` | Builds canonical `matches` table (47 cols, sorted by `date, match_id`) |
| `delivery_processor.py` | Builds canonical `deliveries` table (preserves raw delivery sequence, legal ball counts, extras, wickets, and Super Overs) |
| `player_processor.py` | Builds canonical `players` (by Cricsheet registry ID) and `officials` tables |
| `supplementary_enrichment.py` | Strict composite-key + attribute-verified join of 16 supplementary columns from Dataset C (`supp_*` prefix) |
| `data_validator.py` | Executes 14 automated integrity, consistency, conservation, and normalization checks |
| `pipeline.py` | Orchestrates ingestion, enrichment, validation, snappy Parquet & CSV exports, and `reports/phase1_validation.json` |

---

## 2. Canonical Output Tables (`data/processed/`)

| Table | Rows | Columns | Parquet (Snappy) | CSV |
| --- | ---: | ---: | ---: | ---: |
| `matches` | 1,243 | 47 | 0.07 MB (76,740 B) | 0.44 MB (462,049 B) |
| `deliveries` | 295,732 | 53 | 3.57 MB (3,748,631 B) | 63.42 MB (66,497,218 B) |
| `players` | 809 | 8 | 0.04 MB (43,503 B) | 0.05 MB (56,861 B) |
| `officials` | 6,187 | 4 | 0.03 MB (29,514 B) | 0.24 MB (247,868 B) |

**Total Parquet footprint:** ~3.71 MB (vs ~64.15 MB CSV; 94% storage reduction).

---

## 3. Team Normalization Summary

- **19 raw team names** mapped to **18 distinct historical `franchise_id`s** with **0 unknown** references.
- Renamed active franchises preserve historical identity (`franchise_id`) while linking via `current_franchise_id`:
  - `Delhi Daredevils` (`DD`) → `current_franchise_id = DC`
  - `Kings XI Punjab` (`KXIP`) → `current_franchise_id = PBKS`
  - `Royal Challengers Bangalore` (`RCB_BLR`) → `current_franchise_id = RCB`
- Defunct/temporary franchises remain **strictly separate** (`current_franchise_id = NULL`):
  - `Deccan Chargers` (`DCH`, NOT merged with `SRH`)
  - `Pune Warriors` (`PWI`)
  - `Kochi Tuskers Kerala` (`KTK`)
  - `Gujarat Lions` (`GL`, NOT merged with `GT`)
- Spelling variant normalized and documented:
  - `Rising Pune Supergiant` & `Rising Pune Supergiants` → `RPS` (`current_franchise_id = NULL`)

---

## 4. Venue Normalization Summary

- **60 raw venue strings** mapped to **36 canonical physical stadium IDs** with **0 unknown** references.
- Verified stadium renames/aliases unified:
  - `Feroz Shah Kotla` ↔ `Arun Jaitley Stadium` (`DELHI_AJ`)
  - `Subrata Roy Sahara Stadium` ↔ `Maharashtra Cricket Association Stadium` (`PUNE_MCA`)
  - `Sardar Patel Stadium, Motera` ↔ `Narendra Modi Stadium` (`AHMEDABAD_NMS`)
  - `Maharaja Yadavindra Singh International Cricket Stadium` Mullanpur ↔ New Chandigarh (`MULLANPUR_MYS`)
  - `Sheikh Zayed Stadium` ↔ `Zayed Cricket Stadium, Abu Dhabi` (`ABUDHABI_SZS`)
- Distinct stadiums in the same city remain **strictly separate** (e.g., Mumbai: `Wankhede Stadium`, `Brabourne Stadium`, `Dr DY Patil Sports Academy`).

---

## 5. Supplementary Enrichment (`IPL.csv` → `deliveries`)

- **Join key:** `(match_id, innings_number, over_number, delivery_in_over)` (sequential per over, preserving all re-bowled extras).
- **Attribute guard:** Verified exact equality of `(batter, bowler, runs_batter, runs_total)` on every row before accepting enrichment.
- **Result:** **295,732 / 295,732 matched (100.0000%)**, **0 unmatched**, **0 attribute conflicts rejected**.
- **Primary fields overridden:** None (all enriched columns are prefixed `supp_`).
