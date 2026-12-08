# Weekly planner brief: plan week starting 2016-05-14 (wm_yr_wk 11616)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-05-14 covering store CA_1, FOODS, 150 SKUs, weekly, there are 51 stockout-risk SKUs. The draft purchase order contains 51 lines, 927 units, and a total cost of 1652.11 (note that unit cost is a proxy (70% of shelf price), not a supplier cost). This stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs include FOODS_3_711 with a shortfall of 30.2 units and a recommended order of 80.3 units, FOODS_3_707 with a shortfall of 18.6 units and a recommended order of 33.3 units, and FOODS_3_747 with a shortfall of 16.5 units and a recommended order of 49.7 units.

## Stock check
- Stockout risk: 51 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 17 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 68 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 82 SKUs with neither flag; 71 have a positive recommended order and 11 have a zero order.
- Slow movers: 5 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 51 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_711 | A | 50.1 | 144.4 | 174.6 | 30.2 | 80.3 |
| FOODS_3_707 | A | 14.6 | 9.4 | 28.1 | 18.6 | 33.3 |
| FOODS_3_747 | A | 33.1 | 44.1 | 60.6 | 16.5 | 49.7 |
| FOODS_3_227 | A | 42.9 | 53.5 | 69.6 | 16.1 | 59.0 |
| FOODS_2_151 | B | 11.7 | 5.1 | 20.3 | 15.2 | 26.9 |

## Draft purchase order
One draft covering the full stockout-risk set: 51 lines, 927 units, total $1,652.11. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
