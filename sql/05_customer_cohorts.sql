-- Signup-year cohorts: size, activity and average net spend per customer.
SELECT
    strftime('%Y', c.signup_date)              AS signup_year,
    COUNT(DISTINCT c.customer_id)              AS customers,
    COUNT(t.transaction_id)                    AS transactions,
    ROUND(SUM(t.amount_pkr), 2)                AS net_spend_pkr,
    ROUND(SUM(t.amount_pkr) / COUNT(DISTINCT c.customer_id), 2)
                                               AS net_spend_per_customer_pkr
FROM customers c
LEFT JOIN transactions t ON t.customer_id = c.customer_id
GROUP BY signup_year
ORDER BY signup_year;
