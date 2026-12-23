"""Download the REES46 cosmetics-shop dataset from Kaggle without credentials.

The public Kaggle API redirects to a signed Google Storage URL. Downloads are
resumable so an interrupted transfer can continue where it stopped.
"""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "mkechinov/ecommerce-events-history-in-cosmetics-shop"
)
EXPECTED_BYTES = 450_866_572
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
ARCHIVE = RAW_DIR / "ecommerce-events-history-in-cosmetics-shop.zip"
PARTIAL = ARCHIVE.with_suffix(ARCHIVE.suffix + ".part")
CHUNK_SIZE = 1024 * 1024


def file_size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def download() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if ARCHIVE.exists() and file_size(ARCHIVE) == EXPECTED_BYTES:
        print(f"Already downloaded: {ARCHIVE} ({EXPECTED_BYTES:,} bytes)")
        return

    downloaded = file_size(PARTIAL)
    if downloaded > EXPECTED_BYTES:
        raise RuntimeError(f"Partial file is larger than expected: {PARTIAL}")

    headers = {"User-Agent": "Mozilla/5.0"}
    if downloaded:
        headers["Range"] = f"bytes={downloaded}-"
        print(f"Resuming at {downloaded:,} bytes")
    else:
        print("Starting fresh download")

    request = urllib.request.Request(URL, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=120) as response, PARTIAL.open(
            "ab" if downloaded else "wb"
        ) as output:
            if downloaded and response.status != 206:
                print("Server did not honor Range; restarting download")
                output.seek(0)
                output.truncate()
                downloaded = 0

            started = time.monotonic()
            start_size = downloaded
            last_report = downloaded
            while True:
                block = response.read(CHUNK_SIZE)
                if not block:
                    break
                output.write(block)
                downloaded += len(block)
                if downloaded - last_report >= 20 * 1024 * 1024:
                    elapsed = max(time.monotonic() - started, 0.001)
                    speed = (downloaded - start_size) / elapsed / 1e6
                    print(
                        f"{downloaded / 1e6:,.1f} / {EXPECTED_BYTES / 1e6:,.1f} MB "
                        f"({downloaded / EXPECTED_BYTES:.1%}, {speed:.1f} MB/s)",
                        flush=True,
                    )
                    last_report = downloaded
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Download failed with HTTP {error.code}: {error.reason}") from error

    actual = file_size(PARTIAL)
    if actual != EXPECTED_BYTES:
        raise RuntimeError(
            f"Download incomplete: got {actual:,} bytes, expected {EXPECTED_BYTES:,}"
        )
    PARTIAL.replace(ARCHIVE)
    print(f"Done: {ARCHIVE} ({actual:,} bytes)")


if __name__ == "__main__":
    try:
        download()
    except Exception as error:  # noqa: BLE001
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
