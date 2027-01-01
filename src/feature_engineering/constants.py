"""
Shared constants and documented thresholds for Phase 2 feature engineering.
"""

from __future__ import annotations

# T20 innings phase boundaries (0-indexed over numbers from Cricsheet).
PHASE_OVERS: dict[str, tuple[int, int]] = {
    "pp": (0, 5),       # Powerplay: overs 1-6 (0-indexed 0..5)
    "mid": (6, 14),     # Middle overs: overs 7-15 (0-indexed 6..14)
    "death": (15, 19),  # Death overs: overs 16-20 (0-indexed 15..19)
}

# Elo rating parameters (explicitly documented; updated strictly post-date).
ELO_INITIAL_RATING: float = 1500.0
ELO_K_FACTOR: float = 24.0
ELO_SCALE: float = 400.0
ELO_SEASON_REGRESSION: float = 0.25  # Pull 25% toward 1500 at start of each new season.

# Minimum sample-size thresholds for rate/ratio reliability flags.
MIN_TEAM_MATCHES_FOR_CONSISTENCY: int = 3
MIN_BAT_BALLS_FOR_RATE: int = 30
MIN_BOWL_BALLS_FOR_RATE: int = 30
MIN_VENUE_MATCHES_RELIABLE: int = 5
MIN_H2H_MATCHES_RELIABLE: int = 3

# Wicket kinds credited to the bowler (excludes run out, retired hurt/out, obstructing).
BOWLER_WICKET_KINDS: frozenset[str] = frozenset(
    {
        "bowled",
        "caught",
        "caught and bowled",
        "lbw",
        "stumped",
        "hit wicket",
    }
)


def get_phase(over_number: int) -> str:
    """Map 0-indexed over number to T20 phase key ('pp', 'mid', or 'death')."""
    if over_number <= 5:
        return "pp"
    if over_number <= 14:
        return "mid"
    return "death"


def get_franchise_key(franchise_id: str, current_franchise_id: str | None) -> str:
    """
    Resolve continuous franchise key for Elo & longitudinal strength tracking.

    Renamed active franchises share continuity (DD->DC, KXIP->PBKS, RCB_BLR->RCB).
    Defunct/temporary franchises (DCH, PWI, KTK, GL, RPS) keep separate keys.
    """
    if current_franchise_id is not None and str(current_franchise_id).strip() and str(current_franchise_id) != "nan":
        return str(current_franchise_id)
    return str(franchise_id)
