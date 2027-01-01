"""Phase 12 — Advanced IPL Cricket Strategy Intelligence, Tactical Analytics & What-If Simulation."""

CURRENT_FRANCHISE_MAP = {
    "RCB_BLR": "RCB",
    "DD": "DC",
    "KXIP": "PBKS",
    "RPS": "RPS",
    "RPSG": "RPS",
}


def canonical_team_code(code: str) -> str:
    c = str(code).upper().strip()
    return CURRENT_FRANCHISE_MAP.get(c, c)


def shrink_rate(observed_num: float, observed_den: float, prior_rate: float, prior_weight: float) -> float:
    """Empirical Bayes shrinkage toward league/position prior to prevent small-sample overconfidence."""
    denom = observed_den + prior_weight
    if denom <= 0:
        return round(prior_rate, 4)
    return round((observed_num + prior_rate * prior_weight) / denom, 4)


def confidence_tier(sample_balls: int, min_low: int = 30, min_med: int = 120, min_high: int = 300) -> str:
    if sample_balls >= min_high:
        return "high"
    if sample_balls >= min_med:
        return "medium"
    if sample_balls >= min_low:
        return "low"
    return "insufficient"
