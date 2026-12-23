-- Zippto Night Owl: 12 Business Questions (M3)
-- Engine: SQLite (outputs/zippto.db) — standard ANSI/DuckDB-compatible SQL
-- All answers computed on cleaned, delivered orders with IST timestamps.
-- Q1: Total delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders_16w
FROM delivered_orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS total_refunds,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS city_rank
FROM delivered_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night orders (%)
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
FROM delivered_orders
WHERE since_launch = 1;

-- Q4: Average order value (GMV) of night and day orders since launch
SELECT
    day_or_night,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM delivered_orders
WHERE since_launch = 1
GROUP BY day_or_night
ORDER BY day_or_night DESC;

-- Q5: On-time % (delivered_minutes <= promised_minutes) for night and day since launch
SELECT
    day_or_night,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct
FROM delivered_orders
WHERE since_launch = 1
GROUP BY day_or_night
ORDER BY day_or_night DESC;

-- Q6: Contribution margin per order for night and day since launch
-- Per cost_sheet.json: Net revenue = 22% * (GMV - discount) + delivery_fee
-- Packaging = Rs 7/order; Night store cost = Rs 2,300 per night-enabled store-night (incl. 0-order nights)
WITH order_economics AS (
    SELECT
        day_or_night,
        COUNT(*) AS orders,
        SUM(0.22 * (gmv - discount) + delivery_fee) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(7.0) AS packaging_cost
    FROM delivered_orders
    WHERE since_launch = 1
    GROUP BY day_or_night
),
store_night_cost AS (
    SELECT
        'night' AS day_or_night,
        COUNT(*) AS total_store_nights,
        SUM(night_store_cost) AS fixed_store_cost
    FROM store_nights
)
SELECT
    o.day_or_night,
    o.orders,
    ROUND(o.net_revenue / o.orders, 2) AS net_rev_per_order,
    ROUND(o.rider_cost / o.orders, 2) AS rider_cost_per_order,
    ROUND(o.packaging_cost / o.orders, 2) AS packaging_per_order,
    ROUND(COALESCE(s.fixed_store_cost, 0.0) / o.orders, 2) AS night_store_cost_per_order,
    ROUND((o.net_revenue - o.rider_cost - o.packaging_cost - COALESCE(s.fixed_store_cost, 0.0)) / o.orders, 2) AS cm_per_order,
    ROUND(o.net_revenue - o.rider_cost - o.packaging_cost - COALESCE(s.fixed_store_cost, 0.0), 2) AS total_cm
FROM order_economics o
LEFT JOIN store_night_cost s ON o.day_or_night = s.day_or_night
ORDER BY o.day_or_night DESC;

-- Q7: Contribution margin per night order by city since launch (most negative first)
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(0.22 * (gmv - discount) + delivery_fee) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(7.0) AS packaging_cost
    FROM delivered_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city
),
city_store_cost AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(night_store_cost) AS fixed_store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    o.city,
    o.night_orders,
    s.store_nights,
    ROUND(o.net_revenue / o.night_orders, 2) AS net_rev_per_order,
    ROUND(o.rider_cost / o.night_orders, 2) AS rider_cost_per_order,
    ROUND(o.packaging_cost / o.night_orders, 2) AS packaging_per_order,
    ROUND(s.fixed_store_cost / o.night_orders, 2) AS night_store_cost_per_order,
    ROUND((o.net_revenue - o.rider_cost - o.packaging_cost - s.fixed_store_cost) / o.night_orders, 2) AS cm_per_night_order,
    ROUND(o.net_revenue - o.rider_cost - o.packaging_cost - s.fixed_store_cost, 2) AS total_night_cm
FROM city_orders o
JOIN city_store_cost s ON o.city = s.city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate (% of night customers since launch placing 2+ night orders)
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch
-- Refunds are linked to parent order's IST timestamp window (not +6h refund timestamp)
SELECT
    day_or_night,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM delivered_orders
WHERE since_launch = 1
GROUP BY day_or_night
ORDER BY day_or_night DESC;

-- Q10: Duplicate order_id rows removed during cleaning
-- Raw rows = 340,249; unique order_id = 336,547 -> 3,702 duplicate rows removed
-- (Naive exact-row dedup catches only 1,133; city + UTC->IST normalization reveals all 3,702)
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM raw_orders;

-- Q11: Raw rows with timestamps stamped in UTC (source_system = 'legacy_pos')
SELECT
    COUNT(*) AS utc_raw_rows,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 2) AS pct_of_raw_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';

-- Q12: Experiment readout - night orders per assigned user since launch & % lift
WITH user_night AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(d.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN delivered_orders d
        ON e.customer_id = d.customer_id
        AND d.since_launch = 1
        AND d.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        1.0 * SUM(night_orders) / COUNT(*) AS orders_per_user
    FROM user_night
    GROUP BY experiment_group
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    ROUND(g.orders_per_user, 4) AS night_orders_per_assigned_user,
    ROUND(
        100.0 * (g.orders_per_user - c.orders_per_user) / c.orders_per_user,
        2
    ) AS pct_lift_vs_control
FROM group_stats g
CROSS JOIN (SELECT orders_per_user FROM group_stats WHERE experiment_group = 'control') c
ORDER BY g.experiment_group DESC;
