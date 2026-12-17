# Consumer and Payment Analytics

Ahmed Khubaib — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS

## Abstract

This repository analyzes 1,067,371 real transaction lines from the
public UCI Online Retail II dataset (a UK online retailer, December
2009–December 2011) and, separately, demonstrates payment-method mix
and ledger-to-settlement reconciliation on clearly labeled synthetic
data, because the public data contain no payment or settlement
fields. On the public data, net merchandise revenue was GBP
19,383,662 after GBP 726,519 of cancellations; 5,852 identified
customers were observed across 43 countries, the top 10% of
identified customers accounted for 63.9% of identified-customer
revenue, and mean cohort retention was 20.4% one month after first
purchase. Ten SQL queries are executed on the full cleaned data and
cross-checked against independent pandas computations (gross-sales
difference GBP 0.00).

## Research question and contribution

**Question.** How concentrated are revenue, repeat purchasing, and
retention in a real line-level retail transaction record, and which
payment-analytics questions can that record not answer?

**Contribution.** An audited cleaning and classification of every
line (sale, cancellation, adjustment, zero-price, non-merchandise),
RFM segmentation and cohort-retention analysis with explicit
treatment of missing customer IDs and left-censoring, a versioned SQL
library verified against pandas, and a separate synthetic
reconciliation demonstration that is never mixed with the public-data
results.

## Data

- **Public track (real):** UCI Machine Learning Repository, *Online
  Retail II* (dataset 502), 1,067,371 transaction lines,
  2009-12-01 to 2011-12-09. Source:
  https://archive.ics.uci.edu/dataset/502/online+retail+ii ;
  download:
  https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip
  (fetched by `scripts/download_data.py` into git-ignored
  `data/raw/`; the raw archive is not redistributed here).
- **License and access:** Creative Commons Attribution 4.0
  International (CC BY 4.0), freely downloadable with attribution.
  Citation: Chen, D. (2012). *Online Retail II* [Dataset]. UCI
  Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- **Synthetic track (labeled synthetic):** a documented in-repository
  generator (800 customers, 60 products, seed 42) producing payment
  methods, a ledger, and a settlement file with injected
  discrepancies. It demonstrates method only and is not calibrated
  to any real business.
- Cleaning rules, line-type counts, and definitions are in
  [`docs/methodology.md`](docs/methodology.md).

## Methods

Merchandise revenue excludes postage, fees, adjustments, and gift
vouchers; cancellations are reported in aggregate by cancellation
month. RFM scores are within-base quintiles at reference date
2011-12-10 with stated segment rules; cohort retention is the share
of a first-purchase cohort active in a later month, with the
left-censored December 2009 cohort excluded from headline averages.
Customer-level analysis covers identified customers only (13.3% of
gross revenue has no customer ID). The SQL library runs on the full
cleaned table in SQLite and must agree with pandas headline totals
or the pipeline fails. Full definitions are in
[`docs/methodology.md`](docs/methodology.md).

Consumer transaction analytics on a real public retail dataset (UCI Online
Retail II: 1.07M transaction lines, Dec 2009 - Dec 2011), plus a clearly
labeled synthetic demonstration of payment-method mix and payment
reconciliation, which the public data cannot support because it contains no
payment or settlement fields.

> **Disclosure:** This is an independent demonstration. The retail results
> come from the public UCI dataset cited below. The payment/reconciliation
> results come from a documented synthetic generator. No private financial
> information and no proprietary information related to any business or
> partner is included.

## Results: public retail data (UCI Online Retail II)

Source: <https://archive.ics.uci.edu/dataset/502/online+retail+ii>
(download: <https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip>).
All values GBP; merchandise sales exclude postage, fees, adjustments and
gift vouchers. Full tables in [`results/retail/`](results/retail/),
methodology in [`docs/methodology.md`](docs/methodology.md).

- **Revenue:** gross merchandise sales **GBP 20,110,181** from 39,516
  invoices (1,037,004 sale lines); cancellations GBP -726,519 (3.6% of
  gross); **net merchandise revenue GBP 19,383,662**. Revenue is strongly
  seasonal, peaking each November (GBP 1.44M in Nov 2010, GBP 1.46M in
  Nov 2011). December 2011 is a partial month (data ends 9 Dec).
- **Customers:** 5,852 identified customers across 43 countries; 13.3% of
  gross revenue has no customer ID and is excluded from customer-level
  analysis. 72.4% of identified customers ordered at least twice
  (median 3 orders, median spend GBP 880); the top 10% of customers account
  for 63.9% of identified-customer revenue (monetary Gini 0.74).
- **Basket:** mean GBP 509, median GBP 303, 90th percentile GBP 925;
  median 16 lines and 152 units per invoice (largely wholesale orders);
  only 7.9% of baskets are single-line.
- **Products:** 4,894 distinct products sold; top 10 products are 8.0% of
  gross revenue and 1,036 products are needed for 80% of revenue. Top
  product: 22423 REGENCY CAKESTAND 3 TIER (GBP 344,563, 1.71%), then
  85123A WHITE HANGING HEART T-LIGHT HOLDER (GBP 262,931, 1.31%).
- **Countries:** United Kingdom 85.7% of gross revenue (GBP 17,233,901,
  average basket GBP 476); then EIRE 3.1%, Netherlands 2.7% (average basket
  GBP 2,546), Germany 1.9%, France 1.6%.

### RFM segmentation (identified customers, reference date 2011-12-10)

| Segment | Customers | Revenue GBP | Revenue share | Mean orders |
|---|---:|---:|---:|---:|
| champions | 1,283 | 11,864,222 | 68.1% | 17.0 |
| loyal | 980 | 2,910,196 | 16.7% | 7.9 |
| regular | 1,132 | 1,028,995 | 5.9% | 2.6 |
| hibernating | 1,511 | 633,349 | 3.6% | 1.2 |
| at_risk | 498 | 579,345 | 3.3% | 3.1 |
| new_or_promising | 448 | 418,359 | 2.4% | 1.5 |

Segment rules (quintile scores): champions R>=4,F>=4,M>=4; loyal F>=4,M>=3;
new_or_promising R>=4,F<=2; at_risk R<=2,F>=3; hibernating R<=2,F<=2;
otherwise regular.

### Cohort retention

Monthly first-purchase cohorts (25 cohorts). Excluding the left-censored
Dec 2009 cohort (951 customers already active when recording began; 35.0%
active the next month), mean retention is **20.4%** one month after first
purchase, 20.7% at month 3, **16.8%** at month 6 and **16.7%** at month 12 -
a long-lived wholesale tail rather than steady decay. Full matrix in
`results/retail/cohort_retention.csv` and the heatmap figure.

![Monthly revenue](results/retail/figures/monthly_revenue.svg)
![Cohort retention heatmap](results/retail/figures/cohort_retention_heatmap.svg)
![RFM segment revenue share](results/retail/figures/rfm_segment_revenue_share.svg)
![Basket distribution](results/retail/figures/basket_distribution.svg)

### SQL library (executed on the full data, cross-checked vs pandas)

Ten versioned queries in [`sql/retail/`](sql/retail/) run against a SQLite
database loaded with all 1,067,371 cleaned lines: monthly revenue, top
products, country revenue, basket summary, top customers, cancellations by
month, repeat-customer bands, cohort activity, RFM quintiles (`NTILE`),
non-merchandise charges. Outputs are saved in `results/retail/sql/`, and
headline SQL totals are verified against independent pandas computations in
the pipeline (gross sales difference GBP 0.00; invoice count and top product
identical).

### What the public data cannot show

There are no payment-method, card/wallet, refund-channel or settlement
fields in Online Retail II, so no payment-method mix is reported for it and
none is imputed. Payment-adjacent quantities that are reported: basket
(invoice) values, cancellation values/rates, and non-merchandise charges
(postage, Amazon/bank fees, adjustments; net GBP -96,411 over 5,930 lines).

## Results: synthetic payment demonstration (labeled synthetic)

From an actual run on the synthetic dataset (800 customers, 60 products,
25,172 transactions, 2024-2025, seed 42). These figures describe the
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

## Repository layout

```
src/consumer_analytics/
  retail_data.py         download, load, clean + audit (UCI Online Retail II)
  customer_analytics.py  RFM segmentation, concentration, cohort retention
  product_analytics.py   monthly/product/country/basket/cancellation analysis
  retail_sql.py          SQLite build, SQL library runner, pandas cross-check
  retail_reporting.py    SVG figures
  generator.py, database.py, queries.py, segmentation.py,
  reconciliation.py, reporting.py   synthetic payment demonstration
sql/retail/              10 SQL queries on the public data
sql/                     6 SQL queries on the synthetic data
scripts/
  download_data.py         fetch the UCI archive into data/raw/ (gitignored)
  run_retail_analytics.py  public-data pipeline -> results/retail/
  run_sql_library.py       execute sql/retail/ -> results/retail/sql/
  run_analytics.py         synthetic pipeline -> results/
tests/                     32 unit tests (offline fixtures)
results/retail/            public-data tables, figures, summary.json, report.md
docs/methodology.md        cleaning rules, definitions, limitations
```

## Reproducibility

Environment: Python with [`requirements.txt`](requirements.txt)
(NumPy, pandas, Matplotlib, openpyxl, python-calamine). The public
track is deterministic given the UCI archive; the synthetic track
uses seed 42. The first public run caches cleaned lines in
git-ignored `data/processed/` (`--rebuild-cache` regenerates the
cache from the raw archive).


```bash
pip install -r requirements.txt
python scripts/download_data.py            # ~44 MB archive into data/raw/
python scripts/run_retail_analytics.py     # first run parses the workbook
                                           # and caches cleaned lines in
                                           # data/processed/ (gitignored)
python scripts/run_analytics.py            # synthetic demonstration
python -m unittest discover -s tests       # 32 tests
```

## Limitations

- One UK retailer, 2009-2011, largely wholesale: do not generalize levels
  or segment shares to modern consumer retail.
- Customer-level results exclude 13.3% of revenue with no customer ID.
- RFM quintiles are relative to this customer base; frequency ties make
  low-frequency score boundaries somewhat arbitrary.
- Retention means "active in month k", not survival; the Dec 2009 cohort is
  left-censored and excluded from headline averages.
- December 2011 is partial; January 2011 has an unusually high cancellation
  rate (13.6%) from large cancellation invoices.
- No cost/margin, tax or payment fields: revenue here is not profit, and
  payment behavior cannot be studied in the public data.
- Synthetic results demonstrate method only; generator parameters are
  illustrative, not calibrated to any real operation.

## References

- Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine
  Learning Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0).
- UCI Machine Learning Repository. *Online Retail II* (dataset 502).
  https://archive.ics.uci.edu/dataset/502/online+retail+ii

## Citation

If you use this work, please cite it using the metadata in
[`CITATION.cff`](CITATION.cff):

> Khubaib, A. (2026). *Consumer and Payment Analytics* (Version 0.1.0) [Software].
> https://github.com/ahmedkhubaib47/consumer-payment-analytics

```bibtex
@software{khubaib_2026_consumer_payment_analytics,
  author  = {Khubaib, Ahmed},
  title   = {Consumer and Payment Analytics},
  version = {0.1.0},
  year    = {2026},
  url     = {https://github.com/ahmedkhubaib47/consumer-payment-analytics}
}
```

## Author

**Ahmed Khubaib** — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS. LinkedIn: [linkedin.com/in/ahmed-khubaib47](https://www.linkedin.com/in/ahmed-khubaib47)
