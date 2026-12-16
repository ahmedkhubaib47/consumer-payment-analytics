-- Monthly gross merchandise sales, cancellations and net revenue (GBP).
SELECT
    strftime('%Y-%m', invoice_date) AS month,
    SUM(CASE WHEN line_type = 'sale' THEN line_revenue_gbp ELSE 0 END)
        AS gross_sales_gbp,
    SUM(CASE WHEN line_type = 'cancellation' THEN line_revenue_gbp ELSE 0 END)
        AS cancellation_gbp,
    SUM(CASE WHEN line_type IN ('sale', 'cancellation')
             THEN line_revenue_gbp ELSE 0 END) AS net_revenue_gbp,
    COUNT(DISTINCT CASE WHEN line_type = 'sale' THEN invoice END) AS invoices
FROM retail_lines
WHERE is_merchandise = 1
GROUP BY month
ORDER BY month;
