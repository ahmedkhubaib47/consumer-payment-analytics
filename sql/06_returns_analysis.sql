-- Return rate and returned value by product category and payment method.
SELECT
    p.category,
    t.payment_method,
    COUNT(*)                                    AS transactions,
    SUM(t.is_return)                            AS returns,
    ROUND(1.0 * SUM(t.is_return) / COUNT(*), 4) AS return_rate,
    ROUND(-SUM(CASE WHEN t.is_return = 1 THEN t.amount_pkr ELSE 0 END), 2)
                                                AS returned_value_pkr
FROM transactions t
JOIN products p ON p.product_id = t.product_id
GROUP BY p.category, t.payment_method
ORDER BY return_rate DESC;
