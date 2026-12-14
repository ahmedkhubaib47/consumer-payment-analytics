"""RFM (recency, frequency, monetary) customer segmentation."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_rfm(
    transactions: pd.DataFrame, reference_date: str | pd.Timestamp | None = None
) -> pd.DataFrame:
    """Compute per-customer RFM metrics from sales (non-return) records."""
    sales = transactions.loc[transactions["is_return"] == 0].copy()
    sales["transaction_date"] = pd.to_datetime(sales["transaction_date"])
    reference = (
        pd.to_datetime(reference_date)
        if reference_date is not None
        else sales["transaction_date"].max() + pd.Timedelta(days=1)
    )
    rfm = sales.groupby("customer_id").agg(
        last_purchase=("transaction_date", "max"),
        frequency=("transaction_id", "count"),
        monetary=("amount_pkr", "sum"),
        avg_basket=("amount_pkr", "mean"),
    ).reset_index()
    rfm["recency_days"] = (reference - rfm["last_purchase"]).dt.days
    return rfm.drop(columns=["last_purchase"])


def _quintile_score(series: pd.Series, ascending_is_better: bool) -> pd.Series:
    """Score 1-5 by quintile; ties broken by rank to keep bins populated."""
    ranks = series.rank(method="first")
    if not ascending_is_better:
        ranks = ranks.max() + 1 - ranks
    return pd.qcut(ranks, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segment_customers(rfm: pd.DataFrame) -> pd.DataFrame:
    """Assign RFM scores and interpretable segment labels."""
    out = rfm.copy()
    out["r_score"] = _quintile_score(out["recency_days"], ascending_is_better=False)
    out["f_score"] = _quintile_score(out["frequency"], ascending_is_better=True)
    out["m_score"] = _quintile_score(out["monetary"], ascending_is_better=True)
    out["rfm_total"] = out[["r_score", "f_score", "m_score"]].sum(axis=1)

    def label(row: pd.Series) -> str:
        if row["r_score"] >= 4 and row["f_score"] >= 4 and row["m_score"] >= 4:
            return "champions"
        if row["f_score"] >= 4 and row["m_score"] >= 3:
            return "loyal"
        if row["r_score"] >= 4 and row["f_score"] <= 2:
            return "new_or_promising"
        if row["r_score"] <= 2 and row["f_score"] >= 3:
            return "at_risk"
        if row["r_score"] <= 2 and row["f_score"] <= 2:
            return "hibernating"
        return "regular"

    out["segment"] = out.apply(label, axis=1)
    return out.sort_values("rfm_total", ascending=False).reset_index(drop=True)


def segment_summary(segmented: pd.DataFrame) -> pd.DataFrame:
    """Aggregate customer counts and revenue share by segment."""
    summary = segmented.groupby("segment").agg(
        customers=("customer_id", "count"),
        revenue_pkr=("monetary", "sum"),
        mean_frequency=("frequency", "mean"),
        mean_recency_days=("recency_days", "mean"),
    ).reset_index()
    summary["revenue_share"] = summary["revenue_pkr"] / summary["revenue_pkr"].sum()
    return summary.sort_values("revenue_pkr", ascending=False).reset_index(drop=True)
