-- Top 20 merchandise products by gross sales revenue.
SELECT
    stock_code,
    MAX(description) AS description,
    SUM(line_revenue_gbp) AS revenue_gbp,
    SUM(quantity) AS units,
    COUNT(DISTINCT invoice) AS invoices,
    SUM(line_revenue_gbp) * 1.0
        / (SELECT SUM(line_revenue_gbp) FROM retail_lines
           WHERE line_type = 'sale') AS revenue_share
FROM retail_lines
WHERE line_type = 'sale'
GROUP BY stock_code
ORDER BY revenue_gbp DESC
LIMIT 20;
