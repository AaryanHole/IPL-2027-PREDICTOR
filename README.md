# IPL 2027 PREDICTOR

An academic machine learning project aimed at estimating calibrated win probabilities for **IPL 2027** using historical Indian Premier League ball-by-ball and match-level data (2008–2026), chronological validation, and (in later phases) Monte Carlo tournament simulation.

> **Current Status:** **Phase 1 Complete** — Canonical Historical Data Pipeline built, enriched (100% verified), exported to Parquet/CSV, and validated (14/14 checks passed). No ML models, predictions, backend, or frontend have been implemented yet.

## Repository Structure

```text
IPL-2027-PREDICTOR/
├── archive (1).zip          # Original raw archive — Extended IPL CSV (preserved)
├── archive (2).zip          # Original raw archive — IPL CSV bundle (preserved)
├── archive (3).zip          # Original raw archive — Cricsheet JSON (preserved)
├── data/
│   ├── raw/                 # Extracted raw datasets (gitignored, never modified)
│   │   ├── cricsheet_json/
│   │   ├── ipl_csv_bundle/
│   │   └── ipl_extended_csv/
│   ├── processed/           # Canonical Parquet & CSV outputs (Phase 1, gitignored)
│   │   ├── matches.parquet / matches.csv
│   │   ├── deliveries.parquet / deliveries.csv
│   │   ├── players.parquet / players.csv
│   │   └── officials.parquet / officials.csv
│   └── external/            # External IPL 2027 squad/schedule data (future phases)
├── notebooks/               # Exploratory analysis notebooks (future phases)
├── reports/
│   ├── dataset_audit.md / dataset_audit.json
│   ├── canonical_schema.md
│   ├── data_engineering_report.md
│   ├── data_quality_report.md
│   └── phase1_validation.json
├── scripts/
│   ├── audit_datasets.py    # Phase 0 reusable raw dataset audit script
│   └── run_ingestion.py     # Phase 1 canonical ingestion CLI runner
├── src/
│   ├── data_processing/     # Parsers, normalizers, enrichment, validation & pipeline
│   ├── feature_engineering/ # Leak-free pre-match & in-match features (future)
│   ├── models/              # Model training & chronological CV (future)
│   ├── prediction/          # Probability estimation & explanations (future)
│   └── simulation/          # Monte Carlo tournament simulation (future)
├── backend/                 # API layer (future phase)
├── frontend/                # Interactive dashboard (future phase)
├── models/                  # Saved model artifacts (gitignored)
├── tests/
│   ├── test_data_audit.py       # Phase 0 audit tests
│   └── test_phase1_pipeline.py  # Phase 1 parser, normalizer, enrichment & integration tests
├── AGENTS.md                # Permanent engineering, ML & safety rules
├── requirements.txt         # Phase 0 & Phase 1 dependencies
└── .gitignore
```

## Dataset Sources

- **Primary Source:** `data/raw/cricsheet_json/` — 1,243 official Cricsheet IPL match JSONs (2008–2026, v1.0.0/v1.1.0).
- **Supplementary Source:** `data/raw/ipl_extended_csv/IPL.csv` — 295,732 deliveries with batting position, DRS, and cumulative state fields (100% matched & verified without overriding primary fields).
- **Cross-Validation Source:** `data/raw/ipl_csv_bundle/` — Verified 100% match-ID overlap in Phase 0.

## Running the Pipeline & Validation

```bash
# Phase 0 raw dataset audit (Python stdlib only)
python scripts/audit_datasets.py

# Phase 1 canonical ingestion, enrichment, Parquet/CSV export & 14-check validation
python scripts/run_ingestion.py

# Run all automated tests
pytest -v
```

*(On Windows systems with multiple Python installations, use the Python environment containing `pandas`, `pyarrow`, and `pytest`.)*

## Project Rules

See [AGENTS.md](AGENTS.md) for permanent rules governing raw data preservation, leakage prevention, chronological validation, open-source constraints, testing, and Git safety.
