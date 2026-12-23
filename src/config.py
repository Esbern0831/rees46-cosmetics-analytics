"""Project paths shared by the pipeline, analysis and dashboard."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
EXTRACTED_DIR = RAW_DIR / "extracted"
PROCESSED_DIR = ROOT / "data" / "processed"
DASHBOARD_DATA_DIR = ROOT / "dashboard_data"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

DB_PATH = PROCESSED_DIR / "rees46.duckdb"
CSV_GLOB = str(EXTRACTED_DIR / "*.csv")


def ensure_directories() -> None:
    for directory in (PROCESSED_DIR, DASHBOARD_DATA_DIR, REPORTS_DIR, FIGURES_DIR):
        directory.mkdir(parents=True, exist_ok=True)
