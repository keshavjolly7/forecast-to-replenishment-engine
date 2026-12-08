# Weekly planner brief: plan week starting 2016-05-07 (wm_yr_wk 11615)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For week 11615 starting on 2016-05-07, store CA_1 FOODS has 65 stockout-risk SKUs out of 150 SKUs in scope. The draft purchase order contains 65 lines, 2355 total units, and a total cost of 4112.26 dollars, noting that unit cost is a proxy (70% of shelf price), not a supplier cost. The stockout flag is a check on this plan week only, not a multi-week forecast.

The most urgent SKUs include FOODS_3_090 with a shortfall of 93.0 units and a recommended order of 530.4 units, FOODS_3_741 with a shortfall of 81.1 units and a recommended order of 217.0 units, and FOODS_3_580 with a shortfall of 48.4 units and a recommended order of 90.6 units.

## Stock check
- Stockout risk: 65 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 18 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 83 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both).
- Auto-approve candidates: 67 SKUs with neither flag; 56 have a positive recommended order and 11 have a zero order.
- Slow movers: 5 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 65 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_090 | A | 437.4 | 555.7 | 648.7 | 93.0 | 530.4 |
| FOODS_3_741 | A | 135.9 | 108.5 | 189.6 | 81.1 | 217.0 |
| FOODS_3_580 | A | 42.1 | 57.0 | 105.5 | 48.4 | 90.6 |
| FOODS_3_697 | A | 91.2 | 98.1 | 120.3 | 22.2 | 113.4 |
| FOODS_3_744 | A | 73.2 | 95.4 | 112.5 | 17.0 | 90.2 |

## Draft purchase order
One draft covering the full stockout-risk set: 65 lines, 2355 units, total $4,112.26. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
