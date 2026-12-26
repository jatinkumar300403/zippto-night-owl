# Zippto Night Owl: answer table

## Q1. Delivered orders after cleaning (all 16 weeks)

| delivered_orders |
|---|
| 316,981 |

```sql
SELECT count(*) AS delivered_orders
FROM orders
```

## Q2. Net GMV by city since launch, ranked

| city_rank | city | net_gmv_inr |
|---|---|---|
| 1 | Bengaluru | 32,123,772 |
| 2 | Mumbai | 29,164,027 |
| 3 | Gurugram | 17,017,373 |
| 4 | Hyderabad | 16,815,853 |

```sql
SELECT rank() OVER (ORDER BY sum(gmv - refund_amount) DESC) AS city_rank,
       city,
       round(sum(gmv - refund_amount)) AS net_gmv_inr
FROM launch_orders
GROUP BY city
ORDER BY city_rank
```

## Q3. Night share of orders since launch (%)

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct
FROM launch_orders
```

## Q4. Average order value, night and day

| period | aov_inr |
|---|---|
| night | 475.08 |
| day | 575.3 |

```sql
SELECT period, round(avg(gmv), 2) AS aov_inr
FROM launch_orders
GROUP BY period ORDER BY period DESC
```

## Q5. On-time %, night and day

| period | on_time_pct |
|---|---|
| night | 80.31 |
| day | 66.58 |

```sql
SELECT period,
       round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM launch_orders
GROUP BY period ORDER BY period DESC
```

## Q6. Contribution margin per order, night and day

| period | margin_before_store_cost | contribution_margin_inr |
|---|---|---|
| night | 48.71 | -21.52 |
| day | 97.17 | 97.17 |

```sql
SELECT period,
       round(avg(margin_before_store), 2) AS margin_before_store_cost,
       round((sum(margin_before_store)
              - CASE WHEN period = 'night' THEN (SELECT sum(store_cost) FROM night_store_cost) ELSE 0 END)
             / count(*), 2) AS contribution_margin_inr
FROM launch_orders
GROUP BY period ORDER BY period DESC
```

## Q7. City with the most negative margin per night order (first row)

| city | night_orders | contribution_margin_inr |
|---|---|---|
| Hyderabad | 5,061 | -52.14 |
| Gurugram | 5,239 | -50.65 |
| Mumbai | 8,973 | -9.41 |
| Bengaluru | 10,070 | -1.77 |

```sql
SELECT o.city,
       count(*) AS night_orders,
       round((sum(o.margin_before_store) - any_value(s.store_cost)) / count(*), 2) AS contribution_margin_inr
FROM launch_orders o
JOIN night_store_cost s USING (city)
WHERE o.is_night
GROUP BY o.city
ORDER BY contribution_margin_inr
```

## Q8. Night repeat rate (%)

| night_customers | repeat_rate_pct |
|---|---|
| 8,968 | 85.72 |

```sql
WITH per_customer AS (
    SELECT customer_id, count(*) AS night_orders
    FROM launch_orders WHERE is_night
    GROUP BY customer_id
)
SELECT count(*) AS night_customers,
       round(100.0 * avg((night_orders >= 2)::INT), 2) AS repeat_rate_pct
FROM per_customer
```

## Q9. Refund rate (% of GMV), night and day

| period | refund_rate_pct |
|---|---|
| night | 2.72 |
| day | 1.81 |

```sql
SELECT period, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct
FROM launch_orders
GROUP BY period ORDER BY period DESC
```

## Q10. Duplicate order rows removed

| duplicate_rows |
|---|
| 3,702 |

```sql
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM raw_orders
```

## Q11. Raw rows stamped in UTC

| utc_rows |
|---|
| 102,224 |

```sql
SELECT count(*) AS utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z'
```

## Q12. Night orders per assigned user by group, and % lift

| free_delivery | control | lift_pct |
|---|---|---|
| 0.7467 | 0.6501 | 14.85 |

```sql
WITH per_user AS (
    SELECT e.experiment_group, e.customer_id, count(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN launch_orders o ON o.customer_id = e.customer_id AND o.is_night
    GROUP BY e.experiment_group, e.customer_id
), g AS (
    SELECT avg(night_orders) FILTER (experiment_group = 'free_delivery') AS free_delivery,
           avg(night_orders) FILTER (experiment_group = 'control') AS control
    FROM per_user
)
SELECT round(free_delivery, 4) AS free_delivery, round(control, 4) AS control,
       round(100.0 * (free_delivery / control - 1), 2) AS lift_pct
FROM g
```

## Shared views used by the queries

**launch_orders**

```sql
CREATE OR REPLACE VIEW launch_orders AS
SELECT o.*,
       CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
       coalesce(r.refund_amount, 0) AS refund_amount,
       c.margin_rate * (o.gmv - o.discount) + o.delivery_fee
           - h.rider_cost_per_order - c.packaging AS margin_before_store
FROM orders o
JOIN cost_rider_by_hour h ON h.hour = o.order_hour
CROSS JOIN cost_sheet c
LEFT JOIN refunds r USING (order_id)
WHERE o.since_launch
```

**night_store_cost**

```sql
CREATE OR REPLACE VIEW night_store_cost AS
SELECT s.city, count(*) * n.nights * c.night_store_cost AS store_cost
FROM stores s
CROSS JOIN cost_sheet c
CROSS JOIN (SELECT date_diff('day', DATE '2026-09-28', max(CAST(ordered_at_ist AS DATE))) + 1 AS nights
            FROM orders) n
WHERE s.night_enabled
GROUP BY s.city, n.nights, c.night_store_cost
```

## Assumptions

- Q6 and Q7 follow the cost sheet formula, which does not subtract refunds.
- Q10 counts repeated order_id rows, including repeated refund rows, before test orders are removed.
- Q12 divides by every assigned user, including users with no night orders.
