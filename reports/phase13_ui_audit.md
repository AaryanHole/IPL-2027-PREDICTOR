# Phase 13 — Frontend UI/UX Audit

## Scope Inspected
- `frontend/src/App.tsx` (15 flat sidebar navigation items, single eager JS bundle)
- `frontend/src/index.css` & `tailwind.config.js` (decorative radial glows, heavy shadows, `rounded-2xl` overuse)
- All `15` pages under `frontend/src/pages/`
- `frontend/src/components/StateViews.tsx`
- `frontend/src/test/App.test.tsx` (`4` passing tests)

## Findings
1. **Navigation density:** 15 ungrouped links in a flat sidebar made it harder for first-time users to distinguish core prediction views from research/validation tools. No collapsible toggle or mobile drawer.
2. **Visual restraint:** Ambient radial gradients and `rounded-2xl` containers with heavy black drop shadows felt decorative rather than like a crisp editorial sports analytics product.
3. **Plain-English explanations missing:** Technical terms (`Elo`, `Log Loss`, `Brier Score`, `ECE`, `Shrinkage`, `MC Sampling CI`, `NRR`, `Squad Strength`) lacked inline tooltips, confidence pills, sample-size indicators, and expandable methodology panels.
4. **Bundle performance:** All 15 pages were eagerly imported into one `672.25 kB` JS chunk (`> 500 kB` Vite warning).
5. **Accessibility:** Sidebar buttons and interactive controls lacked consistent visible keyboard focus rings (`focus-visible:ring-2`) and semantic `aria-label` / `aria-expanded` attributes.

## Redesign Priorities
1. Restrained dark-navy design tokens (`#0a0f1c` canvas, `#101828` surfaces, `#1e293b` borders, crisp `rounded-lg`/`rounded-xl` geometry).
2. Grouped collapsible sidebar across 4 logical sections (`OVERVIEW`, `TEAM & PLAYER ANALYTICS`, `PREDICTION & SIMULATION`, `RESEARCH & VALIDATION`) + responsive mobile drawer + breadcrumbs.
3. Complete 8-component **Feature Explanation System** + global **Analytics Glossary** drawer.
4. `React.lazy` + `Suspense` route splitting for every page while preserving 100% of API contracts and existing tests.
