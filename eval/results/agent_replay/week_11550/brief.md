# Weekly planner brief: plan week starting 2016-01-09 (wm_yr_wk 11550)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-01-09, store CA_1 FOODS has 62 stockout-risk SKUs out of 150 SKUs in scope. The draft purchase order contains 62 lines for a total of 1529 units, with a total cost of 2617.03 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. This stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs requiring attention are FOODS_3_580 with a shortfall of 57.6 units and a recommended order of 100.8 units, FOODS_3_319 with a shortfall of 50.7 units and a recommended order of 103.8 units, and FOODS_3_541 with a shortfall of 46.9 units and a recommended order of 87.4 units.

## Stock check
- Stockout risk: 62 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 22 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 84 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 66 SKUs with neither flag; 46 have a positive recommended order and 20 have a zero order.
- Slow movers: 15 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 62 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_580 | A | 43.2 | 49.0 | 106.6 | 57.6 | 100.8 |
| FOODS_3_319 | A | 53.1 | 57.0 | 107.7 | 50.7 | 103.8 |
| FOODS_3_541 | A | 40.5 | 85.7 | 132.6 | 46.9 | 87.4 |
| FOODS_3_024 | A | 27.8 | 76.1 | 97.9 | 21.8 | 49.5 |
| FOODS_3_755 | A | 58.0 | 124.5 | 144.3 | 19.9 | 77.9 |

## Draft purchase order
One draft covering the full stockout-risk set: 62 lines, 1529 units, total $2,617.03. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
