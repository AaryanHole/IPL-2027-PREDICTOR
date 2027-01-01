"""Backend launcher bound to 127.0.0.1 by default."""

from __future__ import annotations

import sys
from pathlib import Path

import uvicorn

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.config import DEFAULT_HOST, DEFAULT_PORT  # noqa: E402

if __name__ == "__main__":
    uvicorn.run("backend.app.main:app", host=DEFAULT_HOST, port=DEFAULT_PORT, reload=False)
