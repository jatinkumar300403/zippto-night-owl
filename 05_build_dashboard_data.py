"""Step 5a: make one small file for the dashboard (all 16 weeks, delivered orders).

Run after steps 1-3:  python 05_build_dashboard_data.py
Writes dashboard/dashboard_data.parquet
"""
import os
import duckdb

os.makedirs("dashboard", exist_ok=True)
con = duckdb.connect("zippto.duckdb", read_only=True)
con.execute("""
COPY (
    SELECT o.customer_id, o.store_id, o.city, e.experiment_group,
           CAST(date_diff('day', DATE '2026-08-03', CAST(o.ordered_at_ist AS DATE)) // 7 + 1 AS TINYINT) AS week,
           CAST(o.order_hour AS TINYINT) AS hour, o.is_night,
           CASE WHEN o.order_hour < 2  THEN '12-2 AM (night)' WHEN o.order_hour < 4  THEN '2-4 AM (night)'
                WHEN o.order_hour < 12 THEN '4 AM-12 PM'      WHEN o.order_hour < 18 THEN '12-6 PM'
                WHEN o.order_hour < 22 THEN '6-10 PM'         ELSE '10 PM-12 AM' END AS hour_band,
           o.gmv,
           o.delivered_minutes <= o.promised_minutes AS on_time,
           c.margin_rate * (o.gmv - o.discount) + o.delivery_fee - h.rider_cost_per_order - c.packaging
               - CASE WHEN o.is_night THEN c.night_store_cost
                      / count(*) OVER (PARTITION BY o.store_id, CAST(o.ordered_at_ist AS DATE), o.is_night)
                 ELSE 0 END AS margin
    FROM orders o
    JOIN experiment_assignment e USING (customer_id)
    JOIN cost_rider_by_hour h ON h.hour = o.order_hour
    CROSS JOIN cost_sheet c
) TO 'dashboard/dashboard_data.parquet' (FORMAT parquet, COMPRESSION zstd)
""")
n, night = con.execute("""SELECT count(*), avg(margin) FILTER (is_night)
                          FROM 'dashboard/dashboard_data.parquet'""").fetchone()
assert n == con.execute("SELECT count(*) FROM orders").fetchone()[0], "row count changed"
print(f"Saved {n:,} orders, night margin {night:.2f}, "
      f"{os.path.getsize('dashboard/dashboard_data.parquet')/1e6:.1f} MB")
