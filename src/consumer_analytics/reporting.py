"""Dashboard-style summary report (Markdown) and figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def _fmt_pkr(value: float) -> str:
    return f"PKR {value:,.0f}"


def make_figures(
    monthly: pd.DataFrame, payment_mix: pd.DataFrame, segments: pd.DataFrame,
    out_dir: Path,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(monthly["month"], monthly["net_sales_pkr"] / 1e6, marker="o", ms=3)
    ax.set_ylabel("Net sales (PKR millions)")
    ax.set_title("Monthly net sales (synthetic data)")
    ax.tick_params(axis="x", rotation=60, labelsize=7)
    fig.tight_layout()
    p = out_dir / "monthly_net_sales.png"
    fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)

    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.bar(payment_mix["payment_method"], payment_mix["value_share"] * 100)
    ax.set_ylabel("Share of settled value (%)")
    ax.set_title("Payment-method mix by value (synthetic data)")
    fig.tight_layout()
    p = out_dir / "payment_method_mix.png"
    fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)

    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.barh(segments["segment"], segments["revenue_share"] * 100)
    ax.set_xlabel("Revenue share (%)")
    ax.set_title("RFM segment revenue share (synthetic data)")
    fig.tight_layout()
    p = out_dir / "segment_revenue_share.png"
    fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)
    return paths


def write_summary_report(
    *,
    tables: dict[str, pd.DataFrame],
    query_results: dict[str, pd.DataFrame],
    segment_summary_df: pd.DataFrame,
    reconciliation_summary: dict,
    out_dir: str | Path,
) -> Path:
    """Write results/summary_report.md and results/summary.json."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    txns = tables["transactions"]
    sales = txns.loc[txns["is_return"] == 0]
    monthly = query_results["01_monthly_sales_trend"]
    mix = query_results["02_payment_method_mix"]

    headline = {
        "data_provenance": "synthetic (documented generator, seed 42)",
        "customers": int(len(tables["customers"])),
        "products": int(len(tables["products"])),
        "transactions": int(len(txns)),
        "returns": int(txns["is_return"].sum()),
        "gross_sales_pkr": float(sales["amount_pkr"].sum()),
        "net_sales_pkr": float(txns["amount_pkr"].sum()),
        "average_basket_pkr": float(sales["amount_pkr"].mean()),
        "reconciliation": reconciliation_summary,
    }
    (out_dir / "summary.json").write_text(json.dumps(headline, indent=2))

    lines = [
        "# Consumer and Payment Analytics — Summary Report",
        "",
        "> All figures are computed on **synthetic data** from the documented",
        "> generator in `src/consumer_analytics/generator.py` (seed 42). They",
        "> demonstrate method only and describe no real business.",
        "",
        "## Headline figures (synthetic)",
        "",
        f"- Customers: {headline['customers']:,}; products: {headline['products']}",
        f"- Transactions: {headline['transactions']:,} "
        f"(returns: {headline['returns']:,})",
        f"- Gross sales: {_fmt_pkr(headline['gross_sales_pkr'])}; "
        f"net of returns: {_fmt_pkr(headline['net_sales_pkr'])}",
        f"- Average basket: {_fmt_pkr(headline['average_basket_pkr'])}",
        "",
        "## Payment-method mix by value (synthetic)",
        "",
        "| Method | Transactions | Value share |",
        "|---|---:|---:|",
    ]
    for _, row in mix.iterrows():
        lines.append(
            f"| {row['payment_method']} | {int(row['transactions']):,} "
            f"| {row['value_share']:.1%} |"
        )
    lines += [
        "",
        "## RFM segments (synthetic)",
        "",
        "| Segment | Customers | Revenue share | Mean frequency |",
        "|---|---:|---:|---:|",
    ]
    for _, row in segment_summary_df.iterrows():
        lines.append(
            f"| {row['segment']} | {int(row['customers']):,} "
            f"| {row['revenue_share']:.1%} | {row['mean_frequency']:.1f} |"
        )
    rec = reconciliation_summary
    lines += [
        "",
        "## Payment reconciliation (synthetic, injected discrepancies)",
        "",
        f"- Ledger entries: {rec['ledger_entries']:,}; "
        f"matched: {rec['matched']:,} ({rec['match_rate']:.2%})",
        f"- Missing in settlement: {rec['missing_in_settlement']:,}",
        f"- Amount mismatches: {rec['amount_mismatch']:,} "
        f"(total absolute difference {_fmt_pkr(rec['mismatch_abs_difference_pkr'])})",
        f"- Duplicate settlement rows: {rec['duplicate_settlement']:,}",
        f"- Unmatched settlement rows: {rec['unmatched_settlement']:,}",
        "",
        "Figures: `monthly_net_sales.png`, `payment_method_mix.png`,",
        "`segment_revenue_share.png` in this directory.",
        "",
    ]
    report_path = out_dir / "summary_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
