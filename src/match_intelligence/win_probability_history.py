"""Ball-by-ball win probability progression tracker."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class WinProbabilityHistory:
    match_id: str
    team1: str
    team2: str
    entries: list[dict[str, Any]] = field(default_factory=list)

    def record(
        self,
        seq: int,
        innings_number: int,
        overs_str: str,
        score: str,
        runs: int,
        wickets: int,
        target: int | None,
        rrr: float | None,
        crr: float,
        prob_team1: float,
        event_label: str,
        is_wicket: bool = False,
        is_legal_ball: bool = True,
        runs_total: int = 0,
    ) -> dict[str, Any]:
        p1 = round(max(0.0, min(1.0, float(prob_team1))), 4)
        p2 = round(1.0 - p1, 4)
        entry = {
            "seq": seq,
            "innings_number": innings_number,
            "overs_str": overs_str,
            "score": score,
            "runs": runs,
            "wickets": wickets,
            "target": target,
            "rrr": rrr,
            "crr": crr,
            "win_prob_team1": p1,
            "win_prob_team2": p2,
            "event_label": event_label,
            "is_wicket": is_wicket,
            "is_legal_ball": is_legal_ball,
            "runs_total": runs_total,
        }
        self.entries.append(entry)
        return entry

    def to_dict(self) -> dict[str, Any]:
        return {
            "match_id": self.match_id,
            "team1": self.team1,
            "team2": self.team2,
            "count": len(self.entries),
            "entries": self.entries,
        }
