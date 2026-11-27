# Assumptions (living document; every number here is an ASSUMPTION unless marked "from data")

M5 contains unit sales, weekly shelf prices and a calendar. It does NOT contain inventory on hand, unit cost, supplier lead time, order costs or service targets. Everything below is chosen by us, labelled as such in the dashboard, and tested in a sensitivity run (Day 2).

| # | Assumption | Value | Where set | Why this value | Sensitivity to run |
|---|---|---|---|---|---|
| 1 | Supplier lead time | 1 week | `config.LEAD_TIME_WEEKS` | Typical store-replenishment from a DC; placeholder | 1, 2, 3 weeks |
| 2 | Review period | 1 week (order every week) | `config.REVIEW_PERIOD_WEEKS` | Matches Walmart-week data grain | 1, 2 weeks |
| 3 | Target service level | 95% | `config.SERVICE_LEVEL` | Common grocery target | 90, 95, 98% |
| 4 | Unit cost | 70% of shelf price | `config.UNIT_COST_PCT_OF_PRICE` | Rough grocery margin; no cost data | 60-80% |
| 5 | Holding cost | 20% of unit cost per year | `config.HOLDING_COST_PCT` | Common textbook range 15-30% | 15, 20, 30% |
| 6 | Zero sales = zero demand | Treated as true demand | (none) | We cannot see stockouts in M5. Real demand on stockout days is under-recorded ("censored demand"), so forecasts may be slightly low | Mention as limitation |
| 7 | Not-carried weeks | Weeks with no shelf price are excluded from SKU eligibility | `prepare_data.select_skus` | Missing price means item not on sale, not "demand = 0" | none |
| 8 | Starting inventory in simulation | Order-up-to level at first holdout week | Day 2 | Avoids a fake stockout in week 1 | none |
| 9 | Demand realised in simulation | Actual holdout sales | Day 2 | Best available proxy | none |

From data (not assumptions): weekly units, shelf prices, calendar events, SNAP days.
