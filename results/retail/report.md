# Retail Analytics Results (UCI Online Retail II, public data)

Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii  
Period: 2009-12-01 to 2011-12-09. All values in GBP. Merchandise sales exclude postage, fees, adjustments and gift vouchers; cancellations are C-prefixed invoices. December 2011 is a partial month (data ends 9 Dec).

## Headline

- Gross merchandise sales: GBP 20,110,181 from 39,516 invoices (1,037,004 sale lines).
- Cancellations: GBP -726,519 (3.6% of gross); net merchandise revenue GBP 19,383,662.
- Identified customers: 5,852 across 43 countries; 13.3% of gross revenue has no customer ID and is excluded from customer-level analysis.
- Basket: mean GBP 509, median GBP 303, 90th percentile GBP 925; median 16 lines / 152 units per invoice.
- Repeat customers: 72.4% of identified customers ordered at least twice; the top 10% of customers account for 63.9% of identified-customer revenue.
- Cohort retention (excluding the left-censored Dec 2009 cohort): mean 20.4% active one month after first purchase, 16.8% at month 6, 16.7% at month 12.

## RFM segments (identified customers)

| Segment | Customers | Revenue GBP | Revenue share | Mean orders |
|---|---:|---:|---:|---:|
| champions | 1,283 | 11,864,222 | 68.1% | 17.0 |
| loyal | 980 | 2,910,196 | 16.7% | 7.9 |
| regular | 1,132 | 1,028,995 | 5.9% | 2.6 |
| hibernating | 1,511 | 633,349 | 3.6% | 1.2 |
| at_risk | 498 | 579,345 | 3.3% | 3.1 |
| new_or_promising | 448 | 418,359 | 2.4% | 1.5 |

## Top products

| Stock code | Description | Revenue GBP | Share |
|---|---|---:|---:|
| 22423 | REGENCY CAKESTAND 3 TIER | 344,563 | 1.71% |
| 85123A | WHITE HANGING HEART T-LIGHT HOLDER | 262,931 | 1.31% |
| 23843 | PAPER CRAFT , LITTLE BIRDIE | 168,470 | 0.84% |
| 47566 | PARTY BUNTING | 149,187 | 0.74% |
| 85099B | JUMBO BAG RED RETROSPOT | 148,824 | 0.74% |
| 84879 | ASSORTED COLOUR BIRD ORNAMENT | 132,188 | 0.66% |
| 22086 | PAPER CHAIN KIT 50'S CHRISTMAS | 123,142 | 0.61% |
| 79321 | CHILLI LIGHTS | 85,490 | 0.43% |
| 23166 | MEDIUM CERAMIC TOP STORAGE JAR | 81,701 | 0.41% |
| 84347 | ROTATING SILVER ANGELS T-LIGHT HLDR | 74,449 | 0.37% |

## Top countries

| Country | Revenue GBP | Share | Avg basket GBP |
|---|---:|---:|---:|
| United Kingdom | 17,233,901 | 85.7% | 476 |
| EIRE | 628,929 | 3.1% | 1,082 |
| Netherlands | 549,953 | 2.7% | 2,546 |
| Germany | 388,830 | 1.9% | 516 |
| France | 316,949 | 1.6% | 530 |
| Australia | 168,485 | 0.8% | 1,893 |
| Spain | 98,613 | 0.5% | 685 |
| Switzerland | 94,270 | 0.5% | 1,109 |
| Sweden | 86,353 | 0.4% | 872 |
| Denmark | 68,560 | 0.3% | 1,632 |

## Monthly revenue

| Month | Gross GBP | Net GBP | Invoices | Cancellation rate |
|---|---:|---:|---:|---:|
| 2009-12 | 801,103 | 781,542 | 1,666 | 2.4% |
| 2010-01 | 613,851 | 606,385 | 1,049 | 1.2% |
| 2010-02 | 539,745 | 527,160 | 1,189 | 2.3% |
| 2010-03 | 764,334 | 754,677 | 1,647 | 1.3% |
| 2010-04 | 648,994 | 638,969 | 1,435 | 1.5% |
| 2010-05 | 645,645 | 608,351 | 1,484 | 5.8% |
| 2010-06 | 699,316 | 672,972 | 1,612 | 3.8% |
| 2010-07 | 634,897 | 617,764 | 1,507 | 2.7% |
| 2010-08 | 676,061 | 663,642 | 1,402 | 1.8% |
| 2010-09 | 871,878 | 844,100 | 1,789 | 3.2% |
| 2010-10 | 1,098,018 | 1,072,468 | 2,244 | 2.3% |
| 2010-11 | 1,435,680 | 1,400,559 | 2,719 | 2.4% |
| 2010-12 | 1,187,158 | 1,162,687 | 1,550 | 2.1% |
| 2011-01 | 671,933 | 580,407 | 1,081 | 13.6% |
| 2011-02 | 508,886 | 500,510 | 1,093 | 1.6% |
| 2011-03 | 691,258 | 680,582 | 1,440 | 1.5% |
| 2011-04 | 516,218 | 482,901 | 1,235 | 6.5% |
| 2011-05 | 741,192 | 732,244 | 1,668 | 1.2% |
| 2011-06 | 738,752 | 724,991 | 1,525 | 1.9% |
| 2011-07 | 689,364 | 677,955 | 1,452 | 1.7% |
| 2011-08 | 725,514 | 702,584 | 1,339 | 3.2% |
| 2011-09 | 1,030,475 | 1,013,431 | 1,818 | 1.7% |
| 2011-10 | 1,106,670 | 1,062,678 | 2,005 | 4.0% |
| 2011-11 | 1,457,746 | 1,432,735 | 2,751 | 1.7% |
| 2011-12 | 615,493 | 441,367 | 816 | 28.3% |

Figures are in `figures/`; tables as CSV alongside this report; SQL outputs in `sql/`. The dataset has no payment-method or settlement fields, so no payment-method results are reported for it.
