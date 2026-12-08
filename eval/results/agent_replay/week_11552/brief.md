# Weekly planner brief: plan week starting 2016-01-23 (wm_yr_wk 11552)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-01-23 covering store CA_1, FOODS, 150 SKUs, weekly, there are 60 stockout-risk SKUs identified. Note that the stockout flag is a check on this plan week only, not a multi-week forecast.

The draft purchase order contains 60 lines for 1052 total units, with a total cost of 1987.03 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The most urgent SKUs are FOODS_3_319 with a shortfall of 46.2 units and recommended order of 90.0 units, FOODS_3_177 with a shortfall of 19.9 units and recommended order of 30.2 units, and FOODS_2_364 with a shortfall of 13.0 units and recommended order of 28.3 units.

## Stock check
- Stockout risk: 60 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 15 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 75 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 75 SKUs with neither flag; 62 have a positive recommended order and 13 have a zero order.
- Slow movers: 12 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 60 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_319 | A | 43.8 | 52.1 | 98.4 | 46.2 | 90.0 |
| FOODS_3_177 | B | 10.4 | 1.0 | 20.9 | 19.9 | 30.2 |
| FOODS_2_364 | A | 15.2 | 11.5 | 24.6 | 13.0 | 28.3 |
| FOODS_3_290 | B | 12.3 | 12.6 | 23.6 | 10.9 | 23.2 |
| FOODS_3_671 | B | 11.0 | 9.3 | 19.5 | 10.2 | 21.2 |

## Draft purchase order
One draft covering the full stockout-risk set: 60 lines, 1052 units, total $1,987.03. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
