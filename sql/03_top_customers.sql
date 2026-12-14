-- Top 20 customers by net spend, with type and region.
SELECT
    t.customer_id,
    c.customer_type,
    c.region,
    COUNT(*)                  AS transactions,
    ROUND(SUM(t.amount_pkr), 2) AS net_spend_pkr,
    ROUND(AVG(t.amount_pkr), 2) AS avg_basket_pkr,
    MAX(t.transaction_date)   AS last_purchase_date
FROM transactions t
JOIN customers c ON c.customer_id = t.customer_id
GROUP BY t.customer_id, c.customer_type, c.region
ORDER BY net_spend_pkr DESC
LIMIT 20;
