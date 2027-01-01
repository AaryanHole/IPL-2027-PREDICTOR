# IPL 2027 PREDICTOR — Tournament Configuration Specification

> **IMPORTANT:** The official IPL 2027 league schedule and final tournament regulations are **not yet confirmed**. The configuration used in Phase 4 is an **illustrative, balanced 10-team, 70-match proxy** strictly for simulation testing and baseline probability estimation.

---

## 1. Illustrative League Format (`build_illustrative_ipl_2027_config`)

- **Participating teams (10):** `CSK`, `DC`, `GT`, `KKR`, `LSG`, `MI`, `PBKS`, `RCB`, `RR`, `SRH`
- **Total league fixtures:** `70` (`14` matches per team — single round-robin `45` + 2-group extra fixtures `25`)
- **Points system:** Win = `2`, Tie = `1` (or resolved via Super Over in playoff/knockout), No Result = `1`, Loss = `0`
- **Washout / no-result probability:** `0.0072` (historical rate: `9 / 1,243` matches)
- **Playoff qualification:** Top `4` teams by Points, then approximate NRR tiebreaker (replaceable hook)

---

## 2. Standard IPL 4-Team Playoff Bracket

1. **Qualifier 1:** Rank 1 vs Rank 2
2. **Eliminator:** Rank 3 vs Rank 4
3. **Qualifier 2:** Loser(Qualifier 1) vs Winner(Eliminator)
4. **Final:** Winner(Qualifier 1) vs Winner(Qualifier 2)

---

## 3. Replacing with Official IPL 2027 Schedule

Load any verified schedule JSON directly via:
```python
from pathlib import Path
from src.simulation.tournament_config import TournamentConfig

cfg = TournamentConfig.from_json(Path("data/external/ipl_2027_schedule.json"))
```
All fixtures are validated for no self-matches, valid team IDs, non-negative points ordering, and `playoff_teams == 4`.
