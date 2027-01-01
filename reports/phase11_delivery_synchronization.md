# Phase 11 — Delivery Synchronization Engine

Package: `src/match_intelligence/synchronization/`

- `event_deduplication.py`: Filters duplicate `(match_id, innings, over, delivery_in_innings)` keys while counting skips.
- `missing_delivery_detection.py`: Detects integer `sequence_id` gaps cleanly **without fabricating missing deliveries**.
- `score_reconciliation.py`: Flags discrepancies when a provider scorecard disagrees with reconstructed delivery totals (`runs`, `wickets`, `legal_balls`).
- `match_state_recovery.py`: Persists and reloads JSON snapshots under gitignored `data/external/live_sync/` so match state survives backend restarts.
- `delivery_sync.py`: Handles both delivery-level and scorecard-only updates, invoking the Phase 10 `DynamicWinProbabilityEngine` only when verified match state changes.
- `synchronization_monitor.py`: Tracks accepted deliveries, duplicates skipped, sequence gaps, scorecard updates, and reconciliation status.
