# Canonical Dataset Schema — IPL 2027 PREDICTOR (Phase 1)

All canonical tables are stored under `data/processed/` in **snappy-compressed Parquet** (primary analytical format) and UTF-8 **CSV** exports. Missing values are encoded as SQL/Parquet `NULL` (`NaN`/`None` in pandas) — never sentinel strings like `"NA"` or `"Unknown"`.

---

## 1. `matches.parquet` / `matches.csv`
- **Grain:** One row per IPL match (`1,243` rows).
- **Primary Key:** `match_id` (string, unique).
- **Sort Order:** `(date ASC, match_id ASC)`.

| Column | Type | Semantics |
| --- | --- | --- |
| `match_id` | string | Unique Cricsheet match identifier |
| `data_version` | string | Cricsheet JSON schema version (`1.0.0` or `1.1.0`) |
| `season_raw` | string | Original season label (e.g., `2007/08`, `2020/21`, `2026`) |
| `season_year` | int | Normalized 4-digit calendar season year (`2008`–`2026`) |
| `date` | string | ISO match start date (`YYYY-MM-DD`) |
| `dates_count` | int | Number of dates listed (2 for reserve-day finals) |
| `event_name` | string | Competition name from Cricsheet `info.event.name` |
| `match_number` | string (nullable) | League match number where provided |
| `stage` | string (nullable) | Playoff/knockout stage where provided |
| `match_type` | string | Format code (`T20`) |
| `gender` | string | Gender category (`male`) |
| `team_type` | string | Team type (`club`) |
| `overs` | int | Scheduled overs per side (`20`) |
| `balls_per_over` | int | Scheduled legal balls per over (`6`) |
| `team1_raw`, `team2_raw` | string | Original team names from Cricsheet |
| `team1_franchise_id`, `team2_franchise_id` | string | Canonical historical franchise ID (`DD`, `DC`, `DCH`, `RCB_BLR`, `RCB`, etc.) |
| `team1_display`, `team2_display` | string | Display name for historical franchise |
| `team1_current_franchise_id`, `team2_current_franchise_id` | string (nullable) | Active franchise ID if renamed; `NULL` for defunct/temporary franchises |
| `venue_raw`, `city_raw` | string (nullable) | Original venue and city strings |
| `venue_id` | string | Canonical physical stadium ID (36 stadiums) |
| `venue_canonical`, `city_canonical`, `country` | string | Normalized stadium, city, and country |
| `toss_winner_raw`, `toss_winner_franchise_id`, `toss_decision` | string | Toss winner and decision (`bat`/`field`) |
| `outcome_type` | string | `normal`, `tie`, or `no_result` |
| `result_method` | string (nullable) | Adjusted result method (e.g., `D/L`) |
| `winner_raw`, `winner_franchise_id` | string (nullable) | Winning team (`NULL` for ties/no-results) |
| `eliminator_raw`, `eliminator_franchise_id` | string (nullable) | Super Over / bowl-out winner for tied matches |
| `win_by_runs`, `win_by_wickets` | int (nullable) | Winning margin |
| `player_of_match`, `player_of_match_id` | string (nullable) | Player of the match name and Cricsheet registry ID |
| `super_over_occurred` | bool | True if match contains any Super Over innings |
| `innings_count`, `regular_innings_count`, `super_over_innings_count` | int | Innings counts |
| `total_deliveries`, `total_runs` | int | Match delivery and total runs aggregates (for validation) |

---

## 2. `deliveries.parquet` / `deliveries.csv`
- **Grain:** One row per bowled delivery (including wides, no-balls, and Super Overs) — `295,732` rows.
- **Composite Primary Key:** `(match_id, innings_number, over_number, delivery_in_over)`.
- **Sort Order:** `(match_id ASC, innings_number ASC, over_number ASC, delivery_in_over ASC)`.

| Column Group | Columns |
| --- | --- |
| Identifiers & sequence | `match_id`, `innings_number` (1–6), `is_super_over`, `over_number` (0-indexed), `delivery_in_over` (1-indexed incl. extras), `delivery_in_innings` (1-indexed incl. extras) |
| Legal ball tracking | `is_wide`, `is_noball`, `is_legal_ball` (`!(wide or noball)`), `legal_ball_in_over`, `legal_ball_in_innings` |
| Teams | `batting_team_raw`, `batting_franchise_id`, `bowling_team_raw`, `bowling_franchise_id` |
| Participants | `batter`, `batter_id`, `bowler`, `bowler_id`, `non_striker`, `non_striker_id` |
| Runs & extras | `runs_batter`, `runs_extras`, `runs_total`, `extras_wides`, `extras_noballs`, `extras_byes`, `extras_legbyes`, `extras_penalty`, `extra_types` (pipe-separated) |
| Wickets | `is_wicket`, `wickets_count`, `player_out`, `player_out_id`, `wicket_kind`, `fielders` (pipe-separated) |
| Supplementary (Dataset C, prefixed `supp_`) | `supp_matched`, `supp_bat_pos`, `supp_non_striker_pos`, `supp_valid_ball`, `supp_runs_bowler`, `supp_runs_target`, `supp_review_batter`, `supp_team_reviewed`, `supp_review_decision`, `supp_umpires_call`, `supp_team_runs`, `supp_team_balls`, `supp_team_wicket`, `supp_batter_runs`, `supp_batter_balls`, `supp_bowler_wicket`, `supp_striker_out` |

---

## 3. `players.parquet` / `players.csv`
- **Grain:** One row per unique player (`player_id`).
- **Primary Key:** `player_id` (Cricsheet registry ID; deterministic `NO_REG_<hash>` fallback only if absent).
- **Columns:** `player_id`, `player_name`, `name_variants` (pipe-separated), `has_registry_id`, `matches_listed`, `first_match_date`, `last_match_date`, `teams_played_for_ids`.

---

## 4. `officials.parquet` / `officials.csv`
- **Grain:** One row per `(match_id, role, official_name)` assignment.
- **Columns:** `match_id`, `role` (`umpire`, `tv_umpire`, `reserve_umpire`, `match_referee`), `official_name`, `official_id`.
