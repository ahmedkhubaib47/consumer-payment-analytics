-- Monthly gross/net sales, transaction counts and average basket.
SELECT
    strftime('%Y-%m', transaction_date)            AS month,
    COUNT(*)                                       AS transactions,
    SUM(CASE WHEN is_return = 0 THEN 1 ELSE 0 END) AS sales_transactions,
    SUM(CASE WHEN is_return = 1 THEN 1 ELSE 0 END) AS return_transactions,
    ROUND(SUM(CASE WHEN is_return = 0 THEN amount_pkr ELSE 0 END), 2)
                                                   AS gross_sales_pkr,
    ROUND(SUM(amount_pkr), 2)                      AS net_sales_pkr,
    ROUND(AVG(CASE WHEN is_return = 0 THEN amount_pkr END), 2)
                                                   AS avg_basket_pkr
FROM transactions
GROUP BY month
ORDER BY month;
