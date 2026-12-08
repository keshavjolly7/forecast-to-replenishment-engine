# Weekly planner brief: plan week starting 2016-03-05 (wm_yr_wk 11606)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-03-05 in store CA_1, FOODS, covering 150 SKUs, there are 69 stockout-risk SKUs. The draft purchase order contains 69 lines for a total of 1723 units and a total cost of 3275.68 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs include FOODS_3_090 with a shortfall of 32.9 units and a recommended order of 335.2 units, FOODS_2_241 with a shortfall of 21.7 units and a recommended order of 56.5 units, and FOODS_3_747 with a shortfall of 21.4 units and a recommended order of 50.4 units.

## Stock check
- Stockout risk: 69 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 14 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 83 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 67 SKUs with neither flag; 56 have a positive recommended order and 11 have a zero order.
- Slow movers: 8 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 69 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 302.2 | 480.6 | 513.5 | 32.9 | 335.2 |
| FOODS_2_241 | A | 34.7 | 50.6 | 72.3 | 21.7 | 56.5 |
| FOODS_3_747 | A | 29.0 | 35.0 | 56.5 | 21.4 | 50.4 |
| FOODS_3_292 | A | 33.0 | 57.0 | 73.6 | 16.6 | 49.6 |
| FOODS_2_019 | A | 131.9 | 166.7 | 182.6 | 15.8 | 147.8 |

## Draft purchase order
One draft covering the full stockout-risk set: 69 lines, 1723 units, total $3,275.68. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
