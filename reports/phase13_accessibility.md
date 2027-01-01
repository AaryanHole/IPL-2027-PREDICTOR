# Phase 13 — Accessibility & Performance

## Accessibility
- Global visible keyboard focus rings (`:focus-visible` 2px solid `#38bdf8`, `outline-offset: 2px`).
- `aria-label`, `aria-expanded`, `aria-current="page"`, `role="tooltip"`, and `role="dialog"` on sidebar toggles, tooltips, collapsible panels, mobile drawer, and glossary modal.
- Responsive mobile top bar & slide-over navigation drawer (`< lg`).

## Performance
- Route-level code splitting via `React.lazy` + `Suspense` for all 15 pages.
- Entry bundle size reduced by **~73%** (`672.25 kB` -> `179.97 kB`, `56.86 kB` gzipped), eliminating Vite's chunk-size warning.
