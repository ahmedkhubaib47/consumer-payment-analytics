-- Gross merchandise sales by country with revenue share and basket size.
SELECT
    country,
    SUM(line_revenue_gbp) AS revenue_gbp,
    COUNT(DISTINCT invoice) AS invoices,
    COUNT(DISTINCT customer_id) AS identified_customers,
    SUM(line_revenue_gbp) * 1.0
        / (SELECT SUM(line_revenue_gbp) FROM retail_lines
           WHERE line_type = 'sale') AS revenue_share,
    SUM(line_revenue_gbp) / COUNT(DISTINCT invoice) AS avg_basket_gbp
FROM retail_lines
WHERE line_type = 'sale'
GROUP BY country
ORDER BY revenue_gbp DESC;
