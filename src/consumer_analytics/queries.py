"""Execute the versioned SQL query library against the analytics database."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def list_queries(sql_dir: str | Path = SQL_DIR) -> list[Path]:
    """Return the .sql files in the library, in filename order."""
    return sorted(Path(sql_dir).glob("*.sql"))


def run_query(conn: sqlite3.Connection, sql_path: str | Path) -> pd.DataFrame:
    """Run a single .sql file and return the result as a DataFrame."""
    sql = Path(sql_path).read_text(encoding="utf-8")
    return pd.read_sql_query(sql, conn)


def run_all_queries(
    conn: sqlite3.Connection, sql_dir: str | Path = SQL_DIR
) -> dict[str, pd.DataFrame]:
    """Run every query in the library, keyed by file stem."""
    return {path.stem: run_query(conn, path) for path in list_queries(sql_dir)}
