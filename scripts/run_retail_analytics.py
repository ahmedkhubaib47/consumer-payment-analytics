"""End-to-end retail analytics on the UCI Online Retail II public dataset.

Usage:
    python scripts/download_data.py          # once, fetches data/raw/
    python scripts/run_retail_analytics.py   # writes results/retail/
    python scripts/run_retail_analytics.py --rebuild-cache

The first run parses the 45 MB workbook and caches cleaned lines under
data/processed/ (gitignored); later runs reuse the cache.  Outputs:
result tables (CSV), figures (SVG), summary.json and report.md under
results/retail/, plus a SQLite database under data/processed/ on which
the sql/retail/ query library is executed and cross-checked vs pandas.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import (  # noqa: E402
    customer_analytics, product_analytics, retail_data, retail_reporting,
    retail_sql,
)


def _round_floats(obj):
    if isinstance(obj, float):
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: _round_floats(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round_floats(v) for v in obj]
    return obj


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild-cache", action="store_true",
                        help="re-parse the workbook instead of using the cache")
    args = parser.parse_args()

    clean, audit = retail_data.load_or_build(
        REPO_ROOT / "data" / "raw", REPO_ROOT / "data" / "processed",
        rebuild=args.rebuild_cache)
    print(f"Cleaned lines: {len(clean):,} "
          f"({clean['line_type'].value_counts().to_dict()})")

    identified = retail_data.identified_sales(clean)
    headline = product_analytics.headline_summary(clean)
    monthly = product_analytics.monthly_revenue(clean)
    products = product_analytics.top_products(clean, n=20)
    prod_conc = product_analytics.product_concentration(clean)
    countries = product_analytics.country_revenue(clean)
    baskets = product_analytics.basket_table(clean)
    basket = product_analytics.basket_summary(baskets)
    cancellations = product_analytics.cancellation_summary(clean)

    rfm = customer_analytics.compute_rfm(identified)
    segmented = customer_analytics.segment_customers(rfm)
    segments = customer_analytics.segment_summary(segmented)
    concentration = customer_analytics.concentration(rfm)
    cohort_counts, retention = customer_analytics.cohort_retention(identified)
    retention_notes = customer_analytics.retention_highlights(retention)

    db_path = retail_sql.build_retail_database(
        clean, REPO_ROOT / "data" / "processed" / "retail.db")
    import sqlite3
    with sqlite3.connect(db_path) as conn:
        sql_results = retail_sql.run_all_queries(conn)
    checks = retail_sql.verify_against_pandas(clean, sql_results)
    print(f"SQL queries executed: {len(sql_results)}; "
          f"pandas cross-check all_match={checks['all_match']}")
    if not checks["all_match"]:
        raise SystemExit(f"SQL/pandas verification failed: {checks}")

    out = REPO_ROOT / "results" / "retail"
    (out / "sql").mkdir(parents=True, exist_ok=True)
    monthly.to_csv(out / "monthly_revenue.csv", index=False)
    products.to_csv(out / "top_products.csv", index=False)
    countries.to_csv(out / "country_revenue.csv", index=False)
    segments.to_csv(out / "rfm_segments.csv", index=False)
    cohort_counts.to_csv(out / "cohort_counts.csv")
    retention.round(4).to_csv(out / "cohort_retention.csv")
    for name, frame in sql_results.items():
        frame.to_csv(out / "sql" / f"{name}.csv", index=False)

    figures = retail_reporting.make_all_figures(
        monthly, retention, segments, baskets, products, countries,
        out / "figures")

    summary = _round_floats({
        "dataset": "UCI Online Retail II (dataset 502)",
        "dataset_url": retail_data.DATASET_URL,
        "download_url": retail_data.DOWNLOAD_URL,
        "cleaning_audit": audit,
        "headline": headline,
        "basket": basket,
        "cancellations": cancellations,
        "product_concentration": prod_conc,
        "customer_concentration": concentration,
        "retention": retention_notes,
        "rfm_reference_date": str(rfm.attrs["reference_date"].date()),
        "sql_verification": checks,
        "payment_fields_note": (
            "The public dataset contains no payment-method, refund-channel "
            "or settlement fields; payment-method mix and reconciliation "
            "are demonstrated only on the labelled synthetic ledger."),
    })
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                      encoding="utf-8")
    report = _write_report(out, summary, monthly, products, countries,
                           segments, retention)
    print(f"Report: {report}")
    for figure in figures:
        print(f"Figure: {figure} ({figure.stat().st_size:,} bytes)")
    print(json.dumps(summary["headline"], indent=2))


def _write_report(out, summary, monthly, products, countries, segments,
                  retention) -> Path:
    h, b, c = summary["headline"], summary["basket"], summary["cancellations"]
    conc, ret = summary["customer_concentration"], summary["retention"]
    lines = [
        "# Retail Analytics Results (UCI Online Retail II, public data)",
        "",
        f"Source: {summary['dataset_url']}  ",
        f"Period: {h['period_start'][:10]} to {h['period_end'][:10]}. "
        "All values in GBP. Merchandise sales exclude postage, fees, "
        "adjustments and gift vouchers; cancellations are C-prefixed "
        "invoices. December 2011 is a partial month (data ends 9 Dec).",
        "",
        "## Headline",
        "",
        f"- Gross merchandise sales: GBP {h['gross_merchandise_sales_gbp']:,.0f} "
        f"from {h['invoices']:,} invoices ({h['sale_lines']:,} sale lines).",
        f"- Cancellations: GBP {h['cancellation_value_gbp']:,.0f} "
        f"({c['cancellation_rate_of_gross']:.1%} of gross); net merchandise "
        f"revenue GBP {h['net_merchandise_revenue_gbp']:,.0f}.",
        f"- Identified customers: {h['identified_customers']:,} across "
        f"{h['countries']} countries; {h['unidentified_revenue_share']:.1%} of "
        "gross revenue has no customer ID and is excluded from "
        "customer-level analysis.",
        f"- Basket: mean GBP {b['mean_basket_gbp']:,.0f}, median "
        f"GBP {b['median_basket_gbp']:,.0f}, 90th percentile "
        f"GBP {b['p90_basket_gbp']:,.0f}; median "
        f"{b['median_lines_per_basket']:.0f} lines / "
        f"{b['median_units_per_basket']:.0f} units per invoice.",
        f"- Repeat customers: {conc['repeat_customer_share']:.1%} of "
        f"identified customers ordered at least twice; the top 10% of "
        f"customers account for {conc['top_10pct_revenue_share']:.1%} of "
        "identified-customer revenue.",
        f"- Cohort retention (excluding the left-censored Dec 2009 cohort): "
        f"mean {ret['mean_retention_month_1']:.1%} active one month after "
        f"first purchase, {ret['mean_retention_month_6']:.1%} at month 6, "
        f"{ret['mean_retention_month_12']:.1%} at month 12.",
        "",
        "## RFM segments (identified customers)",
        "",
        "| Segment | Customers | Revenue GBP | Revenue share | Mean orders |",
        "|---|---:|---:|---:|---:|",
    ]
    for _, row in segments.iterrows():
        lines.append(
            f"| {row['segment']} | {row['customers']:,} | "
            f"{row['revenue_gbp']:,.0f} | {row['revenue_share']:.1%} | "
            f"{row['mean_frequency']:.1f} |")
    lines += ["", "## Top products", "",
              "| Stock code | Description | Revenue GBP | Share |",
              "|---|---|---:|---:|"]
    for _, row in products.head(10).iterrows():
        lines.append(f"| {row['stock_code']} | {row['description']} | "
                     f"{row['revenue_gbp']:,.0f} | {row['revenue_share']:.2%} |")
    lines += ["", "## Top countries", "",
              "| Country | Revenue GBP | Share | Avg basket GBP |",
              "|---|---:|---:|---:|"]
    for _, row in countries.head(10).iterrows():
        lines.append(f"| {row['country']} | {row['revenue_gbp']:,.0f} | "
                     f"{row['revenue_share']:.1%} | {row['avg_basket_gbp']:,.0f} |")
    lines += ["", "## Monthly revenue", "",
              "| Month | Gross GBP | Net GBP | Invoices | Cancellation rate |",
              "|---|---:|---:|---:|---:|"]
    for _, row in monthly.iterrows():
        lines.append(f"| {row['month']} | {row['gross_sales_gbp']:,.0f} | "
                     f"{row['net_revenue_gbp']:,.0f} | {row['invoices']:,} | "
                     f"{row['cancellation_rate']:.1%} |")
    lines += ["",
              "Figures are in `figures/`; tables as CSV alongside this "
              "report; SQL outputs in `sql/`. The dataset has no "
              "payment-method or settlement fields, so no payment-method "
              "results are reported for it.", ""]
    path = out / "report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    main()
