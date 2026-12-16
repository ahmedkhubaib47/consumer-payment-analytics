"""Download the UCI Online Retail II archive into data/raw/ (gitignored).

Usage:
    python scripts/download_data.py [--force]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import retail_data  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true",
                        help="re-download even if the archive exists")
    args = parser.parse_args()
    dest = retail_data.download_dataset(REPO_ROOT / "data" / "raw",
                                        force=args.force)
    print(f"Archive: {dest} ({dest.stat().st_size:,} bytes)")
    print(f"SHA-256: {retail_data.sha256_of(dest)}")
    print(f"Source: {retail_data.DATASET_URL}")


if __name__ == "__main__":
    main()
