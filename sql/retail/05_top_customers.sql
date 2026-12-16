-- Top 20 identified customers by gross merchandise spend.
SELECT
    customer_id,
    MAX(country) AS country,
    COUNT(DISTINCT invoice) AS frequency,
    SUM(line_revenue_gbp) AS monetary_gbp,
    MIN(invoice_date) AS first_purchase,
    MAX(invoice_date) AS last_purchase
FROM retail_lines
WHERE line_type = 'sale' AND customer_id IS NOT NULL
GROUP BY customer_id
ORDER BY monetary_gbp DESC
LIMIT 20;
