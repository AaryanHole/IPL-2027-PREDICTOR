# IPL 2027 PREDICTOR — Phase 9 Data Monitoring Report

- **Module:** `src/data_processing/ipl2027_final/refresh_monitor.py`
- **Tracked artifacts:** Local Parquet/JSON/model artifacts with byte sizes, timestamps, and truncated SHA-256 fingerprints.
- **External sources monitored:** Cricsheet historical archive, official `iplt20.com` 2027 squads, and official `iplt20.com` 2027 fixture schedule.
- **Safety guarantee:** Failed, empty, or lower-confidence fetches never overwrite verified local snapshots (`checked_no_overwrite`).
