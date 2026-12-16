-- Invoice (basket) value distribution summary.
WITH baskets AS (
    SELECT invoice,
           SUM(line_revenue_gbp) AS basket_gbp,
           COUNT(*) AS lines,
           SUM(quantity) AS units
    FROM retail_lines
    WHERE line_type = 'sale'
    GROUP BY invoice
)
SELECT
    COUNT(*) AS invoices,
    AVG(basket_gbp) AS mean_basket_gbp,
    MIN(basket_gbp) AS min_basket_gbp,
    MAX(basket_gbp) AS max_basket_gbp,
    AVG(lines) AS mean_lines,
    AVG(units) AS mean_units,
    AVG(CASE WHEN lines = 1 THEN 1.0 ELSE 0.0 END) AS single_line_share
FROM baskets;
