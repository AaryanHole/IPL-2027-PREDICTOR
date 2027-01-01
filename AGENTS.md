# AGENTS.md — IPL 2027 PREDICTOR Project Rules

These rules apply permanently to every phase of the **IPL 2027 PREDICTOR** project. All human contributors and AI coding agents must follow them without exception.

## 1. Engineering & Code Quality
- Use modular, readable, and maintainable Python.
- Use meaningful variable, function, class, and module names.
- Add concise comments explaining important algorithms, assumptions, and non-obvious logic.
- Avoid hardcoded absolute local paths (e.g. `C:\...`); resolve paths relative to the repository root via `pathlib.Path`.
- Keep data processing, feature engineering, model training, prediction, simulation, backend, and frontend strictly separated.
- Avoid unnecessary dependencies and unrelated changes outside the requested phase scope.

## 2. Data Integrity & Scientific Rigor
- **Preserve raw datasets.** Never modify, rename, overwrite, or delete the original ZIP archives or raw extracted files.
- **Never silently discard records.** Document the exact count and reason for every filtered, deduplicated, or imputed record.
- **Never concatenate overlapping datasets blindly.** Verify match IDs, seasons, and delivery keys before joining any sources.
- **Avoid data leakage.** Strictly separate pre-match features, in-match features, and post-match target/outcome fields. No post-match information may enter a pre-match prediction model.
- **Use chronological validation.** Split training, validation, and test sets chronologically by season/date (e.g. expanding-window or rolling-origin CV), never by random shuffling across seasons.
- **Never fabricate cricket statistics.** All metrics, counts, and predictions must be computed from verified data or clearly labeled as unavailable/simulated.

## 3. Open-Source & Cost Constraints
- Prefer free and open-source technologies and local execution.
- Do not introduce paid APIs, commercial SDKs, or cloud service dependencies without explicit approval.
- Do not expose secrets, tokens, or credentials in code, logs, reports, or Git history.

## 4. Safety, Testing & Git Workflow
- Never overwrite existing work without inspecting it first.
- Write automated tests (`tests/`) for all important data, feature, model, and simulation functionality.
- Run the relevant tests and report **actual** execution results rather than assumed results.
- Never force-push, rewrite Git history, create a duplicate repository, or commit large raw/extracted datasets, caches, virtual environments, or temporary artifacts.
- Do not run `git commit` or `git push` without explicit user approval.
