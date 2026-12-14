"""Tests for the consumer/payment analytics package (synthetic data)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from consumer_analytics import database, generator, queries  # noqa: E402
from consumer_analytics import reconciliation, segmentation  # noqa: E402


class TestGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = generator.GeneratorConfig(
            n_customers=120, n_products=24, mean_transactions_per_customer=12.0
        )
        cls.tables = generator.generate_all(cls.config)

    def test_reproducible_with_seed(self):
        again = generator.generate_all(self.config)
        pd.testing.assert_frame_equal(
            self.tables["transactions"], again["transactions"]
        )

    def test_referential_integrity(self):
        txns = self.tables["transactions"]
        self.assertTrue(
            set(txns["customer_id"]) <= set(self.tables["customers"]["customer_id"])
        )
        self.assertTrue(
            set(txns["product_id"]) <= set(self.tables["products"]["product_id"])
        )
        self.assertTrue(txns["transaction_id"].is_unique)

    def test_returns_are_negative_sales_positive(self):
        txns = self.tables["transactions"]
        self.assertTrue((txns.loc[txns["is_return"] == 1, "amount_pkr"] < 0).all())
        self.assertTrue((txns.loc[txns["is_return"] == 0, "amount_pkr"] > 0).all())

    def test_payment_methods_valid(self):
        self.assertTrue(
            set(self.tables["transactions"]["payment_method"])
            <= set(generator.PAYMENT_METHODS)
        )


class TestDatabaseAndQueries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = generator.generate_all(
            generator.GeneratorConfig(n_customers=80, n_products=18,
                                      mean_transactions_per_customer=10.0)
        )
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = database.build_database(
            cls.tables, Path(cls.tmp.name) / "test.db"
        )

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_queries_run(self):
        with database.connect(self.db_path) as conn:
            results = queries.run_all_queries(conn)
        self.assertEqual(len(results), 6)
        for name, frame in results.items():
            self.assertGreater(len(frame), 0, name)

    def test_payment_mix_shares_sum_to_one(self):
        with database.connect(self.db_path) as conn:
            mix = queries.run_query(
                conn, REPO_ROOT / "sql" / "02_payment_method_mix.sql"
            )
        self.assertAlmostEqual(mix["value_share"].sum(), 1.0, places=3)
        self.assertAlmostEqual(mix["transaction_share"].sum(), 1.0, places=3)

    def test_monthly_net_matches_transactions(self):
        with database.connect(self.db_path) as conn:
            monthly = queries.run_query(
                conn, REPO_ROOT / "sql" / "01_monthly_sales_trend.sql"
            )
        self.assertAlmostEqual(
            monthly["net_sales_pkr"].sum(),
            self.tables["transactions"]["amount_pkr"].sum(), places=1,
        )


class TestSegmentation(unittest.TestCase):
    def test_rfm_and_segments(self):
        tables = generator.generate_all(
            generator.GeneratorConfig(n_customers=200, n_products=20,
                                      mean_transactions_per_customer=15.0)
        )
        rfm = segmentation.compute_rfm(tables["transactions"])
        self.assertTrue((rfm["frequency"] >= 1).all())
        self.assertTrue((rfm["recency_days"] >= 0).all())
        segmented = segmentation.segment_customers(rfm)
        self.assertTrue(segmented["segment"].notna().all())
        summary = segmentation.segment_summary(segmented)
        self.assertAlmostEqual(summary["revenue_share"].sum(), 1.0, places=6)
        self.assertEqual(summary["customers"].sum(), len(segmented))


class TestReconciliation(unittest.TestCase):
    def test_classification_accounts_for_every_ledger_entry(self):
        tables = generator.generate_all(
            generator.GeneratorConfig(n_customers=150, n_products=20,
                                      mean_transactions_per_customer=14.0)
        )
        result = reconciliation.reconcile(tables["ledger"], tables["settlement"])
        summary = result.summary()
        self.assertEqual(
            summary["matched"] + summary["missing_in_settlement"]
            + summary["amount_mismatch"],
            summary["ledger_entries"],
        )
        self.assertGreater(summary["match_rate"], 0.95)
        self.assertGreater(summary["missing_in_settlement"], 0)
        self.assertGreater(summary["amount_mismatch"], 0)
        self.assertGreater(summary["duplicate_settlement"], 0)
        self.assertEqual(summary["unmatched_settlement"], 0)

    def test_clean_settlement_reconciles_fully(self):
        ledger = pd.DataFrame({
            "ledger_id": ["L1", "L2"],
            "transaction_id": ["T1", "T2"],
            "booking_date": ["2025-01-01", "2025-01-02"],
            "payment_method": ["cash", "mobile_wallet"],
            "amount_pkr": [100.0, 250.5],
        })
        settlement = pd.DataFrame({
            "settlement_ref": ["S1", "S2"],
            "transaction_id": ["T1", "T2"],
            "payment_method": ["cash", "mobile_wallet"],
            "amount_pkr": [100.0, 250.5],
            "settlement_date": ["2025-01-02", "2025-01-03"],
        })
        summary = reconciliation.reconcile(ledger, settlement).summary()
        self.assertEqual(summary["match_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
