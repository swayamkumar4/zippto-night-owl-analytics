# Zippto: 12 Business Questions

## Q1: Total cleaned delivered orders

### Answer

```text
 delivered_orders
           316981
```

### SQL Query

```sql
-- Q1: Total cleaned delivered orders

SELECT COUNT(*) AS delivered_orders
FROM orders;
```

## Q2: Net GMV by city since launch, ranked

### Answer

```text
 city_rank      city     net_gmv
         1 Bengaluru 32123771.74
         2    Mumbai 29164027.49
         3  Gurugram 17017372.66
         4 Hyderabad 16815852.52
```

### SQL Query

```sql
-- Q2: Net GMV by city since launch, ranked

SELECT
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM orders
WHERE since_launch = TRUE
GROUP BY city
ORDER BY city_rank;
```

## Q3: Night order share since launch

### Answer

```text
 night_order_share_pct
                 16.89
```

### SQL Query

```sql
-- Q3: Percentage of night orders since launch

SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE hour_band = 'Night')
        / COUNT(*),
        2
    ) AS night_order_share_pct
FROM orders
WHERE since_launch = TRUE;
```

## Q4: Average order value by hour band

### Answer

```text
hour_band    aov
      Day 575.30
    Night 475.08
```

### SQL Query

```sql
-- Q4: Average order value for night and day

SELECT
    hour_band,
    ROUND(AVG(gmv), 2) AS aov
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band;
```

## Q5: On-time delivery percentage

### Answer

```text
hour_band  on_time_pct
      Day        66.58
    Night        80.31
```

### SQL Query

```sql
-- Q5: On-time delivery percentage

SELECT
    hour_band,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE on_time = TRUE)
        / COUNT(*),
        2
    ) AS on_time_pct
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band;
```

## Q6: Contribution margin per order

### Answer

```text
hour_band  margin_per_order
      Day             97.17
    Night            -21.52
```

### SQL Query

```sql
-- Q6: Contribution margin per order

WITH order_margin AS (
    SELECT
        hour_band,
        COUNT(*) AS order_count,
        SUM(margin_before_store_cost) AS margin
    FROM orders
    WHERE since_launch = TRUE
    GROUP BY hour_band
),
fixed_cost AS (
    SELECT SUM(night_store_cost) AS total_cost
    FROM store_nights
)
SELECT
    hour_band,
    ROUND(
        (
            margin -
            CASE
                WHEN hour_band = 'Night'
                THEN total_cost
                ELSE 0
            END
        ) / order_count,
        2
    ) AS margin_per_order
FROM order_margin
CROSS JOIN fixed_cost
ORDER BY hour_band;
```

## Q7: City with worst night margin per order

### Answer

```text
     city  margin_per_night_order
Hyderabad                  -52.14
```

### SQL Query

```sql
-- Q7: City with worst night margin per order

WITH city_margin AS (
    SELECT
        city,
        COUNT(*) AS order_count,
        SUM(margin_before_store_cost) AS margin
    FROM orders
    WHERE since_launch = TRUE
      AND hour_band = 'Night'
    GROUP BY city
),
city_cost AS (
    SELECT
        city,
        SUM(night_store_cost) AS fixed_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    m.city,
    ROUND(
        (m.margin - c.fixed_cost) / m.order_count,
        2
    ) AS margin_per_night_order
FROM city_margin m
JOIN city_cost c ON m.city = c.city
ORDER BY margin_per_night_order
LIMIT 1;
```

## Q8: Night customer repeat rate

### Answer

```text
 night_customers  repeat_customers  repeat_rate_pct
            8968              7687            85.72
```

### SQL Query

```sql
-- Q8: Night customer repeat rate

WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = TRUE
      AND hour_band = 'Night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
        / COUNT(*),
        2
    ) AS repeat_rate_pct
FROM customer_orders;
```

## Q9: Refund rate by hour band

### Answer

```text
hour_band  refund_rate_pct
      Day             1.81
    Night             2.72
```

### SQL Query

```sql
-- Q9: Refund rate for night and day

SELECT
    hour_band,
    ROUND(
        100.0 * SUM(refund_amount) / SUM(gmv),
        2
    ) AS refund_rate_pct
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band
ORDER BY hour_band;
```

## Q10: Duplicate rows removed

### Answer

```text
 duplicate_rows_removed
                   3702
```

### SQL Query

```sql
-- Q10: Duplicate rows removed

SELECT
    COUNT(*) - COUNT(DISTINCT order_id)
    AS duplicate_rows_removed
FROM raw_orders;
```

## Q11: Raw UTC timestamp rows

### Answer

```text
 utc_rows
   102224
```

### SQL Query

```sql
-- Q11: Raw UTC timestamp rows

SELECT
    COUNT(*) AS utc_rows
FROM raw_orders
WHERE RIGHT(created_at, 1) = 'Z';
```

## Q12: Experiment orders per user and lift

### Answer

```text
experiment_group  assigned_users  night_orders  orders_per_user  experiment_lift_pct
         control           20902       13589.0         0.650129                14.85
   free_delivery           21098       15754.0         0.746706                14.85
```

### SQL Query

```sql
-- Q12: Experiment night orders per assigned user and lift

WITH user_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = TRUE
      AND hour_band = 'Night'
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(u.night_orders, 0)) AS night_orders,
        AVG(COALESCE(u.night_orders, 0)) AS orders_per_user
    FROM experiment e
    LEFT JOIN user_orders u
        ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
),
comparison AS (
    SELECT
        MAX(CASE
            WHEN experiment_group = 'free_delivery'
            THEN orders_per_user
        END) AS free_delivery,
        MAX(CASE
            WHEN experiment_group = 'control'
            THEN orders_per_user
        END) AS control
    FROM group_metrics
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.night_orders,
    ROUND(g.orders_per_user, 6) AS orders_per_user,
    ROUND(
        100.0 * (c.free_delivery - c.control)
        / NULLIF(c.control, 0),
        2
    ) AS experiment_lift_pct
FROM group_metrics g
CROSS JOIN comparison c
ORDER BY g.experiment_group;
```

