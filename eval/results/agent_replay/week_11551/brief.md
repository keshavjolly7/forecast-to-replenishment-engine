# Weekly planner brief: plan week starting 2016-01-16 (wm_yr_wk 11551)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For week 11551 starting 2016-01-16, the replenishment plan for store CA_1, FOODS covers 150 SKUs using a lead time of 1 weeks and a 95 service level percent. There are 67 stockout-risk SKUs identified, and the draft purchase order contains 67 lines for a total of 1434 units with a total cost of 2537.64 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. 

The most urgent stockout-risk SKUs include FOODS_3_711 with a shortfall of 87.0 units and a recommended order of 137.7 units, FOODS_1_087 with a shortfall of 18.9 units and an order of 40.7 units, and FOODS_3_131 with a shortfall of 17.4 units and an order of 32.8 units. Please note the stockout flag is a check on this plan week only, not a multi-week forecast.

## Stock check
- Stockout risk: 67 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 18 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 84 SKUs with a stockout-risk flag, an overstock flag, or both (1 carry both).
- Auto-approve candidates: 66 SKUs with neither flag; 55 have a positive recommended order and 11 have a zero order.
- Slow movers: 11 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 67 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_711 | A | 50.8 | 88.3 | 175.2 | 87.0 | 137.7 |
| FOODS_1_087 | A | 21.8 | 17.6 | 36.4 | 18.9 | 40.7 |
| FOODS_3_131 | A | 15.4 | 11.3 | 28.7 | 17.4 | 32.8 |
| FOODS_3_205 | A | 21.5 | 29.0 | 44.4 | 15.4 | 37.0 |
| FOODS_1_006 | A | 13.2 | 11.7 | 26.8 | 15.1 | 28.3 |

## Draft purchase order
One draft covering the full stockout-risk set: 67 lines, 1434 units, total $2,537.64. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
