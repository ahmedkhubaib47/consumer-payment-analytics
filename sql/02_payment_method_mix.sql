-- Payment-method mix by transaction count and settled value (sales only).
SELECT
    payment_method,
    COUNT(*)                                   AS transactions,
    ROUND(SUM(amount_pkr), 2)                  AS value_pkr,
    ROUND(1.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 4) AS transaction_share,
    ROUND(SUM(amount_pkr) / SUM(SUM(amount_pkr)) OVER (), 4) AS value_share,
    ROUND(AVG(amount_pkr), 2)                  AS avg_amount_pkr
FROM transactions
WHERE is_return = 0
GROUP BY payment_method
ORDER BY value_pkr DESC;
