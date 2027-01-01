# Phase 10 — Ball-by-Ball Match State Engine

Implements a modular, cricket-rule-faithful match-state reconstruction package under `src/match_intelligence/`:

- `innings_state.py` (`InningsState`, `BatterLine`, `BowlerLine`, `PartnershipRecord`): tracks runs, wickets, legal balls, overs, extras breakdown (`wides`, `noballs`, `byes`, `legbyes`, `penalty`), phase splits (`powerplay`, `middle`, `death`), partnerships, fall of wickets, CRR, target, and RRR.
- `match_state.py` (`MatchState`): coordinates regular and Super Over innings with duplicate-delivery key protection `(innings_number, over_number, delivery_in_innings)`.
- `delivery_processor.py` (`apply_delivery`): enforces scoring rules (wides excluded from batter balls faced and legal balls; byes/legbyes/penalties excluded from bowler runs conceded; non-bowler dismissals such as run outs excluded from bowler wickets).
- `live_adapter.py` (`LiveFeedProvider` ABC + `HistoricalReplayProvider`): provider-independent adapter with provenance metadata, freshness timestamps, and offline replay fallback (no external live APIs required).
