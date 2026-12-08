# Weekly planner brief: plan week starting 2016-03-26 (wm_yr_wk 11609)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-03-26, covering store CA_1, FOODS, 150 SKUs, weekly, there are 62 stockout-risk SKUs. The stockout flag is a check on this plan week only, not a multi-week forecast. The draft purchase order contains 62 lines, 2193 total units, and a total cost of $3843.68 (note that unit cost is a proxy, 70% of shelf price, not a supplier cost).

The most urgent SKUs include FOODS_3_090 with a shortfall of 64.2 units and recommended order of 414.8 units, FOODS_3_319 with a shortfall of 64.0 units and recommended order of 140.4 units, and FOODS_3_741 with a shortfall of 63.9 units and recommended order of 177.0 units.

## Stock check
- Stockout risk: 62 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 14 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 76 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 74 SKUs with neither flag; 59 have a positive recommended order and 15 have a zero order.
- Slow movers: 7 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 62 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 350.6 | 497.6 | 561.9 | 64.2 | 414.8 |
| FOODS_3_319 | A | 76.4 | 67.0 | 131.0 | 64.0 | 140.4 |
| FOODS_3_741 | A | 113.1 | 102.9 | 166.8 | 63.9 | 177.0 |
| FOODS_3_744 | A | 90.9 | 96.5 | 130.2 | 33.7 | 124.5 |
| FOODS_2_241 | A | 36.8 | 46.0 | 74.4 | 28.4 | 65.2 |

## Draft purchase order
One draft covering the full stockout-risk set: 62 lines, 2193 units, total $3,843.68. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
