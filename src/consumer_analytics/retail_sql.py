"""SQLite database and SQL library execution for the retail dataset.

The cleaned line-level table is loaded into ``retail_lines`` and every
query in ``sql/retail/`` is executed against it.  ``verify_against_pandas``
cross-checks headline SQL outputs against independent pandas computations
so the two implementations validate each other.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parents[2] / "sql" / "retail"

SCHEMA = """
CREATE TABLE retail_lines (
    invoice          TEXT NOT NULL,
    stock_code       TEXT NOT NULL,
    description      TEXT NOT NULL,
    quantity         INTEGER NOT NULL,
    invoice_date     TEXT NOT NULL,
    price_gbp        REAL NOT NULL,
    customer_id      INTEGER,
    country          TEXT NOT NULL,
    is_cancellation  INTEGER NOT NULL,
    is_merchandise   INTEGER NOT NULL,
    line_revenue_gbp REAL NOT NULL,
    line_type        TEXT NOT NULL
);
"""

INDEXES = """
CREATE INDEX idx_retail_invoice ON retail_lines(invoice);
CREATE INDEX idx_retail_customer ON retail_lines(customer_id);
CREATE INDEX idx_retail_date ON retail_lines(invoice_date);
CREATE INDEX idx_retail_type ON retail_lines(line_type);
CREATE INDEX idx_retail_stock ON retail_lines(stock_code);
"""


def build_retail_database(clean: pd.DataFrame,
                          db_path: str | Path) -> Path:
    """Create (or replace) the SQLite database from cleaned lines."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    frame = clean.copy()
    frame["invoice_date"] = frame["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    frame["is_cancellation"] = frame["is_cancellation"].astype(int)
    frame["is_merchandise"] = frame["is_merchandise"].astype(int)
    frame["customer_id"] = frame["customer_id"].astype("float")
    frame.loc[frame["customer_id"].isna(), "customer_id"] = None
    columns = ["invoice", "stock_code", "description", "quantity",
               "invoice_date", "price_gbp", "customer_id", "country",
               "is_cancellation", "is_merchandise", "line_revenue_gbp",
               "line_type"]
    records = [tuple(None if value != value else value for value in row)
               for row in frame[columns].itertuples(index=False, name=None)]
    placeholders = ", ".join("?" * len(columns))
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA journal_mode=MEMORY")
        conn.execute("PRAGMA synchronous=OFF")
        conn.executescript(SCHEMA)
        conn.executemany(
            f"INSERT INTO retail_lines ({', '.join(columns)}) "
            f"VALUES ({placeholders})", records)
        conn.executescript(INDEXES)
        conn.commit()
    return db_path


def list_queries(sql_dir: str | Path = SQL_DIR) -> list[Path]:
    return sorted(Path(sql_dir).glob("*.sql"))


def run_query(conn: sqlite3.Connection, sql_path: str | Path) -> pd.DataFrame:
    return pd.read_sql_query(Path(sql_path).read_text(encoding="utf-8"), conn)


def run_all_queries(conn: sqlite3.Connection,
                    sql_dir: str | Path = SQL_DIR) -> dict[str, pd.DataFrame]:
    return {path.stem: run_query(conn, path) for path in list_queries(sql_dir)}


def verify_against_pandas(clean: pd.DataFrame,
                          results: dict[str, pd.DataFrame]) -> dict:
    """Cross-check SQL headline numbers against pandas; returns checks."""
    sales = clean.loc[clean["line_type"] == "sale"]
    gross_pandas = float(sales["line_revenue_gbp"].sum())
    monthly = results["01_monthly_revenue"]
    gross_sql = float(monthly["gross_sales_gbp"].sum())
    country_sql = float(results["03_country_revenue"]["revenue_gbp"].sum())
    basket = results["04_basket_summary"].iloc[0]
    invoices_pandas = int(sales["invoice"].nunique())
    top_sql = results["02_top_products"].iloc[0]
    top_pandas_code = (sales.groupby("stock_code")["line_revenue_gbp"].sum()
                       .idxmax())
    checks = {
        "gross_sales_pandas_gbp": gross_pandas,
        "gross_sales_sql_monthly_gbp": gross_sql,
        "gross_sales_sql_country_gbp": country_sql,
        "gross_sales_abs_diff_gbp": abs(gross_pandas - gross_sql),
        "invoices_pandas": invoices_pandas,
        "invoices_sql": int(basket["invoices"]),
        "top_product_pandas": str(top_pandas_code),
        "top_product_sql": str(top_sql["stock_code"]),
    }
    checks["all_match"] = bool(
        checks["gross_sales_abs_diff_gbp"] < 1.0
        and abs(gross_pandas - country_sql) < 1.0
        and invoices_pandas == checks["invoices_sql"]
        and checks["top_product_pandas"] == checks["top_product_sql"])
    return checks
