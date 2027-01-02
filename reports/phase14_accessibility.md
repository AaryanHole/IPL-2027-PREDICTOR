# Phase 14 — Accessibility Verification

- Keyboard-reachable focus indicators (`:focus-visible` 2px solid `#38bdf8`, `outline-offset: 2px`) active globally.
- Accessible names (`aria-label`) on sidebar collapse/expand, mobile menu, glossary drawer, and every `MetricInfoTooltip` button.
- Semantic roles (`role="tooltip"`, `role="dialog"`, `role="alert"`, `role="status"`, `aria-current="page"`, `aria-expanded`).
- Click-activated tooltips work cleanly without mouse-only hover dependency.
- All charts are accompanied by tabular summaries and plain-English captions.
