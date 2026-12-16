-- Monthly first-purchase cohort sizes and customers active at each age.
WITH first_purchase AS (
    SELECT customer_id,
           strftime('%Y-%m', MIN(invoice_date)) AS cohort_month
    FROM retail_lines
    WHERE line_type = 'sale' AND customer_id IS NOT NULL
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT
        r.customer_id,
        f.cohort_month,
        strftime('%Y-%m', r.invoice_date) AS activity_month
    FROM retail_lines r
    JOIN first_purchase f ON f.customer_id = r.customer_id
    WHERE r.line_type = 'sale'
)
SELECT cohort_month,
       activity_month,
       COUNT(DISTINCT customer_id) AS active_customers
FROM activity
GROUP BY cohort_month, activity_month
ORDER BY cohort_month, activity_month;
