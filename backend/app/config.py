"""Application configuration for the IPL 2027 PREDICTOR FastAPI backend."""

from __future__ import annotations

from pathlib import Path

# Resolve repository root relative to this module (no hardcoded local paths).
REPO_ROOT: Path = Path(__file__).resolve().parent.parent.parent
DATA_PROCESSED_DIR: Path = REPO_ROOT / "data" / "processed"
REPORTS_DIR: Path = REPO_ROOT / "reports"
MODELS_DIR: Path = REPO_ROOT / "models"

API_PREFIX: str = "/api/v1"
APP_TITLE: str = "IPL 2027 PREDICTOR API"
APP_VERSION: str = "1.0.0"

# Explicit local CORS origins for Vite dev & preview servers.
CORS_ORIGINS: list[str] = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:5174",
    "http://localhost:5174",
    "http://127.0.0.1:4173",
    "http://localhost:4173",
]

DEFAULT_HOST: str = "127.0.0.1"
DEFAULT_PORT: int = 8000

ACTIVE_10_TEAMS: tuple[str, ...] = (
    "CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH",
)

TEAM_FULL_NAMES: dict[str, str] = {
    "CSK": "Chennai Super Kings",
    "DC": "Delhi Capitals",
    "GT": "Gujarat Titans",
    "KKR": "Kolkata Knight Riders",
    "LSG": "Lucknow Super Giants",
    "MI": "Mumbai Indians",
    "PBKS": "Punjab Kings",
    "RCB": "Royal Challengers Bengaluru",
    "RR": "Rajasthan Royals",
    "SRH": "Sunrisers Hyderabad",
}

TEAM_COLORS: dict[str, str] = {
    "CSK": "#F9CD05",
    "DC": "#2563EB",
    "GT": "#1E3A8A",
    "KKR": "#7C3AED",
    "LSG": "#06B6D4",
    "MI": "#004BA0",
    "PBKS": "#EF4444",
    "RCB": "#DC2626",
    "RR": "#EC4899",
    "SRH": "#F97316",
}

MIN_SIMULATIONS: int = 1_000
MAX_SIMULATIONS: int = 100_000
