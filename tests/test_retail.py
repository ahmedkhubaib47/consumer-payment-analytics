"""Tests for the UCI Online Retail II analytics track.

Uses a small hand-built fixture with the raw workbook schema (including
cancellations, missing customer IDs, zero prices and non-merchandise
codes) so the tests run offline in seconds.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import (  # noqa: E402
    customer_analytics, product_analytics, retail_data, retail_sql,
)


def make_raw(n_customers: int = 40, seed: int = 7) -> pd.DataFrame:
    """Synthetic fixture in the raw Online Retail II schema (tests only)."""
    rng = np.random.default_rng(seed)
    rows = []
    invoice = 500000
    for customer in range(1000, 1000 + n_customers):
        first_month = int(rng.integers(0, 6))
        for order in range(int(rng.integers(1, 9))):
            invoice += 1
            month = min(first_month + order * int(rng.integers(0, 3)), 11)
            date = pd.Timestamp("2010-01-15") + pd.offsets.MonthBegin(month)
            for _ in range(int(rng.integers(1, 6))):
                rows.append({
                    "Invoice": invoice,
                    "StockCode": str(rng.choice(["85123A", "22423", "71053"])),
                    "Description": "TEST PRODUCT",
                    "Quantity": int(rng.integers(1, 24)),
                    "InvoiceDate": date,
                    "Price": float(rng.uniform(1, 20)),
                    "Customer ID": float(customer),
                    "Country": str(rng.choice(
                        ["United Kingdom", "Germany", "France"],
                        p=[0.8, 0.1, 0.1])),
                })
    # Edge cases: cancellation, missing customer, zero price, postage,
    # negative-quantity stock adjustment, missing description.
    rows += [
        {"Invoice": "C500001", "StockCode": "85123A",
         "Description": "TEST PRODUCT", "Quantity": -6,
         "InvoiceDate": pd.Timestamp("2010-03-01"), "Price": 2.55,
         "Customer ID": 1000.0, "Country": "United Kingdom"},
        {"Invoice": 600001, "StockCode": "22423", "Description": None,
         "Quantity": 2, "InvoiceDate": pd.Timestamp("2010-04-01"),
         "Price": 10.0, "Customer ID": np.nan, "Country": "EIRE"},
        {"Invoice": 600002, "StockCode": "71053", "Description": "FREE",
         "Quantity": 5, "InvoiceDate": pd.Timestamp("2010-04-02"),
         "Price": 0.0, "Customer ID": 1001.0, "Country": "United Kingdom"},
        {"Invoice": 600003, "StockCode": "POST", "Description": "POSTAGE",
         "Quantity": 1, "InvoiceDate": pd.Timestamp("2010-04-02"),
         "Price": 18.0, "Customer ID": 1001.0, "Country": "United Kingdom"},
        {"Invoice": 600004, "StockCode": "71053", "Description": "ADJ",
         "Quantity": -3, "InvoiceDate": pd.Timestamp("2010-04-03"),
         "Price": 0.0, "Customer ID": np.nan, "Country": "United Kingdom"},
    ]
    return pd.DataFrame(rows)


class RetailFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = make_raw()
        cls.clean, cls.audit = retail_data.clean_transactions(cls.raw)
        cls.identified = retail_data.identified_sales(cls.clean)


class TestCleaning(RetailFixture):
    def test_audit_counts_every_row(self):
        self.assertEqual(self.audit["raw_rows"], len(self.raw))
        self.assertEqual(sum(self.audit["line_type_counts"].values()),
                         len(self.raw))

    def test_line_type_classification(self):
        types = self.clean.set_index("invoice")["line_type"]
        self.assertEqual(types.loc["C500001"], "cancellation")
        self.assertEqual(types.loc["600002"], "zero_price")
        self.assertEqual(types.loc["600003"], "non_merchandise")
        self.assertEqual(types.loc["600004"], "stock_adjustment")

    def test_missing_customer_retained_for_revenue_excluded_for_rfm(self):
        sales = retail_data.sales_lines(self.clean)
        self.assertTrue(sales["customer_id"].isna().any())
        self.assertTrue(self.identified["customer_id"].notna().all())

    def test_missing_description_filled(self):
        self.assertFalse(self.clean["description"].isna().any())
        self.assertIn("UNKNOWN", set(self.clean["description"]))

    def test_line_revenue_is_quantity_times_price(self):
        expected = (self.clean["quantity"] * self.clean["price_gbp"]).round(2)
        pd.testing.assert_series_equal(
            self.clean["line_revenue_gbp"], expected, check_names=False)

    def test_non_merchandise_codes(self):
        codes = pd.Series(["POST", "85123A", "gift_0001_30", "AMAZONFEE"])
        self.assertEqual(retail_data.is_merchandise(codes).tolist(),
                         [False, True, False, False])


class TestCustomerAnalytics(RetailFixture):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.rfm = customer_analytics.compute_rfm(cls.identified)
        cls.segmented = customer_analytics.segment_customers(cls.rfm)

    def test_rfm_frequency_counts_invoices_not_lines(self):
        customer = self.identified["customer_id"].iloc[0]
        expected = self.identified.loc[
            self.identified["customer_id"] == customer, "invoice"].nunique()
        actual = self.rfm.loc[self.rfm["customer_id"] == customer,
                              "frequency"].iloc[0]
        self.assertEqual(actual, expected)

    def test_rfm_recency_and_monetary(self):
        self.assertTrue((self.rfm["recency_days"] >= 1).all())
        self.assertAlmostEqual(
            self.rfm["monetary_gbp"].sum(),
            self.identified["line_revenue_gbp"].sum(), places=2)

    def test_segments_cover_all_customers(self):
        self.assertTrue(self.segmented["segment"].notna().all())
        self.assertTrue(set(self.segmented["segment"])
                        <= set(customer_analytics.SEGMENT_DEFINITIONS))
        summary = customer_analytics.segment_summary(self.segmented)
        self.assertEqual(summary["customers"].sum(), len(self.segmented))
        self.assertAlmostEqual(summary["revenue_share"].sum(), 1.0, places=9)

    def test_scores_in_range(self):
        for col in ("r_score", "f_score", "m_score"):
            self.assertTrue(self.segmented[col].between(1, 5).all())

    def test_concentration(self):
        conc = customer_analytics.concentration(self.rfm)
        self.assertGreaterEqual(conc["top_10pct_revenue_share"],
                                conc["top_1pct_revenue_share"])
        self.assertTrue(0 <= conc["monetary_gini"] <= 1)
        self.assertEqual(conc["identified_customers"], len(self.rfm))

    def test_cohort_retention_shape_and_bounds(self):
        counts, retention = customer_analytics.cohort_retention(
            self.identified, max_age_months=6)
        self.assertEqual(list(retention.columns), list(range(7)))
        self.assertTrue((retention[0] == 1.0).all())
        observed = retention.to_numpy()[~np.isnan(retention.to_numpy())]
        self.assertTrue(((observed >= 0) & (observed <= 1)).all())
        self.assertEqual(counts[0].sum(), self.rfm.shape[0])


class TestProductAnalytics(RetailFixture):
    def test_monthly_net_equals_gross_plus_cancellations(self):
        monthly = product_analytics.monthly_revenue(self.clean)
        pd.testing.assert_series_equal(
            monthly["net_revenue_gbp"],
            monthly["gross_sales_gbp"] + monthly["cancellation_gbp"],
            check_names=False)
        sales = retail_data.sales_lines(self.clean)
        self.assertAlmostEqual(monthly["gross_sales_gbp"].sum(),
                               sales["line_revenue_gbp"].sum(), places=2)

    def test_top_products_excludes_non_merchandise(self):
        products = product_analytics.top_products(self.clean, n=5)
        self.assertNotIn("POST", set(products["stock_code"]))
        self.assertTrue(products["revenue_gbp"].is_monotonic_decreasing)

    def test_country_shares_sum_to_one(self):
        countries = product_analytics.country_revenue(self.clean)
        self.assertAlmostEqual(countries["revenue_share"].sum(), 1.0, places=9)

    def test_basket_table_one_row_per_invoice(self):
        baskets = product_analytics.basket_table(self.clean)
        sales = retail_data.sales_lines(self.clean)
        self.assertEqual(len(baskets), sales["invoice"].nunique())
        self.assertAlmostEqual(baskets["basket_gbp"].sum(),
                               sales["line_revenue_gbp"].sum(), places=2)
        summary = product_analytics.basket_summary(baskets)
        self.assertEqual(summary["invoices"], len(baskets))
        self.assertLessEqual(summary["median_basket_gbp"],
                             summary["p99_basket_gbp"])

    def test_headline_net(self):
        headline = product_analytics.headline_summary(self.clean)
        self.assertAlmostEqual(
            headline["net_merchandise_revenue_gbp"],
            headline["gross_merchandise_sales_gbp"]
            + headline["cancellation_value_gbp"], places=2)
        self.assertLess(headline["cancellation_value_gbp"], 0)


class TestRetailSql(RetailFixture):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = retail_sql.build_retail_database(
            cls.clean, Path(cls.tmp.name) / "retail.db")
        with sqlite3.connect(cls.db_path) as conn:
            cls.results = retail_sql.run_all_queries(conn)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_queries_run_and_return_rows(self):
        self.assertEqual(len(self.results), 10)
        for name, frame in self.results.items():
            self.assertGreater(len(frame), 0, name)

    def test_sql_matches_pandas(self):
        checks = retail_sql.verify_against_pandas(self.clean, self.results)
        self.assertTrue(checks["all_match"], checks)

    def test_country_share_sums_to_one_in_sql(self):
        countries = self.results["03_country_revenue"]
        self.assertAlmostEqual(countries["revenue_share"].sum(), 1.0, places=6)

    def test_rfm_quintiles_in_sql(self):
        rfm_sql = self.results["09_rfm_quintiles"]
        self.assertEqual(len(rfm_sql), self.identified["customer_id"].nunique())
        for col in ("r_score", "f_score", "m_score"):
            self.assertTrue(rfm_sql[col].between(1, 5).all())

    def test_cohort_sql_sizes_match_pandas(self):
        cohort_sql = self.results["08_cohort_retention"]
        sizes_sql = (cohort_sql[cohort_sql["cohort_month"]
                                == cohort_sql["activity_month"]]
                     .set_index("cohort_month")["active_customers"])
        counts, _ = customer_analytics.cohort_retention(self.identified)
        pd.testing.assert_series_equal(
            sizes_sql.sort_index().astype(float),
            counts[0].sort_index().astype(float), check_names=False)


if __name__ == "__main__":
    unittest.main()
