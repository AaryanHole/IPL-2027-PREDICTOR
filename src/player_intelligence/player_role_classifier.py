"""Data-driven player role classifier (strictly from historical ball share & WK hints)."""

from __future__ import annotations


def classify_player_role(
    bat_balls: int,
    bowl_balls: int,
    is_wk_hint: bool = False,
) -> str:
    """
    Classify player role without fabricating unsupported labels:
      - 'wicketkeeper_batter' when verified WK hint is true
      - 'insufficient_data' when total prior involvement < 30 balls
      - 'batter' when batting share >= 0.75
      - 'bowler' when batting share <= 0.25
      - 'allrounder' otherwise
    """
    if is_wk_hint:
        return "wicketkeeper_batter"
    total = int(bat_balls) + int(bowl_balls)
    if total < 30:
        return "insufficient_data"
    share = int(bat_balls) / total
    if share >= 0.75:
        return "batter"
    if share <= 0.25:
        return "bowler"
    return "allrounder"
