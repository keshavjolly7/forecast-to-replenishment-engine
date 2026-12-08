# Weekly planner brief: plan week starting 2016-02-13 (wm_yr_wk 11603)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-02-13, covering store CA_1, FOODS, 150 SKUs, weekly, there are 67 stockout-risk SKUs. The draft purchase order contains 67 lines, 1528 units, and a total cost of 2919.26 dollars, where this unit cost is a proxy (70% of shelf price), not a supplier cost. Note that the stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent stockout-risk SKUs include FOODS_3_741 with a shortfall of 55.4 units and a recommended order of 147.3 units, FOODS_3_755 with a shortfall of 43.0 units and a recommended order of 123.0 units, and FOODS_3_227 with a shortfall of 35.3 units and a recommended order of 89.1 units.

## Stock check
- Stockout risk: 67 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 19 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 85 SKUs with a stockout-risk flag, an overstock flag, or both (1 carry both).
- Auto-approve candidates: 65 SKUs with neither flag; 53 have a positive recommended order and 12 have a zero order.
- Slow movers: 11 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 67 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_741 | A | 91.9 | 90.2 | 145.6 | 55.4 | 147.3 |
| FOODS_3_755 | A | 80.0 | 123.3 | 166.3 | 43.0 | 123.0 |
| FOODS_3_227 | A | 53.7 | 45.1 | 80.5 | 35.3 | 89.1 |
| FOODS_3_230 | A | 27.7 | 19.0 | 40.7 | 21.7 | 49.4 |
| FOODS_1_134 | B | 15.2 | 8.2 | 29.1 | 21.0 | 36.2 |

## Draft purchase order
One draft covering the full stockout-risk set: 67 lines, 1528 units, total $2,919.26. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
