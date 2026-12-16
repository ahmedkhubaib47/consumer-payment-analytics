"""Consumer transaction and payment analytics.

Two clearly separated tracks:
- Real public data: UCI Online Retail II (retail_data, customer_analytics,
  product_analytics, retail_sql, retail_reporting).
- Labelled synthetic demonstration: generator, database, queries,
  segmentation, reconciliation, reporting (payment-method mix and ledger
  reconciliation, which the public dataset cannot support).
"""

__all__ = [
    "generator", "database", "queries", "segmentation", "reconciliation",
    "reporting", "retail_data", "customer_analytics", "product_analytics",
    "retail_sql", "retail_reporting",
]
__version__ = "2.0.0"
