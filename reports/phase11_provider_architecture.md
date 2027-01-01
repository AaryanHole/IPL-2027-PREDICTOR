# Phase 11 — Optional Free Live Provider Architecture

Package: `src/match_intelligence/providers/`

- `base_provider.py`: `BaseCricketProvider` ABC, explicit `ProviderCapabilities`, and normalized dataclasses (`NormalizedMatch`, `NormalizedScorecard`, `NormalizedDelivery`).
- `cricketdata_provider.py`: Optional free-tier adapter for **CricketData.org** (100 hits/day, server-side `CRICKETDATA_API_KEY` env var only, never calls paid/fantasy endpoints).
- `sportscore_provider.py`: Optional free-tier adapter for **SportScore** (no API key required, `ENABLE_SPORTSCORE_FEED=true`, mandatory `Powered by SportScore` attribution).
- `mock_provider.py`: Offline deterministic fixture provider supporting both delivery-level and scorecard-only modes.
- `response_normalizer.py`: Pure JSON-to-dataclass normalizers.
- `provider_health.py`: Thread-safe `QuotaTracker`, `TTLCache`, `CircuitBreaker`, and `ProviderHealthMonitor`.
- `provider_registry.py`: Discovers configured providers and falls back cleanly to `HistoricalReplayProvider` (`HISTORICAL REPLAY`).
