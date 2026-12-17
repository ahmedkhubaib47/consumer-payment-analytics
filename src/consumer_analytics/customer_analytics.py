"""Customer-level analytics on identified merchandise sales.

RFM segmentation and monthly cohort retention.  Frequency counts distinct
invoices (not lines); monetary is gross merchandise sales value (cancellations
are analyzed separately, so monetary is not net of returns).  The reference
date for recency is the day after the last sale in the data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEGMENT_DEFINITIONS = {
    "champions": "R>=4, F>=4, M>=4: recent, frequent, high spend",
    "loyal": "F>=4 and M>=3 (not champions): frequent buyers",
    "new_or_promising": "R>=4 and F<=2: recent but infrequent",
    "at_risk": "R<=2 and F>=3: formerly frequent, not seen recently",
    "hibernating": "R<=2 and F<=2: infrequent and not seen recently",
    "regular": "everyone else",
}


def compute_rfm(identified: pd.DataFrame,
                reference_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Per-customer recency (days), frequency (invoices), monetary (GBP)."""
    if identified.empty:
        raise ValueError("No identified sales lines supplied")
    reference = (reference_date if reference_date is not None
                 else identified["invoice_date"].max() + pd.Timedelta(days=1))
    rfm = identified.groupby("customer_id").agg(
        last_purchase=("invoice_date", "max"),
        first_purchase=("invoice_date", "min"),
        frequency=("invoice", "nunique"),
        monetary_gbp=("line_revenue_gbp", "sum"),
        units=("quantity", "sum"),
        country=("country", "first"),
    ).reset_index()
    rfm["recency_days"] = (reference - rfm["last_purchase"]).dt.days
    rfm["avg_basket_gbp"] = rfm["monetary_gbp"] / rfm["frequency"]
    rfm.attrs["reference_date"] = reference
    return rfm


def _quintile_score(series: pd.Series, higher_is_better: bool) -> pd.Series:
    """Score 1-5 by quintile of rank (ties broken by rank order)."""
    ranks = series.rank(method="first")
    if not higher_is_better:
        ranks = ranks.max() + 1 - ranks
    return pd.qcut(ranks, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segment_customers(rfm: pd.DataFrame) -> pd.DataFrame:
    """Add R/F/M quintile scores and an interpretable segment label."""
    out = rfm.copy()
    out["r_score"] = _quintile_score(out["recency_days"], higher_is_better=False)
    out["f_score"] = _quintile_score(out["frequency"], higher_is_better=True)
    out["m_score"] = _quintile_score(out["monetary_gbp"], higher_is_better=True)
    r, f, m = out["r_score"], out["f_score"], out["m_score"]
    out["segment"] = np.select(
        [(r >= 4) & (f >= 4) & (m >= 4),
         (f >= 4) & (m >= 3),
         (r >= 4) & (f <= 2),
         (r <= 2) & (f >= 3),
         (r <= 2) & (f <= 2)],
        ["champions", "loyal", "new_or_promising", "at_risk", "hibernating"],
        default="regular")
    return out.sort_values("monetary_gbp", ascending=False).reset_index(drop=True)


def segment_summary(segmented: pd.DataFrame) -> pd.DataFrame:
    """Customers, revenue and revenue share by RFM segment."""
    summary = segmented.groupby("segment").agg(
        customers=("customer_id", "count"),
        revenue_gbp=("monetary_gbp", "sum"),
        mean_frequency=("frequency", "mean"),
        mean_recency_days=("recency_days", "mean"),
        mean_monetary_gbp=("monetary_gbp", "mean"),
        median_monetary_gbp=("monetary_gbp", "median"),
    ).reset_index()
    summary["customer_share"] = summary["customers"] / summary["customers"].sum()
    summary["revenue_share"] = summary["revenue_gbp"] / summary["revenue_gbp"].sum()
    summary["definition"] = summary["segment"].map(SEGMENT_DEFINITIONS)
    return summary.sort_values("revenue_gbp", ascending=False).reset_index(drop=True)


def concentration(rfm: pd.DataFrame) -> dict:
    """Revenue concentration among identified customers."""
    monetary = rfm["monetary_gbp"].sort_values(ascending=False)
    total = monetary.sum()
    n = len(monetary)
    # Gini coefficient of customer monetary value.
    ascending = np.sort(rfm["monetary_gbp"].to_numpy(dtype=float))
    gini = float((2 * np.sum((np.arange(1, n + 1)) * ascending)
                  / (n * ascending.sum())) - (n + 1) / n)
    return {
        "identified_customers": int(n),
        "repeat_customer_share": float((rfm["frequency"] >= 2).mean()),
        "one_time_customers": int((rfm["frequency"] == 1).sum()),
        "top_1pct_revenue_share": float(monetary.head(max(1, n // 100)).sum() / total),
        "top_10pct_revenue_share": float(monetary.head(max(1, n // 10)).sum() / total),
        "top_20pct_revenue_share": float(monetary.head(max(1, n // 5)).sum() / total),
        "monetary_gini": gini,
        "median_frequency": float(rfm["frequency"].median()),
        "median_monetary_gbp": float(rfm["monetary_gbp"].median()),
        "median_recency_days": float(rfm["recency_days"].median()),
    }


def cohort_retention(identified: pd.DataFrame,
                     max_age_months: int = 12) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Monthly first-purchase cohorts and retention by months since cohort.

    Returns (active-customer counts, retention rates).  Rows are cohort
    months, columns are age in months (0 = cohort month, retention 1.0).
    Cells beyond the observation window are NaN, not zero.  Note the first
    cohort (2009-12) is left-censored: it contains every customer already
    active when recording started, so it is larger and more loyal than a
    true acquisition cohort.
    """
    df = identified[["customer_id", "invoice_date"]].copy()
    df["month"] = df["invoice_date"].dt.to_period("M")
    first = df.groupby("customer_id")["month"].min().rename("cohort")
    df = df.join(first, on="customer_id")
    df["age"] = (df["month"] - df["cohort"]).apply(lambda offset: offset.n)
    counts = (df.groupby(["cohort", "age"])["customer_id"].nunique()
              .unstack(fill_value=np.nan))
    counts = counts.reindex(columns=range(max_age_months + 1))
    # Mask ages that fall after the last observed month.
    last_month = df["month"].max()
    for cohort in counts.index:
        max_observable = (last_month - cohort).n
        if max_observable < max_age_months:
            counts.loc[cohort, counts.columns > max_observable] = np.nan
    counts = counts.fillna(0).where(counts.notna())
    retention = counts.div(counts[0], axis=0)
    counts.index = counts.index.astype(str)
    retention.index = retention.index.astype(str)
    return counts, retention


def retention_highlights(retention: pd.DataFrame) -> dict:
    """Mean retention at key ages, excluding the left-censored first cohort."""
    body = retention.iloc[1:]  # drop 2009-12 left-censored cohort
    highlights = {}
    for age in (1, 3, 6, 12):
        if age in body.columns:
            highlights[f"mean_retention_month_{age}"] = float(body[age].mean())
    highlights["cohorts"] = int(len(retention))
    highlights["first_cohort"] = str(retention.index[0])
    highlights["first_cohort_month_1_retention"] = float(retention.iloc[0][1])
    return highlights
