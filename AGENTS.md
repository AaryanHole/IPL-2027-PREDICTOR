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

## 4. Safety, Testing & Autonomous Git Workflow
- Never overwrite existing work without inspecting it first.
- Write automated tests (`tests/`) for all important data, feature, model, and simulation functionality.
- Run the relevant tests and report **actual** execution results rather than assumed results.

### 4.1 Automatic Commit & Push
Whenever a development phase or approved implementation task is completed:
1. Run all relevant tests.
2. Run the complete regression test suite.
3. Verify generated outputs.
4. Inspect `git diff`.
5. Check for accidental secrets, credentials, and sensitive files.
6. Verify `.gitignore` exclusions.
7. Review all staged files.
8. Commit the completed work.
9. Push the commit to the existing GitHub `origin` automatically.

Do not ask for separate approval for routine commits or pushes.

### 4.2 Commit Policy
- Use descriptive commit messages with format: `Phase N: descriptive implementation summary` (e.g., `Phase 4: implement tournament simulation engine`).
- Keep each phase in a logically separate commit.

### 4.3 Git Safety Rules
- Never force-push.
- Never rewrite existing Git history.
- Never use destructive reset or clean commands.
- Never delete existing project files unnecessarily.
- Never change the `origin` URL without explicit approval.
- Never create a duplicate repository.
- Never commit API keys, passwords, credentials, or `.env` files.
- Never commit original ZIP archives.
- Never commit raw or processed datasets unless explicitly approved.
- Never commit Python caches, virtual environments, temporary files, or unnecessary generated artifacts.
- Preserve existing commits.
- Push only to the existing `main` branch unless a task explicitly establishes another branch.

### 4.4 Failure Handling
- **If tests fail:** investigate and fix relevant problems, rerun the tests, and do not commit a broken implementation.
- **If secrets are detected:** stop and investigate; never push the affected files.
- **If the remote rejects a push** (divergent history, permissions, network, or conflicts): do not force-push or rewrite history; report the exact error and stop.
- **If an operation could destroy existing work:** require explicit approval.

### 4.5 Phase Completion Report Requirements
After each successful phase, report:
- Commit hash, commit message, branch, and push status.
- Files committed and files intentionally excluded.
- Tests executed and actual results.
- Final `git status` and remaining issues.
