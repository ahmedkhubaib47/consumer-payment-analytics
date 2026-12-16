-- RFM inputs with quintile scores (NTILE) for identified customers.
-- Recency is measured against the day after the last sale in the data.
WITH rfm AS (
    SELECT
        customer_id,
        CAST(julianday((SELECT date(MAX(invoice_date), '+1 day')
                        FROM retail_lines WHERE line_type = 'sale'))
             - julianday(MAX(invoice_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT invoice) AS frequency,
        SUM(line_revenue_gbp) AS monetary_gbp
    FROM retail_lines
    WHERE line_type = 'sale' AND customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary_gbp,
    6 - NTILE(5) OVER (ORDER BY recency_days) AS r_score,
    NTILE(5) OVER (ORDER BY frequency) AS f_score,
    NTILE(5) OVER (ORDER BY monetary_gbp) AS m_score
FROM rfm
ORDER BY monetary_gbp DESC;
