# Data quality

| Issue | Raw rows affected | Fix | Rows before | Rows after |
|---|---|---|---|---|
| UTC and IST mixed | 102,224 | Add 5h 30m to every timestamp ending in Z (all legacy_pos rows) | 340,249 | 340,249 |
| City spellings | 102,359 | Map 13 spellings to 4 cities | 340,249 | 340,249 |
| Duplicate orders | 3,702 | Keep one row per order_id | 340,249 | 336,547 |
| Test orders | 917 | Remove rows flagged is_test | 336,547 | 335,647 |
| Cancelled orders | 8,793 | Exclude, because only delivered orders count | 335,647 | 326,986 |
| Refunds as negative rows | 10,128 | Move to a refunds table, linked by order_id without the -R suffix | 326,986 | 316,981 |

Raw counts overlap (a test order can also be a duplicate), so they don't subtract exactly. The before and after columns do.

Check on the time zone fix: before it, 3,425 delivered orders looked like night orders placed before night
delivery launched. After it there are none.
