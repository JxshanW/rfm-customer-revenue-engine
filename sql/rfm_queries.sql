-- 1. RFM Customer Segmentation (CTEs + NTILE Window Function)
WITH customer_rfm AS (
    SELECT 
        c.customer_id,
        c.city,
        c.acquisition_channel,
        CAST(julianday('2026-11-01') - julianday(MAX(o.order_date)) AS INTEGER) AS recency_days,
        COUNT(o.order_id) AS frequency,
        ROUND(SUM(o.net_revenue_inr), 2) AS monetary_inr
    FROM customers c
    INNER JOIN orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'Completed'
    GROUP BY c.customer_id, c.city, c.acquisition_channel
),
rfm_scores AS (
    SELECT 
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_inr ASC) AS m_score
    FROM customer_rfm
)
SELECT 
    customer_id,
    city,
    acquisition_channel,
    recency_days,
    frequency,
    monetary_inr,
    (r_score + f_score + m_score) AS total_rfm_score,
    CASE 
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions (VIP)'
        WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
        WHEN r_score <= 2 AND m_score >= 3 THEN 'At-Risk High Spenders'
        ELSE 'Regular / Hibernating'
    END AS customer_segment
FROM rfm_scores;

-- 2. Discount Impact on Order Volume & Net Revenue
SELECT 
    discount_pct || '%' AS discount_tier,
    COUNT(order_id) AS completed_orders,
    ROUND(AVG(net_revenue_inr), 0) AS avg_order_value_inr,
    ROUND(SUM(net_revenue_inr), 0) AS total_net_revenue_inr
FROM orders
WHERE order_status = 'Completed'
GROUP BY discount_pct
ORDER BY discount_pct;

-- 3. Support Friction vs. Customer Value (Multi-Table LEFT JOIN)
SELECT 
    c.city,
    COUNT(DISTINCT c.customer_id) AS total_customers,
    COUNT(DISTINCT t.ticket_id) AS support_tickets,
    ROUND(AVG(t.resolution_hours), 1) AS avg_resolution_hrs,
    ROUND(SUM(CASE WHEN o.order_status = 'Completed' THEN o.net_revenue_inr ELSE 0 END), 0) AS net_revenue_inr
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
LEFT JOIN support_logs t ON c.customer_id = t.customer_id
GROUP BY c.city
ORDER BY net_revenue_inr DESC;