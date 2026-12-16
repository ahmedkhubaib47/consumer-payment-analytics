"""Figures (SVG) and result tables for the retail analysis."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

plt.rcParams.update({
    "figure.dpi": 120, "font.size": 9, "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False,
})
COLOUR = "#1f5fa6"
ACCENT = "#c05621"


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, format="svg")
    plt.close(fig)
    return path


def monthly_revenue_figure(monthly: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 3.6))
    x = np.arange(len(monthly))
    ax.plot(x, monthly["gross_sales_gbp"] / 1e6, marker="o", ms=3,
            color=COLOUR, label="Gross merchandise sales")
    ax.plot(x, monthly["net_revenue_gbp"] / 1e6, marker="s", ms=3,
            color=ACCENT, label="Net of cancellations")
    ax.set_xticks(x[::2], monthly["month"].iloc[::2], rotation=45, ha="right")
    ax.set_ylabel("GBP millions")
    ax.set_title("Monthly merchandise revenue, Dec 2009 - Dec 2011 "
                 "(final month partial)")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_dir / "monthly_revenue.svg")


def cohort_heatmap_figure(retention: pd.DataFrame, out_dir: Path) -> Path:
    values = retention.to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(9, 6))
    image = ax.imshow(values, aspect="auto", cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(retention.shape[1]),
                  [str(c) for c in retention.columns])
    ax.set_yticks(range(retention.shape[0]), retention.index)
    ax.set_xlabel("Months since first purchase")
    ax.set_ylabel("Cohort (first-purchase month)")
    ax.set_title("Cohort retention: share of cohort active in month\n"
                 "(Dec 2009 cohort is left-censored)")
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            if not np.isnan(values[i, j]):
                ax.text(j, i, f"{values[i, j]:.0%}", ha="center",
                        va="center", fontsize=6,
                        color="white" if values[i, j] > 0.55 else "black")
    fig.colorbar(image, ax=ax, shrink=0.9, label="Retention")
    return _save(fig, out_dir / "cohort_retention_heatmap.svg")


def segment_figure(summary: pd.DataFrame, out_dir: Path) -> Path:
    ordered = summary.sort_values("revenue_share")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.barh(ordered["segment"], ordered["revenue_share"] * 100, color=COLOUR)
    for _, row in ordered.iterrows():
        ax.text(row["revenue_share"] * 100 + 0.4, row["segment"],
                f"{row['revenue_share']:.1%} of revenue, "
                f"{row['customers']:,} customers", va="center", fontsize=8)
    ax.set_xlim(0, ordered["revenue_share"].max() * 145)
    ax.set_xlabel("Share of identified-customer revenue (%)")
    ax.set_title("RFM segment revenue share (identified customers)")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out_dir / "rfm_segment_revenue_share.svg")


def basket_figure(baskets: pd.DataFrame, out_dir: Path) -> Path:
    values = baskets["basket_gbp"].clip(upper=baskets["basket_gbp"].quantile(0.995))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    axes[0].hist(values, bins=60, color=COLOUR)
    axes[0].axvline(baskets["basket_gbp"].median(), color=ACCENT,
                    label=f"Median GBP {baskets['basket_gbp'].median():,.0f}")
    axes[0].set_xlabel("Basket value (GBP, clipped at 99.5th percentile)")
    axes[0].set_ylabel("Invoices")
    axes[0].legend(frameon=False)
    axes[1].hist(baskets["lines"].clip(upper=100), bins=50, color=COLOUR)
    axes[1].set_xlabel("Lines per basket (clipped at 100)")
    axes[1].set_ylabel("Invoices")
    fig.suptitle("Basket size distribution (merchandise sales invoices)")
    return _save(fig, out_dir / "basket_distribution.svg")


def top_products_figure(products: pd.DataFrame, out_dir: Path,
                        n: int = 12) -> Path:
    top = products.head(n).iloc[::-1]
    labels = [f"{code} {desc[:38]}" for code, desc
              in zip(top["stock_code"], top["description"])]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(labels, top["revenue_gbp"] / 1e3, color=COLOUR)
    ax.set_xlabel("Gross revenue (GBP thousands)")
    ax.set_title("Top merchandise products by gross revenue")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out_dir / "top_products.svg")


def country_figure(countries: pd.DataFrame, out_dir: Path,
                   n: int = 10) -> Path:
    top = countries.head(n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(top["country"], top["revenue_share"] * 100, color=COLOUR)
    for _, row in top.iterrows():
        ax.text(row["revenue_share"] * 100 + 0.5, row["country"],
                f"{row['revenue_share']:.1%}", va="center", fontsize=8)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of gross merchandise sales (%)")
    ax.set_title("Revenue share by country (top 10)")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out_dir / "country_revenue_share.svg")


def make_all_figures(monthly, retention, segment_summary_df, baskets,
                     products, countries, out_dir: str | Path) -> list[Path]:
    out_dir = Path(out_dir)
    return [
        monthly_revenue_figure(monthly, out_dir),
        cohort_heatmap_figure(retention, out_dir),
        segment_figure(segment_summary_df, out_dir),
        basket_figure(baskets, out_dir),
        top_products_figure(products, out_dir),
        country_figure(countries, out_dir),
    ]
