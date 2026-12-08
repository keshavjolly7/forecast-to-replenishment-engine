# Weekly planner brief: plan week starting 2016-02-20 (wm_yr_wk 11604)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-02-20, covering store CA_1, FOODS, 150 SKUs, weekly, there are 56 stockout-risk SKUs identified under a 1 week lead time and 95 percent service level. The stockout flag is a check on this plan week only, not a multi-week forecast. 

The draft purchase order contains 56 lines, 1385 total units, and a total cost of 2498.08 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The most urgent SKUs are FOODS_3_090 with a shortfall of 57.0 units and recommended order of 327.9 units, FOODS_3_711 with a shortfall of 54.0 units and recommended order of 113.0 units, and FOODS_3_292 with a shortfall of 25.1 units and recommended order of 59.6 units.

## Stock check
- Stockout risk: 56 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 17 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 73 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 77 SKUs with neither flag; 62 have a positive recommended order and 15 have a zero order.
- Slow movers: 8 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 56 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 271.0 | 425.2 | 482.2 | 57.0 | 327.9 |
| FOODS_3_711 | A | 59.0 | 129.4 | 183.4 | 54.0 | 113.0 |
| FOODS_3_292 | A | 34.4 | 49.8 | 75.0 | 25.1 | 59.6 |
| FOODS_3_644 | A | 39.9 | 37.1 | 61.9 | 24.8 | 64.8 |
| FOODS_2_019 | A | 95.8 | 132.3 | 146.4 | 14.1 | 109.9 |

## Draft purchase order
One draft covering the full stockout-risk set: 56 lines, 1385 units, total $2,498.08. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
