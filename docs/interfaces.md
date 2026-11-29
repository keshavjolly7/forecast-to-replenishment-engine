# Output feeds (`outputs/interfaces/`)

`python src/export_interfaces.py` (run by `src/run_all.py`) writes two plain CSV files from the plan week of the replay, so another tool, such as a freight planner or an exceptions queue, could read the engine's output without touching its code. They are regenerated locally and not committed (they contain SKU-level data derived from M5).

## weekly_outbound_orders.csv (one row per SKU, 150 rows)
`sku, store_id, week_start, wm_yr_wk, order_qty, unit_cost, sell_price, need_by_week_start, source_policy`
* `order_qty`: recommended order for the plan week under the statistical policy (continuous; no pack sizes).
* `unit_cost`: cost proxy = 70% of shelf price (an assumption; M5 has no costs).
* `need_by_week_start` = `week_start` + lead time (1 week by default).
* `source_policy`: `statistical_95`.

## exceptions_feed.csv (only SKUs that need review, 64 rows)
`sku, store_id, week_start, flag_type, severity, order_qty, forecast_units, on_hand_proxy, reason, review_status`
* `flag_type`: `stockout_risk` (51 SKUs) or `overstock` (13 SKUs); a SKU with both flags is listed as `stockout_risk`. `severity` and `reason` currently repeat `flag_type`.
* `on_hand_proxy`: simulated on-hand at the start of the plan week; it comes from the simulation, not from M5 (M5 has no inventory data).
* `review_status`: `needs_review`. SKUs with no stockout or overstock flag are auto-approve candidates under a stated rule and are not in this file; that rule is not a measured planner approval rate.
