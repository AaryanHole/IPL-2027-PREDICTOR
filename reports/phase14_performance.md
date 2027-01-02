# Phase 14 — Performance Summary

- Route-level `React.lazy` + `Suspense` code splitting across all 15 pages keeps entry JS at **`~180 kB`** (`~57 kB` gzipped), eliminating monolithic bundle warnings.
- FastAPI responses cached server-side (`@lru_cache`) for canonical historical Parquet datasets and replay payloads.
- External live providers remain disabled by default, guaranteeing zero redundant outbound API calls and instant offline loading.
