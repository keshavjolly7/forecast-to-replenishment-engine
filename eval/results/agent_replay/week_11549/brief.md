# Weekly planner brief: plan week starting 2016-01-02 (wm_yr_wk 11549)

Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier.

## Summary
For the week starting 2016-01-02, the scope covers store CA_1, FOODS, 150 SKUs, weekly. There are 48 stockout-risk SKUs identified, and the stockout flag is a check on this plan week only, not a multi-week forecast. The draft purchase order contains 48 lines for 1064 total units with a total cost of $2184.55, noting that unit cost is a proxy (70% of shelf price), not a supplier cost.

The most urgent SKUs requiring attention are FOODS_3_319 with a shortfall of 36.3 units and a recommended order of 57.0 units, FOODS_3_024 with a shortfall of 26.9 units and a recommended order of 44.4 units, and FOODS_2_019 with a shortfall of 25.0 units and a recommended order of 129.9 units.

## Stock check
- Stockout risk: 48 of 150 SKUs. Stockout risk means the inventory position (on-hand plus on-order) at the start of the week is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.
- Overstock: 19 of 150 SKUs. Overstock means the inventory position is more than 6 weeks of forecast demand.
- Needs review: 66 SKUs with a stockout-risk flag, an overstock flag, or both (1 carry both).
- Auto-approve candidates: 84 SKUs with neither flag; 60 have a positive recommended order and 24 have a zero order.
- Slow movers: 13 SKUs forecast below 1.0 unit a week. This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.

## Needs attention first
The 5 most urgent of 48 stockout-risk SKUs (largest shortfall below the reorder point):

| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |
|---|---|---:|---:|---:|---:|---:|
| FOODS_3_319 | A | 20.8 | 39.1 | 75.3 | 36.3 | 57.0 |
| FOODS_3_024 | A | 17.5 | 60.7 | 87.6 | 26.9 | 44.4 |
| FOODS_2_019 | A | 104.9 | 130.5 | 155.5 | 25.0 | 129.9 |
| FOODS_2_277 | B | 12.9 | 0.0 | 23.1 | 23.1 | 36.0 |
| FOODS_3_697 | A | 73.2 | 79.7 | 102.2 | 22.6 | 95.8 |

## Draft purchase order
One draft covering the full stockout-risk set: 48 lines, 1064 units, total $2,184.55. Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units.

## Before you approve
- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.
- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.
- Approval is yours. This brief and the draft are not sent anywhere.
