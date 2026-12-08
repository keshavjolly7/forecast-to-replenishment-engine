# Weekly planner brief: plan week starting 2016-03-12 (wm_yr_wk 11607)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-03-12, covering store CA_1, FOODS, 150 SKUs, weekly, there are 64 stockout-risk SKUs. The stockout flag is a check on this plan week only, not a multi-week forecast.

The draft purchase order contains 64 lines, 1711 units, and a total cost of $3149.85 (note that unit cost is a proxy, 70% of shelf price, not a supplier cost). The most urgent SKUs are FOODS_3_090 with a shortfall of 156.7 units and a recommended order of 550.8 units, FOODS_3_697 with a shortfall of 23.2 units and a recommended order of 101.7 units, and FOODS_2_388 with a shortfall of 13.5 units and a recommended order of 29.7 units.

## Stock check
- Stockout risk: 64 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 14 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 77 SKUs with a stockout-risk flag, an overstock flag, or both (1 carry both).
- Auto-approve candidates: 73 SKUs with neither flag; 59 have a positive recommended order and 14 have a zero order.
- Slow movers: 5 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 64 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 394.1 | 448.7 | 605.4 | 156.7 | 550.8 |
| FOODS_3_697 | A | 78.5 | 84.3 | 107.5 | 23.2 | 101.7 |
| FOODS_2_388 | A | 16.2 | 20.4 | 33.9 | 13.5 | 29.7 |
| FOODS_3_423 | A | 19.9 | 24.4 | 37.8 | 13.4 | 33.3 |
| FOODS_3_574 | A | 34.4 | 42.4 | 54.6 | 12.1 | 46.5 |

## Draft purchase order
One draft covering the full stockout-risk set: 64 lines, 1711 units, total $3,149.85. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
