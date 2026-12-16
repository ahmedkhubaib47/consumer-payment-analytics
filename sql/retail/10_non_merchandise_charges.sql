-- Non-merchandise lines (postage, fees, adjustments, gift vouchers):
-- the closest available view of charges around payment in this dataset.
SELECT
    stock_code,
    MAX(description) AS description,
    COUNT(*) AS lines,
    SUM(line_revenue_gbp) AS value_gbp
FROM retail_lines
WHERE line_type = 'non_merchandise'
GROUP BY stock_code
ORDER BY value_gbp DESC;
