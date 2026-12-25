# Assumptions

M5 contains unit sales, weekly shelf prices and a calendar. It does **not** contain inventory on hand, unit cost, supplier lead time, order costs or service targets. Everything below is an assumption chosen for this project unless it is marked "from data". Each value is set in `src/config.py` (or the file named), so it can be changed and the pipeline re-run.

| # | Assumption | Value | Where set | Why this value | Tested in the sensitivity run? |
|---|---|---|---|---|---|
| 1 | Supplier lead time | 1 week | `config.LEAD_TIME_WEEKS` | Typical store replenishment from a distribution centre; matches the weekly data grain | **Yes: 1, 2 and 3 weeks** |
| 2 | Review period | 1 week (order every week) | `config.REVIEW_PERIOD_WEEKS` | Matches the Walmart-week data grain | No |
| 3 | Target service level | 95% | `config.SERVICE_LEVEL` | A common grocery target | **Yes: 90, 95 and 98%** |
| 4 | Unit cost | **70% of shelf price** | `config.UNIT_COST_PCT_OF_PRICE` | Rough grocery margin; M5 has no costs | No. It scales every inventory-dollar figure by the same factor, so it does not change fill rate or the % change in inventory dollars between policies |
| 5 | Holding cost | 20% of unit cost per year | `config.HOLDING_COST_PCT` | Common textbook range 15-30% | No. Reported in `simulation_results.csv` only; no decision uses it |
| 6 | Zero sales = zero demand | Treated as true demand | (none) | M5 does not show stockouts, so demand on out-of-stock days is under-recorded ("censored demand") and forecasts may be slightly low | Listed as a limitation; no correction applied |
| 7 | Weeks with no shelf price | Treated as "not carried", not as zero demand, when choosing SKUs | `prepare_data.select_skus` | A missing price means the item was not on sale | No |
| 8 | Starting inventory in the simulation | Each policy starts at its own order-up-to level in the first holdout week | `simulate.py` | Avoids an artificial stockout in week 1 | No |
| 9 | Demand in the simulation | Actual holdout sales | `simulate.py` | Best available proxy | No |
| 10 | Spreadsheet policy (original baseline) | Order up to 3 weeks of 4-week moving-average demand; no statistical safety stock. Cover does **not** grow with lead time | `config.DOS_COVER_WEEKS`, `simulate.py` | The "days-of-supply" method a planner often runs in Excel | Lead time 1-3 weeks. At lead time 3 the protection period is 4 weeks, so this 3-week cover cannot cover lead time |
| 10b | Adaptive spreadsheet policy (fair baseline) | Cover = lead time + review period + buffer. Buffer chosen on the 26-week calibration window: smallest candidate in {0,1,2,3} whose calibration fill rate is at least 95% | `simulate.tune_adaptive_buffer`, `outputs/tables/dos_adaptive_tune.csv` | A spreadsheet rule that still uses one cover for every item, but can cover lead time | Holdout lead time 1-3 weeks; buffer is **not** retuned on the holdout |
| 11 | Overstock flag | End-of-week stock above 6 weeks of forecast | `config.OVERSTOCK_COVER_WEEKS` | A simple, visible threshold | No |
| 12 | Auto-approve rule | An order is an auto-approve *candidate* if it has no stockout-risk or overstock flag; otherwise it needs review | `simulate.py` | Stands in for "share of orders a planner approves unchanged" until real planners test the tool | No. It is a rule-based share, not a measured approval rate |

From data (not assumptions): weekly units, shelf prices, calendar events, SNAP days.

## Units used in the results
* **Inventory $** is average end-of-week inventory valued at cost (assumption 4). Unless a figure says "store total", it is an **average per SKU** over the 150 SKUs and 26 weeks. The store total is 150 times the per-SKU figure.
* **Fill rate** = units sold / units demanded over the 26 held-out weeks.
