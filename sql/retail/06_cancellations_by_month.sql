-- Cancellation value and rate relative to gross sales, by month.
SELECT
    strftime('%Y-%m', invoice_date) AS month,
    SUM(CASE WHEN line_type = 'cancellation' THEN 1 ELSE 0 END)
        AS cancellation_lines,
    COUNT(DISTINCT CASE WHEN line_type = 'cancellation' THEN invoice END)
        AS cancellation_invoices,
    SUM(CASE WHEN line_type = 'cancellation' THEN line_revenue_gbp ELSE 0 END)
        AS cancellation_gbp,
    -SUM(CASE WHEN line_type = 'cancellation' THEN line_revenue_gbp ELSE 0 END)
        / SUM(CASE WHEN line_type = 'sale' THEN line_revenue_gbp ELSE 0 END)
        AS cancellation_rate
FROM retail_lines
WHERE is_merchandise = 1
GROUP BY month
ORDER BY month;
