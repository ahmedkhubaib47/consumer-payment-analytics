"""Revenue, product, country and basket analytics on merchandise lines.

The public dataset has no payment-method, channel-fee-per-order, refund or
settlement fields, so no payment-method analysis is attempted on it; the
closest payment-adjacent quantities available are invoice (basket) values,
cancellation values and non-merchandise charges (postage, fees), which are
reported as such.  Payment-method mix and reconciliation are demonstrated
only on the clearly labelled synthetic ledger.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def monthly_revenue(clean: pd.DataFrame) -> pd.DataFrame:
    """Monthly gross sales, cancellations, net revenue and order counts.

    The first and last months are partial (data starts 2009-12-01 and ends
    2011-12-09); December 2011 in particular is not a full month.
    """
    merch = clean.loc[clean["is_merchandise"]].copy()
    merch["month"] = merch["invoice_date"].dt.to_period("M").astype(str)
    sales = merch.loc[merch["line_type"] == "sale"]
    cancellations = merch.loc[merch["line_type"] == "cancellation"]
    monthly = pd.DataFrame({
        "gross_sales_gbp": sales.groupby("month")["line_revenue_gbp"].sum(),
        "cancellation_gbp": cancellations.groupby("month")["line_revenue_gbp"].sum(),
        "invoices": sales.groupby("month")["invoice"].nunique(),
        "identified_customers": sales.groupby("month")["customer_id"].nunique(),
        "units": sales.groupby("month")["quantity"].sum(),
    }).fillna({"cancellation_gbp": 0.0})
    monthly["net_revenue_gbp"] = (monthly["gross_sales_gbp"]
                                  + monthly["cancellation_gbp"])
    monthly["cancellation_rate"] = (-monthly["cancellation_gbp"]
                                    / monthly["gross_sales_gbp"])
    monthly["avg_basket_gbp"] = monthly["gross_sales_gbp"] / monthly["invoices"]
    return monthly.reset_index()


def top_products(clean: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """Top merchandise products by gross sales revenue."""
    sales = clean.loc[clean["line_type"] == "sale"]
    products = sales.groupby(["stock_code", "description"], as_index=False).agg(
        revenue_gbp=("line_revenue_gbp", "sum"),
        units=("quantity", "sum"),
        invoices=("invoice", "nunique"),
        mean_price_gbp=("price_gbp", "mean"),
    )
    # One stock code can carry several description spellings; keep the
    # highest-revenue spelling per code.
    products = (products.sort_values("revenue_gbp", ascending=False)
                .drop_duplicates("stock_code").head(n).reset_index(drop=True))
    total = sales["line_revenue_gbp"].sum()
    products["revenue_share"] = products["revenue_gbp"] / total
    products["cumulative_share"] = products["revenue_share"].cumsum()
    return products


def product_concentration(clean: pd.DataFrame) -> dict:
    sales = clean.loc[clean["line_type"] == "sale"]
    by_code = sales.groupby("stock_code")["line_revenue_gbp"].sum().sort_values(
        ascending=False)
    total = by_code.sum()
    return {
        "distinct_products_sold": int(len(by_code)),
        "top_10_product_share": float(by_code.head(10).sum() / total),
        "top_100_product_share": float(by_code.head(100).sum() / total),
        "products_for_80pct_revenue": int(
            (by_code.cumsum() / total <= 0.80).sum() + 1),
    }


def country_revenue(clean: pd.DataFrame) -> pd.DataFrame:
    """Gross merchandise sales, invoices and customers by country."""
    sales = clean.loc[clean["line_type"] == "sale"]
    countries = sales.groupby("country", as_index=False).agg(
        revenue_gbp=("line_revenue_gbp", "sum"),
        invoices=("invoice", "nunique"),
        identified_customers=("customer_id", "nunique"),
        units=("quantity", "sum"),
    ).sort_values("revenue_gbp", ascending=False).reset_index(drop=True)
    countries["revenue_share"] = (countries["revenue_gbp"]
                                  / countries["revenue_gbp"].sum())
    countries["avg_basket_gbp"] = countries["revenue_gbp"] / countries["invoices"]
    return countries


def basket_table(clean: pd.DataFrame) -> pd.DataFrame:
    """One row per sales invoice: value, lines, units, customer, country."""
    sales = clean.loc[clean["line_type"] == "sale"]
    baskets = sales.groupby("invoice").agg(
        invoice_date=("invoice_date", "first"),
        customer_id=("customer_id", "first"),
        country=("country", "first"),
        basket_gbp=("line_revenue_gbp", "sum"),
        lines=("stock_code", "size"),
        distinct_products=("stock_code", "nunique"),
        units=("quantity", "sum"),
    ).reset_index()
    return baskets


def basket_summary(baskets: pd.DataFrame) -> dict:
    values = baskets["basket_gbp"]
    return {
        "invoices": int(len(baskets)),
        "mean_basket_gbp": float(values.mean()),
        "median_basket_gbp": float(values.median()),
        "p90_basket_gbp": float(values.quantile(0.90)),
        "p99_basket_gbp": float(values.quantile(0.99)),
        "max_basket_gbp": float(values.max()),
        "median_lines_per_basket": float(baskets["lines"].median()),
        "median_units_per_basket": float(baskets["units"].median()),
        "single_line_basket_share": float((baskets["lines"] == 1).mean()),
        "identified_invoice_share": float(baskets["customer_id"].notna().mean()),
    }


def cancellation_summary(clean: pd.DataFrame) -> dict:
    cancellations = clean.loc[clean["line_type"] == "cancellation"]
    sales = clean.loc[clean["line_type"] == "sale"]
    return {
        "cancellation_lines": int(len(cancellations)),
        "cancellation_invoices": int(cancellations["invoice"].nunique()),
        "cancellation_value_gbp": float(cancellations["line_revenue_gbp"].sum()),
        "cancellation_rate_of_gross": float(
            -cancellations["line_revenue_gbp"].sum()
            / sales["line_revenue_gbp"].sum()),
        "non_merchandise_lines": int((clean["line_type"] == "non_merchandise").sum()),
        "non_merchandise_value_gbp": float(
            clean.loc[clean["line_type"] == "non_merchandise",
                      "line_revenue_gbp"].sum()),
    }


def headline_summary(clean: pd.DataFrame) -> dict:
    sales = clean.loc[clean["line_type"] == "sale"]
    cancellations = clean.loc[clean["line_type"] == "cancellation"]
    identified = sales.loc[sales["customer_id"].notna()]
    gross = float(sales["line_revenue_gbp"].sum())
    return {
        "period_start": str(sales["invoice_date"].min()),
        "period_end": str(sales["invoice_date"].max()),
        "sale_lines": int(len(sales)),
        "gross_merchandise_sales_gbp": gross,
        "cancellation_value_gbp": float(cancellations["line_revenue_gbp"].sum()),
        "net_merchandise_revenue_gbp": gross + float(
            cancellations["line_revenue_gbp"].sum()),
        "invoices": int(sales["invoice"].nunique()),
        "identified_customers": int(sales["customer_id"].nunique()),
        "countries": int(sales["country"].nunique()),
        "unidentified_revenue_share": float(
            1 - identified["line_revenue_gbp"].sum() / gross),
        "unidentified_line_share": float(sales["customer_id"].isna().mean()),
    }
