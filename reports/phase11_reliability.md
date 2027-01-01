# Phase 11 — Reliability & Performance Controls

- **Quota Accounting:** `QuotaTracker` enforces daily UTC limits (`100`/day for CricketData, `10,000`/day for SportScore) so free quotas are never exceeded.
- **Caching:** `TTLCache` caches provider responses (`120s` CricketData, `60s` SportScore).
- **Timeout & Backoff:** `httpx.Client(timeout=6.0)` with bounded single retry.
- **Circuit Breaker:** Opens after `3` consecutive failures with cooldown recovery (`120s–180s`).
- **Duplicate Refresh Protection:** Backend `POST /api/v1/match-intelligence/live/providers/refresh` prevents overlapping refresh jobs via thread lock.
- **Offline Fallback:** If no optional provider is configured or reachable, the Match Centre cleanly falls back to offline `HISTORICAL REPLAY`.
