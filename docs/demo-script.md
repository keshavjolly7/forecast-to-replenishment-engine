# 2-minute demo script: Streamlit app

**Setup before recording:** build the results first (`python src/run_all.py`, see the README), then `streamlit run app.py` in the project folder, browser at 100% zoom, window about 1400 px wide, Results tab open. Do not set an API key: the demo uses the no-key mode so it is repeatable and offline. Pre-load nothing; every click below is live. Read numbers from the screen, not from memory.

**Pace:** narration is 234 words over 120 seconds (about 117 words per minute averaged, no segment above about 155), which leaves gaps for clicks and loading. Rehearse once with a timer; if you run over, shorten the 0:12 segment first.

| Time | Shot (what is on screen) | Narration (say this) |
|---|---|---|
| 0:00-0:12 | Results tab, title and four KPI tiles | "Order too little and you lose sales; order too much and cash sits on the shelf. This engine decides how much to order, and explains why." |
| 0:12-0:35 | Point at the four KPI cards, then the **Policy comparison** charts | "I tested it on real Walmart data: 150 food items, one store, 26 weeks held out. Against a fair spreadsheet that covers lead time plus a two-week buffer, fill rates are about the same: 96.9 percent versus 97.5 at a one-week lead time, and that gap is not significant. The statistical policy holds much less stock: 32 dollars per SKU versus 64. The old three-week rule is a weaker baseline, especially when lead time grows, because it does not cover lead time." |
| 0:35-0:47 | Same table, hover the overstock column | "It is not free: the overstock flag trips more often, 458 SKU-weeks against 245. I show that trade-off." |
| 0:47-1:02 | Scroll to **Replenishment worklist**, filter is on needs_review | "The planner's worklist: forecast, safety stock, reorder point and order quantity per item. Fifty-seven percent have no stockout or overstock flag, a rule-based share, not a measured approval rate." |
| 1:02-1:12 | Scroll to the **What if supplier lead time changes?** charts | "If I leave the spreadsheet stuck at three weeks of cover, its fill rate falls to 69.7 percent at a three-week lead time. That comparison is unfair. Against a spreadsheet whose cover grows with lead time, fill rates stay close, and the statistical policy still holds less inventory." |
| 1:12-1:22 | Click the **Copilot** tab, click **Which items are at risk of stockout?** | "Now the copilot. It does no math; it calls Python tools and quotes them. Fifty-one of 150 items are below their reorder point." |
| 1:22-1:38 | Type or click **Explain FOODS_1_006**; open the **Tool calls** expander | "Why FOODS_1_006? Forecast 11.0, safety stock 13.6, reorder point 24.6, position 23.1, so order 12.5. The green check confirms every number is in the tool output." |
| 1:38-1:50 | Click **What if lead time doubles?** | "If lead time doubles, the tool re-runs the simulation: fill rate 96.9 to 96.6 percent, inventory up 34.8 percent." |
| 1:50-2:00 | Click **Draft a purchase order for the auto-approve set**; show the download button | "It drafts a purchase order for approval, 71 lines at cost proxy. Public data, stated assumptions, nothing sent." |

## Numbers on this page and where they come from
Check each against the screen before recording (all from `outputs/tables/` or a copilot run; `replenishment_plan.csv` is rebuilt locally by the pipeline; re-run `python src/copilot_demo.py` to refresh `docs/copilot-examples.md`):
* 95.4% / 96.9% fill rate vs the original 3-week rule, inventory $ per SKU $34.87 vs $31.79 (not statistically significant: interval -$7.45 to +$0.76), 439 vs 288 stockout SKU-weeks, 245 vs 458 overstock SKU-weeks: `simulation_results.csv`.
* Fair adaptive spreadsheet at lead time 1: fill rate 97.5%, inventory $63.71 per SKU; statistical policy $31.79. Difference in fill rate not significant (p = 0.33). Files: `simulation_adaptive.csv`, `backing_stats.csv`.
* 57% no-flag share (86 of 150): `replenishment_plan.csv` (`review_status`).
* Original 3-week rule at 3-week lead time: 69.7% fill rate (`sensitivity.csv`). Fair adaptive spreadsheet at 3-week lead time: 95.3% fill, $77.77 per SKU; statistical policy 95.8%, $55.15 (`simulation_adaptive.csv`).
* 51 stockout-risk SKUs, FOODS_1_006 figures, lead-time-doubles result (96.9 to 96.6, +34.8%), 71-line PO: copilot output in `docs/copilot-examples.md`.

## If something goes wrong on camera
* Copilot answers with the help text: the question did not match a pattern. Use the example buttons.
* A number differs from the script: the data or model was re-run. Trust the screen, fix the narration.
* Say "per SKU" whenever you quote inventory dollars; never call $31.79 the store total (the store total is 150 times that).

## Do not claim
* That the 1.5-point fill-rate gain versus the original 3-week rule will hold in any other store or company.
* That the 69.7% vs 95.8% gap at a 3-week lead time is a fair comparison.
* That inventory is 8.8% lower. The $31.79 vs $34.87 difference is not statistically significant.
* That the weekly routine predicts stockouts better than a naive threshold.
* That the auto-approve share is a measured planner approval rate.
* That the copilot uses an LLM in this recording (no key is set; it is templated from tool output).
