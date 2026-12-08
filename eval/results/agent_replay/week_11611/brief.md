# Weekly planner brief: plan week starting 2016-04-09 (wm_yr_wk 11611)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-04-09, store CA_1 FOODS has 66 stockout-risk SKUs out of 150 SKUs in scope. The draft purchase order contains 66 lines for a total of 1205 units, with a total cost of 2627.98 dollars, where unit cost is a proxy (70% of shelf price), not a supplier cost. Note that the stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs include FOODS_3_580 with a shortfall of 34.2 units and a recommended order of 65.7 units, FOODS_3_747 with a shortfall of 22.5 units and a recommended order of 58.2 units, and FOODS_3_503 with a shortfall of 18.5 units and a recommended order of 51.7 units.

## Stock check
- Stockout risk: 66 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 16 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 82 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 68 SKUs with neither flag; 60 have a positive recommended order and 8 have a zero order.
- Slow movers: 4 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 66 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_580 | A | 31.4 | 60.6 | 94.8 | 34.2 | 65.7 |
| FOODS_3_747 | A | 35.7 | 40.6 | 63.1 | 22.5 | 58.2 |
| FOODS_3_503 | A | 33.2 | 24.5 | 43.0 | 18.5 | 51.7 |
| FOODS_3_292 | A | 37.9 | 61.3 | 78.5 | 17.2 | 55.1 |
| FOODS_3_577 | A | 19.7 | 20.8 | 34.7 | 14.0 | 33.7 |

## Draft purchase order
One draft covering the full stockout-risk set: 66 lines, 1205 units, total $2,627.98. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
