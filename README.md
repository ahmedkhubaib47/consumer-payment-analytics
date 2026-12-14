# Consumer and Payment Analytics

Consumer transaction and payment analytics reflecting business operations experience at Shakir Traders, implemented with synthetic transaction records.

> **Disclosure:** Original commercial data is not published. This repository uses synthetic records with a realistic structure. No private financial information and no proprietary information related to business partners is included.

## Scope

- Consumer transaction analytics
- Sales trend analysis
- Payment-method analysis
- Customer segmentation
- Business dashboards
- Data aggregation
- Payment reconciliation
- SQL query library

## Implementation

A documented synthetic-data generator (customers, products, transactions,
ledger and settlement records; seed 42) feeds a SQLite database. Analysis
is done through a versioned SQL query library (`sql/01`–`06`: monthly
sales trend, payment-method mix, top customers, top products, signup
cohorts, returns analysis), RFM customer segmentation, and a payment
reconciliation engine that classifies ledger entries as matched, missing
in settlement, amount mismatch, duplicate settlement, or unmatched
settlement. A dashboard-style summary report and figures are generated in
`results/`.

```
src/consumer_analytics/   generator, database, queries, segmentation,
                          reconciliation, reporting
sql/                      versioned SQL query library
scripts/run_analytics.py  end-to-end pipeline
tests/                    unit tests (10 tests)
results/                  summary report, summary.json, figures
```

## How to Run

```bash
pip install -r requirements.txt
python scripts/run_analytics.py
python -m unittest discover -s tests
```

## Results (Synthetic Data)

From an actual run of the pipeline on the synthetic dataset (800 customers,
60 products, 25,172 transactions, 2024–2025). These figures describe the
synthetic data only.

- Gross sales PKR 11,653,686; net of 758 returns PKR 11,395,864;
  average basket PKR 477.
- Payment mix by value: cash 45.8%, bank transfer 21.5%, mobile wallet
  20.5%, credit 12.2%.
- RFM segmentation: "champions" are 194 of 800 customers but 52.6% of
  revenue; "hibernating" customers are 214 with 7.8% of revenue.
- Reconciliation against the settlement file with injected discrepancies
  (1.5% missing, 1.0% amount errors, 0.5% duplicates): 23,808 of 24,414
  ledger entries matched (97.52%); 367 missing in settlement, 239 amount
  mismatches (PKR 6,689 total absolute difference), 122 duplicate
  settlement rows, 0 unmatched settlement rows.

Full output: `results/summary_report.md` and `results/summary.json`.
All 10 unit tests pass.

## Status

Implemented and tested on labeled synthetic data. Authorized analytics work
will be recovered where permitted and can replace the synthetic generator
without changing the SQL, segmentation, or reconciliation layers.

## Limitations

- Synthetic data demonstrates method, not the actual business; no commercial conclusions should be drawn from it.
- Generator parameters (payment mix, seasonality, return rate) are
  illustrative, not calibrated to any real operation.
- Reconciliation matching is by transaction reference and amount tolerance;
  real channel files may require fuzzy matching on date/amount where
  references are absent.
