"""Step 2: answer the 12 business questions from zippto.duckdb.

Run after 01_clean.py:  python 02_questions.py
Writes answer_table.md (question, answer, query) and 12_questions.sql.
"""
import json
import duckdb

con = duckdb.connect("zippto.duckdb")
cost = json.load(open("data/cost_sheet.json"))
con.execute("CREATE OR REPLACE TABLE cost_sheet AS SELECT ? AS margin_rate, ? AS packaging, ? AS night_store_cost",
            [cost["gross_margin_on_goods"], cost["packaging_cost_per_order"],
             cost["night_store_cost_per_store_per_night_inr"]])

# Reusable view: one row per order since launch, with refund and margin BEFORE night store cost.
LAUNCH_ORDERS = """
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
"""
con.execute(LAUNCH_ORDERS)

# Reusable view: total night store cost per city = night-enabled stores x nights x cost.
# Counted from the store list, so a store-night with no orders would still be charged.
NIGHT_STORE_COST = """
CREATE OR REPLACE VIEW night_store_cost AS
SELECT s.city, count(*) * n.nights * c.night_store_cost AS store_cost
FROM stores s
CROSS JOIN cost_sheet c
CROSS JOIN (SELECT date_diff('day', DATE '2026-09-28', max(CAST(ordered_at_ist AS DATE))) + 1 AS nights
            FROM orders) n
WHERE s.night_enabled
GROUP BY s.city, n.nights, c.night_store_cost
"""
con.execute(NIGHT_STORE_COST)

QUESTIONS = [
("Q1", "Delivered orders after cleaning (all 16 weeks)", """
SELECT count(*) AS delivered_orders
FROM orders"""),

("Q2", "Net GMV by city since launch, ranked", """
SELECT rank() OVER (ORDER BY sum(gmv - refund_amount) DESC) AS city_rank,
       city,
       round(sum(gmv - refund_amount)) AS net_gmv_inr
FROM launch_orders
GROUP BY city
ORDER BY city_rank"""),

("Q3", "Night share of orders since launch (%)", """
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct
FROM launch_orders"""),

("Q4", "Average order value, night and day", """
SELECT period, round(avg(gmv), 2) AS aov_inr
FROM launch_orders
GROUP BY period ORDER BY period DESC"""),

("Q5", "On-time %, night and day", """
SELECT period,
       round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM launch_orders
GROUP BY period ORDER BY period DESC"""),

("Q6", "Contribution margin per order, night and day", """
SELECT period,
       round(avg(margin_before_store), 2) AS margin_before_store_cost,
       round((sum(margin_before_store)
              - CASE WHEN period = 'night' THEN (SELECT sum(store_cost) FROM night_store_cost) ELSE 0 END)
             / count(*), 2) AS contribution_margin_inr
FROM launch_orders
GROUP BY period ORDER BY period DESC"""),

("Q7", "City with the most negative margin per night order (first row)", """
SELECT o.city,
       count(*) AS night_orders,
       round((sum(o.margin_before_store) - any_value(s.store_cost)) / count(*), 2) AS contribution_margin_inr
FROM launch_orders o
JOIN night_store_cost s USING (city)
WHERE o.is_night
GROUP BY o.city
ORDER BY contribution_margin_inr"""),

("Q8", "Night repeat rate (%)", """
WITH per_customer AS (
    SELECT customer_id, count(*) AS night_orders
    FROM launch_orders WHERE is_night
    GROUP BY customer_id
)
SELECT count(*) AS night_customers,
       round(100.0 * avg((night_orders >= 2)::INT), 2) AS repeat_rate_pct
FROM per_customer"""),

("Q9", "Refund rate (% of GMV), night and day", """
SELECT period, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct
FROM launch_orders
GROUP BY period ORDER BY period DESC"""),

("Q10", "Duplicate order rows removed", """
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM raw_orders"""),

("Q11", "Raw rows stamped in UTC", """
SELECT count(*) AS utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z'"""),

("Q12", "Night orders per assigned user by group, and % lift", """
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
FROM g"""),
]


def fmt(v):
    if isinstance(v, float):
        return f"{v:,.0f}" if abs(v) >= 100000 else f"{v:,.4f}".rstrip("0").rstrip(".")
    return f"{v:,}" if isinstance(v, int) else str(v)


views = [("launch_orders", LAUNCH_ORDERS), ("night_store_cost", NIGHT_STORE_COST)]
out = ["# Zippto Night Owl: answer table", ""]
for num, title, sql in QUESTIONS:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    print(f"\n{num}. {title}")
    for r in rows:
        print("   " + " | ".join(f"{c}: {fmt(v)}" for c, v in zip(cols, r)))
    out += [f"## {num}. {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
    out += ["", "```sql", sql.strip(), "```", ""]
out += ["## Shared views used by the queries", ""]
for name, sql in views:
    out += [f"**{name}**", "", "```sql", sql.strip(), "```", ""]
out += ["## Assumptions", "",
        "- Q6 and Q7 follow the cost sheet formula, which does not subtract refunds.",
        "- Q10 counts repeated order_id rows, including repeated refund rows, before test orders are removed.",
        "- Q12 divides by every assigned user, including users with no night orders.", ""]
open("answer_table.md", "w", encoding="utf-8").write("\n".join(out))
sql_file = ["-- Zippto Night Owl: the 12 business questions. Written by 02_questions.py; tables come from 01_clean.py.",
            "-- cost_sheet is data/cost_sheet.json loaded as one row (margin_rate, packaging, night_store_cost).", ""]
sql_file += [f"-- View: {name}\n{sql.strip()};\n" for name, sql in views]
sql_file += [f"-- {num}. {title}\n{sql.strip()};\n" for num, title, sql in QUESTIONS]
open("12_questions.sql", "w", encoding="utf-8").write("\n".join(sql_file))
print("\nSaved answer_table.md and 12_questions.sql")
