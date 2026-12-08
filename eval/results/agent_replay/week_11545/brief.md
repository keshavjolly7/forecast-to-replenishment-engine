# Weekly planner brief: plan week starting 2015-12-05 (wm_yr_wk 11545)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2015-12-05, the engine flags 59 stockout-risk SKUs out of 150 SKUs in scope for store CA_1, FOODS. The draft purchase order contains 59 lines, 1322 total units, and a total cost of 2759.69 dollars, where unit cost is a proxy (70% of shelf price), not a supplier cost. Note that the stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs include FOODS_2_019 with a shortfall of 37.0 units and recommended order of 160.4 units, FOODS_2_242 with a shortfall of 34.6 units and recommended order of 60.1 units, and FOODS_1_067 with a shortfall of 21.8 units and recommended order of 50.2 units.

## Stock check
- Stockout risk: 59 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 25 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 84 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 66 SKUs with neither flag; 53 have a positive recommended order and 13 have a zero order.
- Slow movers: 14 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 59 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_2_019 | A | 123.4 | 137.1 | 174.0 | 37.0 | 160.4 |
| FOODS_2_242 | B | 25.4 | 0.6 | 35.2 | 34.6 | 60.1 |
| FOODS_1_067 | A | 28.3 | 35.3 | 57.2 | 21.8 | 50.2 |
| FOODS_3_107 | A | 39.8 | 46.3 | 62.3 | 16.0 | 55.8 |
| FOODS_2_201 | A | 17.3 | 20.2 | 33.8 | 13.7 | 30.9 |

## Draft purchase order
One draft covering the full stockout-risk set: 59 lines, 1322 units, total $2,759.69. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
