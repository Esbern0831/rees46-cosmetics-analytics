"""Extract the downloaded Kaggle archive into data/raw/extracted."""

from __future__ import annotations

import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "raw" / "ecommerce-events-history-in-cosmetics-shop.zip"
OUTPUT_DIR = ROOT / "data" / "raw" / "extracted"


def main() -> None:
    if not ARCHIVE.exists():
        raise SystemExit(f"Archive not found: {ARCHIVE}. Run download_dataset.py first.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        for member in archive.infolist():
            if member.is_dir() or not member.filename.lower().endswith(".csv"):
                continue
            destination = (OUTPUT_DIR / Path(member.filename).name).resolve()
            if destination.parent != OUTPUT_DIR.resolve():
                raise RuntimeError(f"Unexpected path in archive: {member.filename}")
            if destination.exists() and destination.stat().st_size == member.file_size:
                print(f"Already extracted: {destination.name}")
                continue
            print(f"Extracting {member.filename} ({member.file_size / 1e6:,.1f} MB)")
            with archive.open(member) as source, destination.open("wb") as target:
                while chunk := source.read(8 * 1024 * 1024):
                    target.write(chunk)
    files = sorted(OUTPUT_DIR.glob("*.csv"))
    print(f"Extracted {len(files)} CSV files, {sum(f.stat().st_size for f in files) / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
