# Consumer and Payment Analytics — Summary Report

> All figures are computed on **synthetic data** from the documented
> generator in `src/consumer_analytics/generator.py` (seed 42). They
> demonstrate method only and describe no real business.

## Headline figures (synthetic)

- Customers: 800; products: 60
- Transactions: 25,172 (returns: 758)
- Gross sales: PKR 11,653,686; net of returns: PKR 11,395,864
- Average basket: PKR 477

## Payment-method mix by value (synthetic)

| Method | Transactions | Value share |
|---|---:|---:|
| cash | 11,141 | 45.8% |
| bank_transfer | 5,306 | 21.5% |
| mobile_wallet | 5,057 | 20.5% |
| credit | 2,910 | 12.2% |

## RFM segments (synthetic)

| Segment | Customers | Revenue share | Mean frequency |
|---|---:|---:|---:|
| champions | 194 | 52.6% | 65.5 |
| loyal | 123 | 20.1% | 40.7 |
| regular | 147 | 11.4% | 19.1 |
| hibernating | 214 | 7.8% | 9.1 |
| at_risk | 57 | 5.4% | 22.3 |
| new_or_promising | 57 | 2.8% | 12.1 |

## Payment reconciliation (synthetic, injected discrepancies)

- Ledger entries: 24,414; matched: 23,808 (97.52%)
- Missing in settlement: 367
- Amount mismatches: 239 (total absolute difference PKR 6,689)
- Duplicate settlement rows: 122
- Unmatched settlement rows: 0

Figures: `monthly_net_sales.png`, `payment_method_mix.png`,
`segment_revenue_share.png` in this directory.
