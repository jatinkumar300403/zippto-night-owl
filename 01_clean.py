"""Step 1: load the raw CSVs, clean orders, and save everything to zippto.duckdb.

Run from the project folder:  python 01_clean.py
Expects the dataset files inside ./data. Also writes data_quality.md
"""
import duckdb

con = duckdb.connect("zippto.duckdb")

# Load raw files. Orders are read as text so nothing is converted silently.
con.execute("CREATE OR REPLACE TABLE raw_orders AS "
            "SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true)")
for t in ["customers", "stores", "riders", "experiment_assignment", "cost_rider_by_hour"]:
    con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_csv('data/{t}.csv', header=true)")

# Fix types, timestamps (UTC -> IST) and city names. No rows are dropped here.
con.execute("""
CREATE OR REPLACE TABLE orders_typed AS
SELECT
    order_id,
    replace(order_id, '-R', '') AS base_order_id,   -- refunds are named <order_id>-R
    customer_id, store_id, rider_id,
    CASE lower(trim(city))
        WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
        WHEN 'mumbai'    THEN 'Mumbai'    WHEN 'bombay'    THEN 'Mumbai'
        WHEN 'gurugram'  THEN 'Gurugram'  WHEN 'gurgaon'   THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd'       THEN 'Hyderabad'
    END AS city,
    CAST(replace(replace(created_at, 'T', ' '), 'Z', '') AS TIMESTAMP)
        + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ordered_at_ist,
    source_system, status,
    CAST(gmv AS DOUBLE) AS gmv,
    CAST(discount AS DOUBLE) AS discount,
    CAST(delivery_fee AS DOUBLE) AS delivery_fee,
    nullif(promo_code, '') AS promo_code,
    CAST(promised_minutes AS INTEGER) AS promised_minutes,
    CAST(nullif(delivered_minutes, '') AS DOUBLE) AS delivered_minutes,
    lower(is_test) = 'true' AS is_test
FROM raw_orders
""")

# Keep one row per order_id.
con.execute("""
CREATE OR REPLACE TABLE orders_dedup AS
SELECT * FROM orders_typed
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1
""")

# Final tables: delivered orders, and refunds linked to them.
con.execute("""
CREATE OR REPLACE TABLE orders AS
SELECT *,
       hour(ordered_at_ist) AS order_hour,
       hour(ordered_at_ist) < 4 AS is_night,
       ordered_at_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM orders_dedup
WHERE status = 'DELIVERED' AND NOT is_test
""")
con.execute("""
CREATE OR REPLACE TABLE refunds AS
SELECT r.base_order_id AS order_id, -r.gmv AS refund_amount, r.ordered_at_ist AS refunded_at_ist
FROM orders_dedup r JOIN orders o ON o.order_id = r.base_order_id
WHERE r.status = 'REFUNDED'
""")


def one(sql):
    return con.execute(sql).fetchone()[0]


print("Row counts")
print("  raw rows               ", one("SELECT count(*) FROM raw_orders"))
print("  UTC rows fixed         ", one("SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'"))
print("  city names fixed       ", one("""SELECT count(*) FROM raw_orders
                                          WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')"""))
print("  duplicates removed     ", one("SELECT (SELECT count(*) FROM raw_orders) - (SELECT count(*) FROM orders_dedup)"))
print("  test orders removed    ", one("SELECT count(*) FROM orders_dedup WHERE is_test"), "(after removing duplicates)")
print("  cancelled excluded     ", one("SELECT count(*) FROM orders_dedup WHERE status='CANCELLED' AND NOT is_test"), "(after removing duplicates)")
print("  refunds linked         ", one("SELECT count(*) FROM refunds"))
print("  clean delivered orders ", one("SELECT count(*) FROM orders"))

# Checks: the script stops if any of these fail.
assert one("SELECT count(*) FROM orders_typed WHERE city IS NULL") == 0, "unmapped city"
assert one("SELECT count(*) - count(DISTINCT order_id) FROM orders") == 0, "duplicate order_id left"
assert one("SELECT count(*) FROM orders WHERE is_night AND NOT since_launch") == 0, "night orders before launch"
assert one("SELECT count(*) FROM orders_dedup WHERE status='REFUNDED'") == one("SELECT count(*) FROM refunds"), "unlinked refunds"
assert one("SELECT count(*) FROM orders o JOIN stores s USING (store_id) WHERE o.city <> s.city") == 0, "city differs from store"

# Data quality table, with rows left after each step.
raw = one("SELECT count(*) FROM raw_orders")
dedup = one("SELECT count(*) FROM orders_dedup")
test_raw = one("SELECT count(*) FROM orders_typed WHERE is_test")
test = one("SELECT count(*) FROM orders_dedup WHERE is_test")
canc_raw = one("SELECT count(*) FROM orders_typed WHERE status='CANCELLED'")
canc = one("SELECT count(*) FROM orders_dedup WHERE status='CANCELLED' AND NOT is_test")
ref_raw = one("SELECT count(*) FROM orders_typed WHERE status='REFUNDED'")
ref = one("SELECT count(*) FROM refunds")
utc = one("SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'")
city = one("SELECT count(*) FROM raw_orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')")
ghost = one("""SELECT count(*) FROM orders o JOIN raw_orders r USING (order_id, source_system)
               WHERE NOT o.since_launch
                 AND hour(CAST(replace(replace(r.created_at,'T',' '),'Z','') AS TIMESTAMP)) < 4""")
a = raw
b = a - (raw - dedup)
c = b - test
e = c - canc
f = e - ref
rows = [
    ("UTC and IST mixed", utc, "Add 5h 30m to every timestamp ending in Z (all legacy_pos rows)", a, a),
    ("City spellings", city, "Map 13 spellings to 4 cities", a, a),
    ("Duplicate orders", raw - dedup, "Keep one row per order_id", a, b),
    ("Test orders", test_raw, "Remove rows flagged is_test", b, c),
    ("Cancelled orders", canc_raw, "Exclude, because only delivered orders count", c, e),
    ("Refunds as negative rows", ref_raw, "Move to a refunds table, linked by order_id without the -R suffix", e, f),
]
md = ["# Data quality", "", "| Issue | Raw rows affected | Fix | Rows before | Rows after |", "|---|---|---|---|---|"]
md += [f"| {i} | {n:,} | {x} | {p:,} | {q:,} |" for i, n, x, p, q in rows]
md += ["", "Raw counts overlap (a test order can also be a duplicate), so they don't subtract exactly. The before and after columns do.",
       "", f"Check on the time zone fix: before it, {ghost:,} delivered orders looked like night orders placed before night",
       "delivery launched. After it there are none.", ""]
open("data_quality.md", "w", encoding="utf-8").write("\n".join(md))
assert f == one("SELECT count(*) FROM orders"), "steps do not add up"
print("All checks passed. Saved zippto.duckdb and data_quality.md")
