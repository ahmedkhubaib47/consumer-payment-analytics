-- Top 20 products by net revenue, with category and return rate.
SELECT
    t.product_id,
    p.category,
    COUNT(*)                                       AS transactions,
    SUM(t.quantity)                                AS units,
    ROUND(SUM(t.amount_pkr), 2)                    AS net_revenue_pkr,
    ROUND(1.0 * SUM(t.is_return) / COUNT(*), 4)    AS return_rate
FROM transactions t
JOIN products p ON p.product_id = t.product_id
GROUP BY t.product_id, p.category
ORDER BY net_revenue_pkr DESC
LIMIT 20;
