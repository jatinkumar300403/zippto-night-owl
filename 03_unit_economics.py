"""Step 3: contribution margin by city and hour band, break-even and fee test.

Run after 01_clean.py and 02_questions.py:  python 03_unit_economics.py
Writes unit_economics.md
"""
import duckdb

con = duckdb.connect("zippto.duckdb")

# One row per order since launch, with every step of the margin calculation.
# Night store cost: each store-night's 2,300 is shared equally by that store-night's orders.
con.execute("""
CREATE OR REPLACE TABLE order_margin AS
WITH base AS (
    SELECT o.*, CAST(o.ordered_at_ist AS DATE) AS order_date,
           CASE WHEN order_hour < 2  THEN '00-02 night'
                WHEN order_hour < 4  THEN '02-04 night'
                WHEN order_hour < 6  THEN '04-06'
                WHEN order_hour < 12 THEN '06-12'
                WHEN order_hour < 18 THEN '12-18'
                WHEN order_hour < 22 THEN '18-22'
                ELSE '22-24' END AS hour_band,
           c.margin_rate * (o.gmv - o.discount) AS goods_margin,
           h.rider_cost_per_order AS rider_cost, c.packaging, c.night_store_cost
    FROM launch_orders o
    JOIN cost_rider_by_hour h ON h.hour = o.order_hour
    CROSS JOIN cost_sheet c
)
SELECT b.* EXCLUDE (night_store_cost), e.experiment_group,
       CASE WHEN is_night THEN night_store_cost / count(*) OVER (PARTITION BY store_id, order_date, is_night)
            ELSE 0 END AS store_cost
FROM base b JOIN experiment_assignment e USING (customer_id)
""")
con.execute("ALTER TABLE order_margin ADD COLUMN contribution DOUBLE")
con.execute("UPDATE order_margin SET contribution = margin_before_store - store_cost")

STEPS = """count(*) AS orders,
       round(avg(gmv), 1) AS gmv, round(avg(discount), 1) AS discount,
       round(avg(goods_margin), 1) AS goods_margin_22pct, round(avg(delivery_fee), 1) AS delivery_fee,
       round(avg(rider_cost), 1) AS rider, round(avg(packaging), 1) AS packaging,
       round(avg(store_cost), 1) AS store_cost, round(avg(contribution), 1) AS margin_per_order"""

TABLES = [
("Margin steps per order, night vs day (₹)",
 f"SELECT period, {STEPS} FROM order_margin GROUP BY period ORDER BY period DESC"),
("Margin steps per order by hour band (₹)",
 f"SELECT hour_band, {STEPS} FROM order_margin GROUP BY hour_band ORDER BY hour_band"),
("Margin per order by city and hour band (₹)",
 "SELECT * FROM (PIVOT (SELECT city, hour_band, contribution FROM order_margin) "
 "ON hour_band USING round(avg(contribution), 1) GROUP BY city) ORDER BY city"),
("Orders by city and hour band",
 "SELECT * FROM (PIVOT (SELECT city, hour_band FROM order_margin) "
 "ON hour_band USING count(*) GROUP BY city) ORDER BY city"),
("Night orders by hour (all 16 stores)", """
SELECT order_hour, count(*) AS orders, round(count(*) / (16.0 * 56), 1) AS orders_per_store_night,
       round(avg(margin_before_store), 1) AS margin_before_store_cost
FROM order_margin WHERE is_night GROUP BY order_hour ORDER BY order_hour"""),
("Break-even by city, as run today", """
SELECT o.city,
       round(count(*) / (4.0 * 56), 1) AS orders_per_store_night,
       round(avg(margin_before_store), 1) AS margin_before_store_cost,
       round(2300 / avg(margin_before_store), 1) AS break_even_orders,
       round(sum(margin_before_store) / 56 / 2300, 1) AS stores_volume_can_pay_for,
       round(sum(contribution)) AS profit_8_weeks_inr
FROM order_margin o WHERE is_night GROUP BY o.city ORDER BY profit_8_weeks_inr DESC"""),
# What if everyone paid 25? The control group already does, so scale it up to all users.
# Range = 95% confidence interval from customer-to-customer variation.
("If everyone paid the ₹25 fee (scaled from the control group)", """
WITH per_user AS (
    SELECT c.customer_id, c.city, e.experiment_group,
           count(o.order_id) AS n, coalesce(sum(o.margin_before_store), 0) AS m
    FROM customers c JOIN experiment_assignment e USING (customer_id)
    LEFT JOIN order_margin o ON o.customer_id = c.customer_id AND o.is_night
    GROUP BY ALL
), g AS (
    SELECT city, count(*) AS users,
           avg(n) FILTER (experiment_group = 'control') AS n_mean,
           avg(m) FILTER (experiment_group = 'control') AS m_mean,
           stddev_samp(m) FILTER (experiment_group = 'control')
               / sqrt(count(*) FILTER (experiment_group = 'control')) AS m_se
    FROM per_user GROUP BY city
)
SELECT city, round(users * n_mean / 224, 1) AS orders_per_store_night,
       round(m_mean / n_mean, 1) AS margin_before_store_cost,
       round(2300 / (m_mean / n_mean), 1) AS break_even_orders,
       round(users * m_mean - 224 * 2300) AS profit_8_weeks_inr,
       round(users * (m_mean - 1.96 * m_se) - 224 * 2300) AS low,
       round(users * (m_mean + 1.96 * m_se) - 224 * 2300) AS high
FROM g ORDER BY profit_8_weeks_inr DESC"""),
("Does it hold if refunds are counted? Margin per order (₹)", """
SELECT period, round(avg(contribution), 1) AS as_defined,
       round(avg(contribution - 0.22 * refund_amount), 1) AS lose_margin_on_refunds,
       round(avg(contribution - refund_amount), 1) AS lose_full_refund
FROM order_margin GROUP BY period ORDER BY period DESC"""),
("Fee test again, with refunds counted (8-week profit, ₹)", """
WITH per_user AS (
    SELECT c.customer_id, c.city, e.experiment_group,
           coalesce(sum(o.margin_before_store), 0) AS m, coalesce(sum(o.refund_amount), 0) AS r
    FROM customers c JOIN experiment_assignment e USING (customer_id)
    LEFT JOIN order_margin o ON o.customer_id = c.customer_id AND o.is_night
    GROUP BY ALL
)
SELECT city,
       round(count(*) * avg(m) FILTER (experiment_group = 'control') - 224 * 2300) AS as_defined,
       round(count(*) * avg(m - 0.22 * r) FILTER (experiment_group = 'control') - 224 * 2300) AS lose_margin_on_refunds,
       round(count(*) * avg(m - r) FILTER (experiment_group = 'control') - 224 * 2300) AS lose_full_refund
FROM per_user GROUP BY city ORDER BY as_defined DESC"""),
("Plan in the CFO memo: result and day-order risk", """
WITH per_user AS (
    SELECT c.customer_id, c.city, e.experiment_group,
           coalesce(sum(o.margin_before_store) FILTER (o.is_night), 0) AS night_m,
           count(o.order_id) FILTER (o.is_night) AS night_n,
           count(o.order_id) FILTER (NOT o.is_night) AS day_n,
           coalesce(sum(o.margin_before_store) FILTER (NOT o.is_night), 0) AS day_m
    FROM customers c JOIN experiment_assignment e USING (customer_id)
    LEFT JOIN order_margin o ON o.customer_id = c.customer_id
    GROUP BY ALL
), city AS (
    SELECT city, count(*) * avg(night_m) FILTER (experiment_group = 'control') - 224 * 2300 AS fee_profit,
           sum(day_n) FILTER (night_n > 0) AS day_n, sum(day_m) FILTER (night_n > 0) AS day_m
    FROM per_user GROUP BY city
), t AS (
    SELECT sum(fee_profit) FILTER (city IN ('Bengaluru', 'Mumbai')) AS kept,
           -sum(fee_profit) FILTER (city IN ('Hyderabad', 'Gurugram')) AS avoided,
           sum(day_n) FILTER (city IN ('Hyderabad', 'Gurugram')) AS day_n,
           sum(day_m) FILTER (city IN ('Hyderabad', 'Gurugram')) AS day_m
    FROM city
)
SELECT round(kept) AS kept_cities_profit_8_weeks_inr, round(avoided) AS paused_cities_loss_avoided_inr,
       CAST(day_n AS BIGINT) AS day_orders_by_their_night_customers,
       round(day_m / day_n, 1) AS margin_per_day_order,
       round(avoided / (day_m / day_n)) AS lost_day_orders_that_cancel_the_saving,
       round(100 * avoided / day_m, 1) AS as_pct_of_their_day_orders
FROM t"""),
]


def fmt(v):
    if isinstance(v, float):
        return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:,.1f}"
    return f"{v:,}" if isinstance(v, int) else str(v)


out = ["# Zippto Night Owl: unit economics (since launch)", ""]
for title, sql in TABLES:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    table = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    table += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
    print(f"\n{title}\n" + "\n".join(table))
    out += [f"## {title}", "", *table, ""]
out += ["## Notes", "",
        "- Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost.",
        "- Each store-night's ₹2,300 is shared equally by that store-night's orders, as the cost sheet says.",
        "- 4 night stores per city x 56 nights = 224 store-nights per city.",
        "- The fee test assumes all users would behave like the control group, who paid ₹25.",
        "- Day margin excludes daytime store costs, because the cost sheet does not give them.", ""]
open("unit_economics.md", "w", encoding="utf-8").write("\n".join(out))

# Checks: totals must agree with step 2 and with the store bill.
total, n = con.execute("SELECT sum(store_cost), avg(contribution) FROM order_margin WHERE is_night").fetchone()
expected = con.execute("SELECT sum(store_cost) FROM night_store_cost").fetchone()[0]
assert abs(total - expected) < 1, "store cost does not add up (a store-night may have no orders)"
assert con.execute("SELECT count(*) FROM order_margin").fetchone() == con.execute("SELECT count(*) FROM launch_orders").fetchone()
print(f"\nChecks passed: store cost {total:,.0f}, night margin {n:.2f}. Saved unit_economics.md")
