"""
Explicit, documented historical IPL team & franchise normalization.

Preserves:
  1. source_team_name     - exact raw string from the source dataset.
  2. franchise_id         - canonical historical franchise identifier.
  3. display_name         - standardized readable team name.
  4. current_franchise_id - active franchise ID if renamed; None if defunct/temporary.

Defunct franchises (Deccan Chargers, Pune Warriors, Kochi Tuskers Kerala,
Gujarat Lions, Rising Pune Supergiant(s)) are NOT merged into active franchises.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TeamMapping:
    source_team_name: str
    franchise_id: str
    display_name: str
    current_franchise_id: str | None
    status: str  # "active", "renamed", "defunct", "temporary", "unknown"
    note: str


# Complete mapping covering all 19 raw team strings verified in Phase 0.
TEAM_MAPPINGS: dict[str, TeamMapping] = {
    "Chennai Super Kings": TeamMapping(
        "Chennai Super Kings", "CSK", "Chennai Super Kings", "CSK", "active", "Active franchise"
    ),
    "Mumbai Indians": TeamMapping(
        "Mumbai Indians", "MI", "Mumbai Indians", "MI", "active", "Active franchise"
    ),
    "Kolkata Knight Riders": TeamMapping(
        "Kolkata Knight Riders", "KKR", "Kolkata Knight Riders", "KKR", "active", "Active franchise"
    ),
    "Rajasthan Royals": TeamMapping(
        "Rajasthan Royals", "RR", "Rajasthan Royals", "RR", "active", "Active franchise"
    ),
    "Sunrisers Hyderabad": TeamMapping(
        "Sunrisers Hyderabad", "SRH", "Sunrisers Hyderabad", "SRH", "active", "Active franchise (2013-present)"
    ),
    "Gujarat Titans": TeamMapping(
        "Gujarat Titans", "GT", "Gujarat Titans", "GT", "active", "Active franchise (2022-present)"
    ),
    "Lucknow Super Giants": TeamMapping(
        "Lucknow Super Giants", "LSG", "Lucknow Super Giants", "LSG", "active", "Active franchise (2022-present)"
    ),
    # Renamed franchises: historical identity preserved separately from current franchise ID.
    "Delhi Daredevils": TeamMapping(
        "Delhi Daredevils",
        "DD",
        "Delhi Daredevils",
        "DC",
        "renamed",
        "Renamed to Delhi Capitals prior to 2019 season",
    ),
    "Delhi Capitals": TeamMapping(
        "Delhi Capitals",
        "DC",
        "Delhi Capitals",
        "DC",
        "active",
        "Active franchise (formerly Delhi Daredevils, 2008-2018)",
    ),
    "Kings XI Punjab": TeamMapping(
        "Kings XI Punjab",
        "KXIP",
        "Kings XI Punjab",
        "PBKS",
        "renamed",
        "Renamed to Punjab Kings prior to 2021 season",
    ),
    "Punjab Kings": TeamMapping(
        "Punjab Kings",
        "PBKS",
        "Punjab Kings",
        "PBKS",
        "active",
        "Active franchise (formerly Kings XI Punjab, 2008-2020)",
    ),
    "Royal Challengers Bangalore": TeamMapping(
        "Royal Challengers Bangalore",
        "RCB_BLR",
        "Royal Challengers Bangalore",
        "RCB",
        "renamed",
        "Renamed to Royal Challengers Bengaluru prior to 2024 season",
    ),
    "Royal Challengers Bengaluru": TeamMapping(
        "Royal Challengers Bengaluru",
        "RCB",
        "Royal Challengers Bengaluru",
        "RCB",
        "active",
        "Active franchise (formerly Royal Challengers Bangalore, 2008-2023)",
    ),
    # Defunct / temporary franchises: kept strictly distinct from active franchises.
    "Deccan Chargers": TeamMapping(
        "Deccan Chargers",
        "DCH",
        "Deccan Chargers",
        None,
        "defunct",
        "Defunct Hyderabad franchise (2008-2012); NOT merged with SRH",
    ),
    "Kochi Tuskers Kerala": TeamMapping(
        "Kochi Tuskers Kerala",
        "KTK",
        "Kochi Tuskers Kerala",
        None,
        "defunct",
        "Defunct franchise (2011 only)",
    ),
    "Pune Warriors": TeamMapping(
        "Pune Warriors",
        "PWI",
        "Pune Warriors India",
        None,
        "defunct",
        "Defunct franchise (2011-2013); NOT merged with RPS",
    ),
    "Gujarat Lions": TeamMapping(
        "Gujarat Lions",
        "GL",
        "Gujarat Lions",
        None,
        "temporary",
        "Temporary Rajkot franchise (2016-2017); NOT merged with GT",
    ),
    "Rising Pune Supergiant": TeamMapping(
        "Rising Pune Supergiant",
        "RPS",
        "Rising Pune Supergiant",
        None,
        "temporary",
        "Temporary Pune franchise (2016-2017); 2017 singular spelling normalized with 2016 plural",
    ),
    "Rising Pune Supergiants": TeamMapping(
        "Rising Pune Supergiants",
        "RPS",
        "Rising Pune Supergiant",
        None,
        "temporary",
        "2016 plural spelling variant of Rising Pune Supergiant (same franchise)",
    ),
}


def normalize_team(raw_name: str | None) -> TeamMapping:
    """
    Resolve a raw source team name to its documented TeamMapping.

    Unknown or empty team names are explicitly returned with franchise_id='UNKNOWN'
    rather than being silently dropped or guessed.
    """
    if raw_name is None:
        return TeamMapping("", "UNKNOWN", "Unknown", None, "unknown", "Missing team name")
    cleaned = " ".join(raw_name.strip().split())
    if not cleaned:
        return TeamMapping(raw_name, "UNKNOWN", "Unknown", None, "unknown", "Blank team name")
    if cleaned in TEAM_MAPPINGS:
        return TEAM_MAPPINGS[cleaned]
    return TeamMapping(
        cleaned,
        "UNKNOWN",
        cleaned,
        None,
        "unknown",
        f"Unmapped team name encountered: {cleaned!r}",
    )


def get_team_mapping_records() -> list[dict[str, str | None]]:
    """Return serializable list of all documented team mappings."""
    return [
        {
            "source_team_name": m.source_team_name,
            "franchise_id": m.franchise_id,
            "display_name": m.display_name,
            "current_franchise_id": m.current_franchise_id,
            "status": m.status,
            "note": m.note,
        }
        for m in sorted(TEAM_MAPPINGS.values(), key=lambda x: x.source_team_name)
    ]
