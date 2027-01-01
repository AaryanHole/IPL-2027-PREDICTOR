"""Pure normalizers translating external free-tier JSON responses into canonical schemas."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from src.match_intelligence.providers.base_provider import NormalizedMatch, NormalizedScorecard

_SCORE_RE = re.compile(r"(\d+)\s*/\s*(\d+)\s*(?:\(\s*([\d.]+)\s*\))?")


def parse_compact_score(score_str: str | None) -> tuple[int, int, str, int] | None:
    """Parse strings like '161/5 (18.0)' into (runs, wickets, overs_str, legal_balls)."""
    if not score_str:
        return None
    m = _SCORE_RE.search(str(score_str))
    if not m:
        return None
    runs = int(m.group(1))
    wkts = int(m.group(2))
    overs_raw = m.group(3) or "0.0"
    if "." in overs_raw:
        ov, bl = overs_raw.split(".", 1)
        legal = int(ov) * 6 + min(5, int(bl[:1] or "0"))
    else:
        legal = int(overs_raw) * 6
    return runs, wkts, f"{legal // 6}.{legal % 6}", legal


def normalize_cricketdata_match(raw: dict[str, Any], retrieved_at: str | None = None) -> NormalizedMatch:
    """Normalize a CricketData.org `/v1/cricScore` or `/v1/currentMatches` item."""
    now = retrieved_at or datetime.now(timezone.utc).isoformat()
    ms = str(raw.get("ms") or raw.get("status") or "").lower()
    if "live" in ms or bool(raw.get("matchStarted", False) and not raw.get("matchEnded", False)):
        status = "live"
    elif "result" in ms or "won" in ms or bool(raw.get("matchEnded", False)):
        status = "completed"
    elif "fixture" in ms or "upcoming" in ms or not raw.get("matchStarted", False):
        status = "upcoming"
    else:
        status = "unknown"

    teams = raw.get("teams") if isinstance(raw.get("teams"), list) else []
    t1 = str(raw.get("t1") or (teams[0] if len(teams) > 0 else "TBD"))
    t2 = str(raw.get("t2") or (teams[1] if len(teams) > 1 else "TBD"))
    return NormalizedMatch(
        match_id=str(raw.get("id") or ""),
        provider="cricketdata",
        title=str(raw.get("name") or f"{t1} vs {t2}"),
        team1=t1,
        team2=t2,
        status=status,
        status_text=str(raw.get("status") or ms or "Status unavailable"),
        venue=str(raw.get("venue") or "Unknown"),
        series=str(raw.get("series") or raw.get("series_id") or ""),
        start_time_utc=str(raw.get("dateTimeGMT")) if raw.get("dateTimeGMT") else None,
        provider_timestamp=str(raw.get("dateTimeGMT")) if raw.get("dateTimeGMT") else None,
        retrieved_at=now,
        data_mode="PERIODIC SCORECARD",
        is_live=(status == "live"),
        team1_score=str(raw.get("t1s")) if raw.get("t1s") else None,
        team2_score=str(raw.get("t2s")) if raw.get("t2s") else None,
        ball_by_ball_available=False,
        attribution="Data via CricketData.org free tier (100 hits/day)",
    )


def normalize_cricketdata_scorecard(raw: dict[str, Any], retrieved_at: str | None = None) -> NormalizedScorecard | None:
    """Extract a periodic scorecard from CricketData.org match info (no fabricated deliveries)."""
    now = retrieved_at or datetime.now(timezone.utc).isoformat()
    scores = raw.get("score") if isinstance(raw.get("score"), list) else []
    if scores:
        last = scores[-1]
        runs = int(last.get("r", 0))
        wkts = int(last.get("w", 0))
        ov_str = str(last.get("o", "0.0"))
        parsed = parse_compact_score(f"{runs}/{wkts} ({ov_str})")
        legal = parsed[3] if parsed else 0
        inn_num = len(scores)
        team_label = str(last.get("inning") or "Batting side").replace(" Inning 1", "").replace(" Inning 2", "")
    else:
        parsed = parse_compact_score(raw.get("t2s")) or parse_compact_score(raw.get("t1s"))
        if parsed is None:
            return None
        runs, wkts, ov_str, legal = parsed
        inn_num = 2 if raw.get("t2s") else 1
        team_label = str(raw.get("t2") if inn_num == 2 else raw.get("t1") or "Batting side")

    return NormalizedScorecard(
        match_id=str(raw.get("id") or ""),
        provider="cricketdata",
        data_mode="PERIODIC SCORECARD",
        is_live=bool(raw.get("matchStarted", False) and not raw.get("matchEnded", False)),
        status_text=str(raw.get("status") or ""),
        innings_number=inn_num,
        batting_team=team_label,
        bowling_team="Opponent",
        runs=runs,
        wickets=wkts,
        overs=ov_str,
        legal_balls=legal,
        provider_timestamp=str(raw.get("dateTimeGMT")) if raw.get("dateTimeGMT") else None,
        retrieved_at=now,
        note="Free-tier periodic scorecard only; ball-by-ball deliveries are unavailable on CricketData free tier.",
    )


def normalize_sportscore_match(raw: dict[str, Any], retrieved_at: str | None = None) -> NormalizedMatch:
    """Normalize a SportScore public cricket event payload."""
    now = retrieved_at or datetime.now(timezone.utc).isoformat()
    home = raw.get("home_team") if isinstance(raw.get("home_team"), dict) else {}
    away = raw.get("away_team") if isinstance(raw.get("away_team"), dict) else {}
    t1 = str(home.get("name") or raw.get("home_name") or "TBD")
    t2 = str(away.get("name") or raw.get("away_name") or "TBD")
    st_raw = str(raw.get("status") or "").lower()
    if st_raw in ("inprogress", "live", "1st_innings", "2nd_innings"):
        status = "live"
    elif st_raw in ("finished", "completed", "ended"):
        status = "completed"
    elif st_raw in ("notstarted", "upcoming", "scheduled"):
        status = "upcoming"
    else:
        status = "unknown"

    hs = raw.get("home_score")
    aws = raw.get("away_score")
    t1s = str(hs.get("display") if isinstance(hs, dict) else hs) if hs is not None else None
    t2s = str(aws.get("display") if isinstance(aws, dict) else aws) if aws is not None else None
    return NormalizedMatch(
        match_id=str(raw.get("id") or ""),
        provider="sportscore",
        title=str(raw.get("name") or f"{t1} vs {t2}"),
        team1=t1,
        team2=t2,
        status=status,
        status_text=str(raw.get("status_description") or st_raw or "Status unavailable"),
        venue=str(raw.get("venue") or "Unknown"),
        series=str(raw.get("league_name") or raw.get("tournament") or ""),
        start_time_utc=str(raw.get("start_at")) if raw.get("start_at") else None,
        provider_timestamp=str(raw.get("updated_at") or raw.get("start_at") or "") or None,
        retrieved_at=now,
        data_mode="PERIODIC SCORECARD",
        is_live=(status == "live"),
        team1_score=t1s,
        team2_score=t2s,
        ball_by_ball_available=False,
        attribution="Powered by SportScore (https://sportscore.com)",
    )
