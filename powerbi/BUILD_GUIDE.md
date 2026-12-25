# Power BI build guide (Windows, Power BI Desktop)

**Status.** The 4-page report described here was built in Power BI Desktop from these files; screenshots are in `powerbi/screenshots/`. The KPI values on its pages match `expected_values.csv`. The `.pbix` itself is not in the repository because it embeds the M5-derived tables (see the data note at the end).

| File | What it is | How it was checked |
|---|---|---|
| `powerbi/data/*.csv` (9 files, rebuilt locally by `python src/run_all.py`) | Star-schema tables ready to load | `python tests/test_powerbi_export.py`: keys unique, every key resolves, KPIs recomputed from these files equal the project's own result tables |
| `powerbi/measures.dax` | 46 measures to paste in one at a time | Used in the report; values match `expected_values.csv` |
| `powerbi/measures_all_in_one.dax` | The same 46 measures as one DAX query (alternative to pasting one by one) | Paste into DAX query view, Run, then add the measures to the model |
| `powerbi/check_numbers.dax` | A DAX query that prints the key KPIs | Compare its output with `expected_values.csv` |
| `powerbi/expected_values.csv` | The same KPIs computed independently in pandas | Use it in Step 5 to prove your measures are right |
| `outputs/figures/04-07_*.png` | Static previews of the four pages drawn in Python | Same CSVs; a target to match |

Expect 2-3 hours for a first build. If a measure returns a different number from `expected_values.csv`, trust the CSV and fix the measure (Step 5).

## Step 0. Install
Power BI Desktop is free: Microsoft Store > "Power BI Desktop" (or microsoft.com/power-bi). You do not need a Pro licence for anything in this guide. Do not click "Publish": publishing needs a work/school account, and see the data note at the end.

## Step 1. Build the data and load it
The CSVs are not in the repository (M5 data terms). From the project root, with the raw files in `data/raw/`, run `python src/run_all.py`; it writes all nine files to `powerbi/data/`.

In Power BI Desktop: **Home > Get data > Text/CSV**, open each file in `powerbi\data\`, and choose **Transform Data** (not Load). Do this for all nine files. Then in Power Query:
* `dim_calendar`: set `week_start`, `week_end`, `month_start` to **Date**; `wm_yr_wk`, `week_index`, `year`, `holdout_week_number` to **Whole number**.
* Every `wm_yr_wk` column (all three facts) must be **Whole number** (same type as the dimension).
* Flag columns (`stockout`, `overstock`, `stockout_risk`, `overstock_flag`, `slow_mover`, `auto_approve`, `is_*`) are 1/0: set to **Whole number**.
* `fact_sensitivity[service_level_pct]` is blank for the spreadsheet rows, which is correct (the spreadsheet rule has no service level): keep it a **Decimal number**.
* Click **Close & Apply**.

Tip: use **Get data > Folder** if you prefer one dialog, but then each file needs "Combine" steps; nine Text/CSV loads is simpler.

## Step 2. Model (relationships)
Open **Model view** (left icon). Delete any relationship Power BI guessed that is not in this table, then create these by dragging the column on the "one" side onto the column on the "many" side. Cardinality is One-to-many (1:*), cross-filter direction **Single** (dimension filters fact). No bidirectional filters.

| One side (dimension) | Many side | Column |
|---|---|---|
| `dim_sku` | `fact_forecast`, `fact_sim_weekly`, `fact_replenishment_plan` | `sku` |
| `dim_abc` | `dim_sku` | `abc_class` |
| `dim_calendar` | `fact_forecast`, `fact_sim_weekly`, `fact_replenishment_plan` | `wm_yr_wk` |
| `dim_policy` | `fact_sim_weekly`, `fact_sensitivity` | `policy` |
| `dim_method` | `fact_forecast` | `method` |

Why a star: filters (class, week, policy, method) flow down from the small dimension tables into the big fact tables, so every measure responds to every slicer without extra DAX.

Then, still in Model view:
* **Sort by column:** `dim_abc[abc_label]` by `sort_order`; `dim_policy[policy_label]` by `sort_order`; `dim_method[method_label]` by `sort_order` (select the column > Column tools > Sort by column).
* **Hide in report view** the key columns on fact tables (`sku`, `wm_yr_wk`, `policy`, `method`) so people use the dimension fields in slicers.
* `fact_sensitivity` is aggregated over all SKUs, so it **cannot** be sliced by SKU class or week. Say so on page 4.

## Step 3. Add the measures
1. **Home > Enter data**, leave one blank column, name the table `_Measures`, Load.
2. **Modeling > New measure.** Paste one measure from `powerbi/measures.dax` (from its name to the end of its formula), press Enter. Repeat for all 46. Comments (`//`) can be left out.
3. Format as you go (select the measure > Measure tools): fill rates, WAPE, bias and shares as **Percentage, 1 decimal**; the `$` measures as **Currency, 2 decimals**; counts as **Whole number, thousands separator**. `Fill Rate Gain (pts)` and `WAPE Improvement vs Baseline (pts)` are already in points: 1 decimal, no % sign.
4. Delete the blank column in `_Measures`.

## Step 4. Settings for all pages
Page size 16:9. Add a small text box footer on every page: *"Data: M5 Walmart, store CA_1, FOODS, 150 SKUs, 26 held-out weeks (21 Nov 2015 - 20 May 2016). Inventory valued at cost = 70% of shelf price (assumption). 'Inventory $ per SKU' is an average per SKU, not a store total."* Keep the "per SKU" wording exactly: it is the label that stops a reader mistaking $31.79 for the whole store.

## Step 5. Check your numbers (do this before building visuals)
On a scratch page add a **Table** visual, drop `dim_policy[policy]` into Rows and these measures into Values: `Fill Rate`, `Inventory $ per SKU`, `Inventory $ Total`, `Stockout SKU-Weeks`, `Lost Sales Units`, `Overstock SKU-Weeks`. Compare to `powerbi/expected_values.csv` (rows where `filter` starts with `dim_policy`). Then a second table with `dim_method[method]` in Rows and `WAPE`, `Forecast Bias`, `MAE (units per SKU-week)`; and a card each for `Auto-Approve Share`, `Auto-Approve SKUs`, `Stockout-Risk SKUs`, `Recommended Order Cost`.

Key values you should see (all from the CSV, rounded):
* Spreadsheet: fill rate 95.4%, inventory $34.87 per SKU ($5,230.86 total), 439 stockout SKU-weeks, 245 overstock SKU-weeks.
* Statistical: fill rate 96.9%, inventory $31.79 per SKU ($4,768.29 total), 288 stockout SKU-weeks, 458 overstock SKU-weeks.
* WAPE: hybrid 33.0%, LightGBM 33.5%, 4-week average 35.3%.
* Plan week: 86 of 150 auto-approve (57.3%), 51 stockout-risk SKUs.

If a number is off: (a) a relationship is missing or bidirectional; (b) a column has the wrong data type (text instead of number); (c) a measure was pasted with a typo. Delete the scratch page when all match.

## Step 6. Build the four pages
The PNGs in `outputs/figures/` show what each page should say; your visuals will look more polished.

### Page 1: Executive KPIs (target: `04_exec_kpis.png`)
Question it answers: *does the forecast-based policy serve more demand with less stock than the spreadsheet rule?*
* Slicers: `dim_abc[abc_label]` (so you can show class A / B / C results), `dim_calendar[holdout_week_number]` range.
* Cards, two rows (spreadsheet on top, statistical below): `Fill Rate (Spreadsheet)` / `Fill Rate (Statistical)`; `Inventory $ per SKU (Spreadsheet)` / `(Statistical)`; `Stockout SKU-Weeks (Spreadsheet)` / `(Statistical)`.
* Delta cards: `Fill Rate Gain (pts)`, `Inventory $ Change %`, `Stockout SKU-Weeks Avoided`.
* Clustered column chart: X = `dim_policy[policy_label]`, Y = `Fill Rate` (turn Data labels on; set Y-axis minimum to 90 **and say so in the title**, or start at 0 to be safe).
* Card: `Auto-Approve Share` with the subtitle "rule-based share (no stockout or overstock flag), not a measured planner approval rate".
* Text box "Trade-off": *the statistical policy raises overstock SKU-weeks (458 vs 245); extra protection is not free.* Only write numbers you can see on the page.

### Page 2: Item worklist (target: `05_item_worklist.png`)
Question: *which SKUs should the planner look at first, and what should be ordered?*
* Slicers: `fact_replenishment_plan[primary_flag]` (stockout_risk / overstock / slow_mover / ok), `dim_abc[abc_label]`, `fact_replenishment_plan[review_status]`.
* Table visual: `dim_sku[sku]`, `dim_abc[abc_class]`, `fact_replenishment_plan[forecast]`, `[inventory_position]`, `[reorder_point]`, `[gap_to_reorder_point]`, `[order_qty]`, `[order_cost]`, `[weeks_of_cover]`, `[primary_flag]`, `[review_status]`. Make the numeric fields "Sum" (one row per SKU, so Sum = the value). Sort by `gap_to_reorder_point` descending: positive gap means the SKU is below its reorder point. Add data bars or a red background rule on the gap column (Format > Cell elements > Conditional formatting).
* Cards: `Stockout-Risk SKUs`, `Overstock-Flag SKUs`, `Recommended Order Units`, `Recommended Order Cost` (label it "at cost proxy").
* Optional: a **Bar chart** of top 12 SKUs by `gap_to_reorder_point` (Filters pane > Top N) with `reorder_point` and `inventory_position` as values.
* Tooltip text: `forecast`, `safety_stock`, `reorder_point`, `order_up_to` so a planner can see where the order comes from.
* Note: the plan is a **replay of the last held-out week**, not a live feed. Say so in a text box.

### Page 3: Forecast accuracy (target: `06_forecast_accuracy.png`)
Question: *is the forecast better than the simple method a planner would use, and where does it fail?*
* Slicer: `dim_abc[abc_label]`.
* Bar chart: Y = `dim_method[method_label]`, X = `WAPE`, sorted ascending, data labels on. Lower is better; highlight the 4-week average ("baseline to beat") with a different bar colour (Format > Bars > Colors > fx rule on `dim_method[is_baseline_to_beat]`).
* Clustered column: X = `dim_abc[abc_label]`, Legend = `dim_method[method_label]`, Y = `WAPE`. Filter the visual to the four methods in the preview (naive, 4-week average, LightGBM, hybrid) with the visual-level filter on `dim_method[method]`. This shows the honest result: LightGBM loses on class C, which is why the hybrid uses the 4-week average there.
* Line chart: X = `dim_calendar[holdout_week_number]`, Y = `WAPE`, Legend = `dim_method[method_label]` (filter to hybrid and 4-week average) to show stability over the 26 weeks.
* Cards: `WAPE (selected method)` (select one method in a slicer on `dim_method[method_label]`), `Forecast Bias`, `MAE (units per SKU-week)`, `WAPE Improvement vs Baseline (pts)`.
* Footnote: "WAPE = total absolute error / total actual units. Rolling one-week-ahead forecasts; the hybrid rule was fixed on the 26 weeks before the holdout."

### Page 4: What-if sensitivity (target: `07_whatif_sensitivity.png`)
Question: *what happens when supplier lead time or the service target changes?*
* Line chart 1: X = `fact_sensitivity[lead_time_weeks]`, Legend = `fact_sensitivity[series_label]`, Y = `Scenario Fill Rate`. Make the X-axis **Categorical** so only 1, 2, 3 show.
* Line chart 2: same axis and legend, Y = `Scenario Inventory $ per SKU` (chart title must say "per SKU").
* Table: `scenario_label`, `Scenario Fill Rate`, `Scenario Inventory $ per SKU`, `Scenario Inventory $ Total`, `Scenario Stockout SKU-Weeks`, `Scenario Lost Sales Units`.
* Text box: "Only lead times of 1-3 weeks and service levels of 90/95/98% were simulated. For any other value, use the Streamlit copilot (it re-runs the simulation) instead of reading between the points."
* Takeaway line (check it against the table before keeping it): the original spreadsheet rule's fill rate falls from 95.4% to 84.4% to 69.7% as lead time goes 1 to 2 to 3 weeks, because cover stays at 3 weeks. That is not a fair lead-time comparison. Against the adaptive spreadsheet in `outputs/tables/simulation_adaptive.csv`, fill rates stay close and the statistical policy holds less inventory. The 95% statistical policy stays between 95.8% and 96.9%, with inventory dollars per SKU rising from $31.79 to $55.15.

## Step 7. Finish
* **File > Save as** `powerbi/replenishment_report.pbix` (git-ignored: it embeds the data).
* Take screenshots of each page into `powerbi/screenshots/` (Windows+Shift+S).
* **File > Export > PDF** if you want a copy to share privately (`powerbi/*.pdf` is git-ignored too).
* If a relationship or measure misbehaves, check the table in Step 2 first.

## Data note before sharing anything public
The CSVs and the `.pbix` contain data derived from the M5 (Walmart) competition files. The Kaggle rules allow non-commercial use only and do not allow redistributing the data (see `data/README.md`). Keep the CSVs and the `.pbix` private; share screenshots. Do not click "Publish".

## Refreshing after a model change
Re-run `python src/run_all.py` (or just `simulate.py`, `powerbi_export.py`, `key_visuals.py`), then in Power BI **Home > Refresh**. If you move the project folder: **Transform data > Data source settings > Change source** for each CSV.
