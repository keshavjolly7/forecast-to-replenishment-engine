# Weekly planner brief: plan week starting 2015-12-19 (wm_yr_wk 11547)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2015-12-19, store CA_1 FOODS has 64 stockout-risk SKUs out of 150 SKUs in scope. The draft purchase order contains 64 lines for a total of 1224 units and a total cost of $2707.18, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. 

The most urgent stockout-risk SKUs include FOODS_1_021 with a shortfall of 25.7 units and a recommended order quantity of 69.7 units, FOODS_1_067 with a shortfall of 20.3 units and an order quantity of 50.2 units, and FOODS_3_744 with a shortfall of 18.7 units and an order quantity of 97.3 units. The stockout flag is a check on this plan week only, not a multi-week forecast.

## Stock check
- Stockout risk: 64 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 16 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 80 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 70 SKUs with neither flag; 52 have a positive recommended order and 18 have a zero order.
- Slow movers: 12 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 64 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_1_021 | A | 44.0 | 59.3 | 85.0 | 25.7 | 69.7 |
| FOODS_1_067 | A | 29.9 | 38.4 | 58.7 | 20.3 | 50.2 |
| FOODS_3_744 | A | 78.6 | 99.2 | 117.9 | 18.7 | 97.3 |
| FOODS_3_205 | A | 24.3 | 28.8 | 47.1 | 18.3 | 42.6 |
| FOODS_2_388 | A | 17.3 | 17.5 | 35.0 | 17.5 | 34.9 |

## Draft purchase order
One draft covering the full stockout-risk set: 64 lines, 1224 units, total $2,707.18. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
