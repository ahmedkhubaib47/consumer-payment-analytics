# Methodology

## Two tracks, kept separate

| Track | Data | What it supports |
|---|---|---|
| Public-data retail analytics | UCI Online Retail II (real transactions) | Revenue, RFM segmentation, cohort retention, product/country/basket analysis, SQL library |
| Synthetic payment demonstration | Documented generator, seed 42 (labelled synthetic) | Payment-method mix, ledger-vs-settlement reconciliation |

The public dataset has **no payment-method, refund-channel, card, wallet or
settlement fields**. No payment-method results are reported for it, and none
are imputed. The closest payment-adjacent quantities it does support are
invoice (basket) values, cancellation values, and non-merchandise charges
(postage, channel fees, adjustments), reported under those names.

## Public dataset

- Source: UCI Machine Learning Repository, *Online Retail II* (dataset 502),
  <https://archive.ics.uci.edu/dataset/502/online+retail+ii>
- Download: <https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip>
  (fetched by `scripts/download_data.py` into gitignored `data/raw/`).
- Content: line-level transactions of a UK-based online retailer,
  2009-12-01 to 2011-12-09, in two workbook sheets
  (`Year 2009-2010`: 525,461 rows; `Year 2010-2011`: 541,910 rows).
- Fields: invoice, stock code, description, quantity, invoice date, unit
  price (GBP), customer ID, country.

## Cleaning (audited counts in `results/retail/summary.json`)

Raw rows: 1,067,371. Each line is classified into exactly one type:

| Line type | Rows | Rule |
|---|---:|---|
| `sale` | 1,037,004 | Merchandise, non-cancellation invoice, quantity > 0, price > 0 |
| `cancellation` | 18,285 | Merchandise on a `C`-prefixed invoice (negative quantity) |
| `stock_adjustment` | 3,457 | Merchandise, negative quantity, non-cancellation (all priced at zero) |
| `zero_price` | 2,695 | Merchandise, quantity >= 0, price <= 0 |
| `non_merchandise` | 5,930 | Postage/carriage (`POST`, `DOT`, `C2`), fees (`AMAZONFEE`, `BANK CHARGES`, `CRUK`), discount/samples (`D`, `S`, `PADS`), manual/bad-debt adjustments (`M`, `B`, `ADJUST*`), test products, gift vouchers |

Decisions:

- **Exact duplicate lines (34,335) are retained**: identical lines on one
  invoice can be genuine repeated entries, and dropping them would
  understate invoiced revenue. The count is reported for transparency.
- **Missing customer ID (243,007 rows)**: retained for revenue, product,
  country and basket analysis; excluded from RFM/cohort analysis. This is
  22.6% of sale lines but 13.3% of gross revenue, so customer-level results
  describe the identified subset only.
- **Missing descriptions (4,382)** are filled with `UNKNOWN`; products are
  keyed by stock code, with the highest-revenue description spelling shown.
- **December 2011 is partial** (data ends 9 Dec 2011); its monthly revenue
  and cancellation rate are not comparable with full months. January 2011
  also shows an unusually high cancellation rate (13.6%), driven by large
  cancellation invoices.
- A cleaned cache is written to gitignored `data/processed/` because parsing
  the 45 MB workbook is slow; `--rebuild-cache` regenerates it from the raw
  archive.

## Definitions

- **Gross merchandise sales**: sum of `quantity x price` over `sale` lines.
- **Net merchandise revenue**: gross plus cancellation value (negative).
  Monetary value in RFM is gross (cancellations analysed separately).
- **Basket**: one sales invoice; value, line count and unit count per invoice.
  This retailer is largely wholesale, hence median baskets of 16 lines /
  152 units.
- **RFM**: recency = days from last purchase to 2011-12-10 (day after the
  last sale); frequency = distinct invoices; monetary = gross spend.
  Scores are quintiles (1-5, ties broken by rank). Segment rules:
  champions R>=4,F>=4,M>=4; loyal F>=4,M>=3; new_or_promising R>=4,F<=2;
  at_risk R<=2,F>=3; hibernating R<=2,F<=2; otherwise regular.
- **Cohort retention**: cohort = month of first identified purchase;
  retention at age k = share of the cohort with a sale in month cohort+k.
  Cells beyond the observation window are missing, not zero. The Dec 2009
  cohort is **left-censored** (it contains every customer already active
  when recording began), so headline retention averages exclude it.

## SQL library and verification

Cleaned lines are loaded into SQLite (`retail_lines`, indexed) and the ten
queries in `sql/retail/` are executed against the full 1,067,371-line table:
monthly revenue, top products, country revenue, basket summary, top
customers, cancellations by month, repeat-customer bands, cohort activity,
RFM quintiles (`NTILE`), and non-merchandise charges. Outputs are saved in
`results/retail/sql/`. Headline SQL results are cross-checked against
independent pandas computations in the pipeline (gross sales by month and by
country, invoice count, top product); the run fails if they disagree.
Observed difference: GBP 0.00.

## Synthetic payment demonstration

A documented generator (800 customers, 60 products, seed 42) produces
transactions with payment methods, a ledger and a settlement file with
injected discrepancies (1.5% missing, 1.0% amount errors, 0.5% duplicates).
The reconciliation engine classifies ledger entries as matched, missing in
settlement, amount mismatch, duplicate settlement, or unmatched settlement.
These results describe the synthetic data only and demonstrate method; they
are not estimates for any real business, and no commercial or partner data
is included anywhere in this repository.

## Limitations

- One retailer, 2009-2011, mostly UK and largely wholesale: levels and
  segment shares should not be generalised to modern consumer retail.
- Customer-level analysis excludes the 13.3% of revenue without a customer
  ID; if unidentified buyers behave differently, RFM/cohort results are
  biased for the full customer base.
- Quintile RFM scores are relative to this customer base and period, not
  absolute thresholds; heavy ties in frequency make score boundaries
  somewhat arbitrary for low-frequency customers.
- Retention is "active in month k", not survival: customers can skip months
  and return, so retention need not decline monotonically.
- Cancellation invoices cannot be matched line-by-line to original sales
  with certainty from these fields alone; cancellation value is reported in
  aggregate, by the month of the cancellation.
- Prices are as invoiced (GBP); no inflation adjustment, tax treatment or
  cost/margin data is available, so nothing here is profit.
