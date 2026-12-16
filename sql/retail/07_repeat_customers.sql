-- Repeat-purchase profile of identified customers.
WITH per_customer AS (
    SELECT customer_id,
           COUNT(DISTINCT invoice) AS frequency,
           SUM(line_revenue_gbp) AS monetary_gbp
    FROM retail_lines
    WHERE line_type = 'sale' AND customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    CASE WHEN frequency = 1 THEN 'one_time'
         WHEN frequency BETWEEN 2 AND 4 THEN '2_to_4_orders'
         WHEN frequency BETWEEN 5 AND 9 THEN '5_to_9_orders'
         ELSE '10_plus_orders' END AS frequency_band,
    COUNT(*) AS customers,
    SUM(monetary_gbp) AS revenue_gbp,
    SUM(monetary_gbp) * 1.0 / (SELECT SUM(monetary_gbp) FROM per_customer)
        AS revenue_share
FROM per_customer
GROUP BY frequency_band
ORDER BY MIN(frequency);
