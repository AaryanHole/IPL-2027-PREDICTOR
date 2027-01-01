# Phase 12 — Tactical Decision Engine

Package: `src/strategy_intelligence/decision_engine/`

- Evaluates hypothetical 2-over batting and bowling tactical candidates directly through the validated Phase 10 `logistic_regression` in-match win probability engine.
- Each candidate reports current state, assumed 2-over outcome, baseline & projected win probability, delta, historical evidence, sample size, confidence tier, and limitations.
- Clearly distinguishes model estimates from guaranteed causal gains.
