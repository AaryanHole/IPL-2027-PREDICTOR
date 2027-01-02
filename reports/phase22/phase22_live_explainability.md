# Phase 22 — Live Match Explainability

The Phase 10 in-match probability model is exposed through `GET /api/v1/explainability/live-state` and `GET /api/v1/explainability/sensitivity`, allowing any valid match state to be decomposed into exact additive log-odds contributions alongside counterfactual perturbation tests.

## Validation & Guardrails

- Rejects physically impossible match states (e.g., negative runs, wickets outside `[0, 10]`, balls outside `[0, 120]`) with explicit `ValueError`.
- Verifies exact additive reconstruction: `sigmoid(intercept + sum(contributions)) == model_direct_prob` (`reconstruction_abs_error = 0.0` on the reference chase state).
- Clearly flags all attributions and counterfactual deltas as statistical model-input explanations, not causal interventions.
