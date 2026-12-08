# Weekly planner brief: plan week starting 2016-02-06 (wm_yr_wk 11602)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-02-06 covering store CA_1, FOODS, 150 SKUs, weekly, there are 49 stockout-risk SKUs identified. The stockout flag is a check on this plan week only, not a multi-week forecast.

The draft purchase order contains 49 lines totaling 996 units with a total cost of $1935.82, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The most urgent SKUs include FOODS_3_711 with a shortfall of 35.7 units and a recommended order of 106.1 units, FOODS_3_319 with a shortfall of 25.5 units and a recommended order of 79.0 units, and FOODS_3_747 with a shortfall of 18.7 units and a recommended order of 45.5 units.

## Stock check
- Stockout risk: 49 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 19 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 67 SKUs with a stockout-risk flag, an overstock flag, or both (1 carry both).
- Auto-approve candidates: 83 SKUs with neither flag; 70 have a positive recommended order and 13 have a zero order.
- Slow movers: 12 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 49 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_711 | A | 70.4 | 159.0 | 194.8 | 35.7 | 106.1 |
| FOODS_3_319 | A | 53.5 | 82.6 | 108.1 | 25.5 | 79.0 |
| FOODS_3_747 | A | 26.7 | 35.5 | 54.2 | 18.7 | 45.5 |
| FOODS_3_755 | A | 63.5 | 131.1 | 149.8 | 18.7 | 82.2 |
| FOODS_3_024 | A | 29.0 | 81.6 | 99.1 | 17.5 | 46.4 |

## Draft purchase order
One draft covering the full stockout-risk set: 49 lines, 996 units, total $1,935.82. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
