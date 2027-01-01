# Phase 10 — Historical Match Replay Engine

`src/match_intelligence/replay_engine.py` replays any historical Cricsheet IPL match sequentially from `data/processed/matches.parquet` and `data/processed/deliveries.parquet`, producing:

- Ball-by-ball `MatchState` progression
- Dynamic win probability history (`WinProbabilityHistory`)
- Rolling momentum swings (`compute_momentum_series`, 12-ball window)
- Batting, bowling, partnership, and pressure analytics per innings

## Conservation Verification

Checked `12` historical matches (`10` most recent including the `2026` Final `1535465` + `2` Super Over matches): **`12/12` exact run and delivery conservation matches** (`0` mismatches). See `reports/phase10_validation.json` for full per-match checks.
