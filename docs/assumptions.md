# Assumptions (living document; every number here is an ASSUMPTION unless marked "from data")

M5 contains unit sales, weekly shelf prices and a calendar. It does NOT contain inventory on hand, unit cost, supplier lead time, order costs or service targets. Everything below is chosen by us, labelled as such in the dashboard, and tested in a sensitivity run (Day 2). This is the "honest assumptions" rule from the Nov 21 portfolio plan.

The plan's example starting point was lead time 7 days and holding cost 20% a year. We use 1 week (the same as 7 days, and it matches the weekly grain) and 20%.

| # | Assumption | Value | Where set | Why this value | Sensitivity to run on Day 2 |
|---|---|---|---|---|---|
| 1 | Supplier lead time | 1 week | `config.LEAD_TIME_WEEKS` | Typical store replenishment from a DC; matches the plan's 7-day example | **1, 2, 3 weeks** (the "what if lead time doubles" demo) |
| 2 | Review period | 1 week (order every week) | `config.REVIEW_PERIOD_WEEKS` | Matches Walmart-week data grain | 1 week in the demo; 2 weeks only if ahead of schedule |
| 3 | Target service level | 95% | `config.SERVICE_LEVEL` | Common grocery target | **90, 95, 98%** |
| 4 | Unit cost | 70% of shelf price | `config.UNIT_COST_PCT_OF_PRICE` | Rough grocery margin; no cost data | 60% and 80% (for inventory $ only; fill rate will not change) |
| 5 | Holding cost | 20% of unit cost per year | `config.HOLDING_COST_PCT` | Common textbook range 15-30%; same as the plan's example | 15, 20, 30% |
| 6 | Zero sales = zero demand | Treated as true demand | (none) | We cannot see stockouts in M5. Real demand on stockout days is under-recorded ("censored demand"), so forecasts may be slightly low | Mention as a limitation; do not invent a correction |
| 7 | Not-carried weeks | Weeks with no shelf price are excluded from SKU eligibility | `prepare_data.select_skus` | Missing price means item not on sale, not "demand = 0" | none |
| 8 | Starting inventory in simulation | Order-up-to level at first holdout week | Day 2 | Avoids a fake stockout in week 1 | none |
| 9 | Demand realised in simulation | Actual holdout sales | Day 2 | Best available proxy | none |
| 10 | Spreadsheet policy (the baseline to beat) | Order up to 3 weeks of 4-week moving-average demand; no statistical safety stock | Day 2 `simulate.py` | This is the "days-of-supply" method a planner runs in Excel | Cover target 2 / 3 / 4 weeks if ahead of schedule |
| 11 | Auto-approve rule (MVP, no real testers yet) | An order is an auto-approve *candidate* if it has no stockout or overstock flag; otherwise it needs review | Day 2 flags | Stands in for the north-star metric ("share of orders approved without edits") until 3-5 planners test the tool after Nov 29 | Thresholds in config (weeks of cover, value cutoff) |

From data (not assumptions): weekly units, shelf prices, calendar events, SNAP days.

## Headline results these assumptions affect
1. Fill rate and average inventory dollars vs the spreadsheet policy (must report even if the statistical policy does not win).
2. Share of orders that are auto-approve candidates under rule 11 (a rule-based proxy, not a measured planner approval rate).
