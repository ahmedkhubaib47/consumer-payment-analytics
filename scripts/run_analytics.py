"""Run the full consumer/payment analytics pipeline on synthetic data.

Usage:
    python scripts/run_analytics.py

Generates the synthetic dataset (seed 42), builds the SQLite database under
data/, executes the SQL query library, computes RFM segments, reconciles
the ledger against the settlement file, and writes the summary report and
figures to results/.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import database, generator, queries  # noqa: E402
from consumer_analytics import reconciliation, reporting, segmentation  # noqa: E402


def main() -> None:
    tables = generator.generate_all()
    db_path = database.build_database(tables, REPO_ROOT / "data" / "analytics.db")
    print(f"Database built: {db_path}")
    for name, frame in tables.items():
        print(f"  {name}: {len(frame):,} rows")

    with database.connect(db_path) as conn:
        results = queries.run_all_queries(conn)
    for name, frame in results.items():
        print(f"Query {name}: {len(frame)} rows")

    rfm = segmentation.compute_rfm(tables["transactions"])
    segmented = segmentation.segment_customers(rfm)
    seg_summary = segmentation.segment_summary(segmented)
    print("\nRFM segment summary (synthetic):")
    print(seg_summary.to_string(index=False))

    rec = reconciliation.reconcile(tables["ledger"], tables["settlement"])
    rec_summary = rec.summary()
    print("\nReconciliation summary (synthetic):")
    for key, value in rec_summary.items():
        print(f"  {key}: {value}")

    figures = reporting.make_figures(
        results["01_monthly_sales_trend"], results["02_payment_method_mix"],
        seg_summary, REPO_ROOT / "results",
    )
    report = reporting.write_summary_report(
        tables=tables, query_results=results, segment_summary_df=seg_summary,
        reconciliation_summary=rec_summary, out_dir=REPO_ROOT / "results",
    )
    print(f"\nReport: {report}")
    for fig in figures:
        print(f"Figure: {fig}")


if __name__ == "__main__":
    main()
