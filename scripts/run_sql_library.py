"""Execute the sql/retail/ query library against the retail SQLite database.

Usage:
    python scripts/run_sql_library.py [--db data/processed/retail.db]

Builds the database from the cleaned cache first if it does not exist.
Query outputs are written to results/retail/sql/.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import retail_data, retail_sql  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(
        REPO_ROOT / "data" / "processed" / "retail.db"))
    args = parser.parse_args()
    db_path = Path(args.db)
    if not db_path.exists():
        clean, _ = retail_data.load_or_build(
            REPO_ROOT / "data" / "raw", REPO_ROOT / "data" / "processed")
        retail_sql.build_retail_database(clean, db_path)
    out = REPO_ROOT / "results" / "retail" / "sql"
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        results = retail_sql.run_all_queries(conn)
    for name, frame in results.items():
        frame.to_csv(out / f"{name}.csv", index=False)
        print(f"{name}: {len(frame)} rows -> {out / (name + '.csv')}")


if __name__ == "__main__":
    main()
