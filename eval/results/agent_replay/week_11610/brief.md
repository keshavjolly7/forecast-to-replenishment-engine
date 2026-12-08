# Weekly planner brief: plan week starting 2016-04-02 (wm_yr_wk 11610)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-04-02, covering store CA_1, FOODS, 150 SKUs, weekly, there are 64 stockout-risk SKUs identified. The stockout flag is a check on this plan week only, not a multi-week forecast. 

The draft purchase order contains 64 lines, 1895 units, and a total cost of 3435.96 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The most urgent SKUs requiring attention are FOODS_3_090 with a shortfall of 91.7 units and a recommended order of 482.6 units, FOODS_3_755 with a shortfall of 34.1 units and a recommended order of 115.8 units, and FOODS_3_230 with a shortfall of 22.0 units and a recommended order of 56.1 units.

## Stock check
- Stockout risk: 64 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 15 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 79 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 71 SKUs with neither flag; 58 have a positive recommended order and 13 have a zero order.
- Slow movers: 5 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 64 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 390.9 | 510.5 | 602.2 | 91.7 | 482.6 |
| FOODS_3_755 | A | 81.7 | 134.0 | 168.0 | 34.1 | 115.8 |
| FOODS_3_230 | A | 34.1 | 25.1 | 47.2 | 22.0 | 56.1 |
| FOODS_3_227 | A | 44.2 | 49.0 | 71.0 | 22.0 | 66.2 |
| FOODS_3_741 | A | 139.9 | 177.0 | 193.6 | 16.6 | 156.4 |

## Draft purchase order
One draft covering the full stockout-risk set: 64 lines, 1895 units, total $3,435.96. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
