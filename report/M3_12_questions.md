# M3 — The 12 Business Questions (Answers + SQL Queries)

All queries execute directly against `outputs/zippto.db` (built by `src/03_answer_12_questions.py`) and were independently cross-checked in pandas (12/12 exact match). Full standalone SQL is in `sql/12_questions.sql`.

**Definitions applied consistently:**
- **Night** = `00:00` to `03:59:59 IST` · **Day** = all other hours IST.
- **Since launch** = `created_at_ist >= 2026-09-28 00:00:00` (Weeks 9–16, exactly 56 nights).
- **Cleaned delivered orders** = deduplicated (`3,702` removed), QA test rows removed (`900` unique), refunds split & linked via parent `order_id`, cancelled excluded (`8,661`).
- **Cost sheet** = Net revenue `0.22 × (GMV − discount) + delivery_fee` · Packaging `₹7/order` · Night store cost `₹2,300` × `16` night-enabled stores × `56` nights = **`₹2,060,800`** (896 store-nights).

## Quick Answer Table

| # | Question | Answer |
| :-: | :--- | :--- |
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| **Q2** | Net GMV by city since launch, ranked | **#1 Bengaluru: ₹32,123,771.74; #2 Mumbai: ₹29,164,027.49; #3 Gurugram: ₹17,017,372.66; #4 Hyderabad: ₹16,815,852.52** |
| **Q3** | Share of orders since launch that are night (%) | **16.89% (29,343 / 173,726)** |
| **Q4** | Average order value (GMV) since launch | **Night: ₹475.08 | Day: ₹575.30** |
| **Q5** | On-time % since launch (delivered ≤ promised) | **Night: 80.31% | Day: 66.58%** |
| **Q6** | Contribution margin / order since launch (incl. 0-order store-nights) | **Night: ₹-21.52 | Day: ₹97.17** |
| **Q7** | City with most negative CM per night order | **Hyderabad (₹-52.14 / night order)** |
| **Q8** | Night repeat rate since launch (2+ night orders) | **85.72% (7,687 / 8,968 customers)** |
| **Q9** | Refund rate since launch (refunded GMV / GMV) | **Night: 2.72% | Day: 1.81%** |
| **Q10** | Duplicate order rows removed | **3,702 (naive exact-row dedup finds only 1,133)** |
| **Q11** | Raw rows stamped in UTC | **102,224 (30.04% of raw rows)** |
| **Q12** | Night orders / assigned user (experiment) & % lift | **Free delivery: 0.7467 | Control: 0.6501 | Lift: +14.85%** |

## Detailed Breakdown & SQL Queries

### Q6/Q7 Note — Night Store Cost & Refund Sensitivity
- **Store-nights check:** 16 night-enabled stores × 56 post-launch nights = **896 store-nights** (`₹2,060,800` total fixed cost, `₹515,200` per city). Zero-order store-nights count: **0** (all 896 store-nights are explicitly modeled via the `store_nights` calendar table so zero-order nights are never dropped).
- **Refund sensitivity on Q6 (Night CM/order):**
  - Per `cost_sheet.json` verbatim (`0.22×(GMV−discount)+fee`): **₹-21.52** (Night) / **₹97.17** (Day)
  - If 22% margin is taken *after* subtracting refunds (`0.22×(GMV−discount−refund)+fee`): **₹-24.36** (Night) / **₹94.88** (Day)
  - If 100% of refunded GMV is deducted from CM (worst-case, zero vendor recovery): **₹-34.44** (Night) / **₹86.76** (Day)

### Q1

```sql
-- Q1: Total delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders_16w
FROM delivered_orders;
```

| delivered_orders_16w |
| --- |
| 316,981 |

### Q2

```sql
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
```

| city | delivered_orders | gross_gmv | total_refunds | net_gmv | city_rank |
| --- | --- | --- | --- | --- | --- |
| Bengaluru | 58,749 | 32,768,928.70 | 645,156.96 | 32,123,771.74 | 1 |
| Mumbai | 53,326 | 29,750,190.00 | 586,162.51 | 29,164,027.49 | 2 |
| Gurugram | 31,009 | 17,351,666.92 | 334,294.26 | 17,017,372.66 | 3 |
| Hyderabad | 30,642 | 17,133,019.82 | 317,167.30 | 16,815,852.52 | 4 |

### Q3

```sql
-- Q3: Share of orders since launch that are night orders (%)
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
FROM delivered_orders
WHERE since_launch = 1;
```

| night_orders | total_orders_since_launch | night_share_pct |
| --- | --- | --- |
| 29,343.00 | 173,726.00 | 16.89 |

### Q4

```sql
-- Q4: Average order value (GMV) of night and day orders since launch
SELECT
    day_or_night,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM delivered_orders
WHERE since_launch = 1
GROUP BY day_or_night
ORDER BY day_or_night DESC;
```

| day_or_night | orders | aov_gmv |
| --- | --- | --- |
| night | 29,343 | 475.08 |
| day | 144,383 | 575.30 |

### Q5

```sql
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
```

| day_or_night | orders | on_time_orders | on_time_pct |
| --- | --- | --- | --- |
| night | 29,343 | 23,566 | 80.31 |
| day | 144,383 | 96,136 | 66.58 |

### Q6

```sql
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
```

| day_or_night | orders | net_rev_per_order | rider_cost_per_order | packaging_per_order | night_store_cost_per_order | cm_per_order | total_cm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 113.71 | 58.00 | 7.00 | 70.23 | -21.52 | -631,513.43 |
| day | 144,383 | 138.99 | 34.81 | 7.00 | 0.00 | 97.17 | 14,030,313.76 |

### Q7

```sql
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
```

| city | night_orders | store_nights | net_rev_per_order | rider_cost_per_order | packaging_per_order | night_store_cost_per_order | cm_per_night_order | total_night_cm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hyderabad | 5,061 | 224 | 114.65 | 58.00 | 7.00 | 101.80 | -52.14 | -263,896.17 |
| Gurugram | 5,239 | 224 | 112.68 | 58.00 | 7.00 | 98.34 | -50.65 | -265,379.95 |
| Mumbai | 8,973 | 224 | 113.01 | 58.00 | 7.00 | 57.42 | -9.41 | -84,421.58 |
| Bengaluru | 10,070 | 224 | 114.39 | 58.00 | 7.00 | 51.16 | -1.77 | -17,815.72 |

### Q8

```sql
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
```

| night_customers | repeat_customers | repeat_rate_pct |
| --- | --- | --- |
| 8,968.00 | 7,687.00 | 85.72 |

### Q9

```sql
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
```

| day_or_night | gross_gmv | refunded_gmv | refund_rate_pct |
| --- | --- | --- | --- |
| night | 13,940,154.26 | 378,998.28 | 2.72 |
| day | 83,063,651.18 | 1,503,782.75 | 1.81 |

### Q10

```sql
-- Q10: Duplicate order_id rows removed during cleaning
-- Raw rows = 340,249; unique order_id = 336,547 -> 3,702 duplicate rows removed
-- (Naive exact-row dedup catches only 1,133; city + UTC->IST normalization reveals all 3,702)
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM raw_orders;
```

| raw_rows | unique_order_ids | duplicate_order_rows_removed |
| --- | --- | --- |
| 340,249 | 336,547 | 3,702 |

### Q11

```sql
-- Q11: Raw rows with timestamps stamped in UTC (source_system = 'legacy_pos')
SELECT
    COUNT(*) AS utc_raw_rows,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 2) AS pct_of_raw_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';
```

| utc_raw_rows | pct_of_raw_rows |
| --- | --- |
| 102,224.00 | 30.04 |

### Q12

```sql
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
```

| experiment_group | assigned_users | total_night_orders | night_orders_per_assigned_user | pct_lift_vs_control |
| --- | --- | --- | --- | --- |
| free_delivery | 21,098 | 15,754 | 0.7467 | 14.85 |
| control | 20,902 | 13,589 | 0.6501 | 0.00 |

