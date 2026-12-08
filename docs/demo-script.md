# 2-minute demo script: Streamlit app

**Setup before recording:** build the results first (`python src/run_all.py`, see the README), then `streamlit run app.py` in the project folder, browser at 100% zoom, window about 1400 px wide, Results tab open. Do not set an API key: the demo uses the no-key mode so it is repeatable and offline. Pre-load nothing; every click below is live. Read numbers from the screen, not from memory.

**Pace:** narration is 234 words over 120 seconds (about 117 words per minute averaged, no segment above about 155), which leaves gaps for clicks and loading. Rehearse once with a timer; if you run over, shorten the 0:12 segment first.

| Time | Shot (what is on screen) | Narration (say this) |
|---|---|---|
| 0:00-0:12 | Results tab, title and four KPI tiles | "Order too little and you lose sales; order too much and cash sits on the shelf. This engine decides how much to order, and explains why." |
| 0:12-0:35 | Point at the four KPI cards, then the **Policy comparison** charts | "I tested it on real Walmart data: 150 food items, one store, 26 weeks held out. The usual spreadsheet rule, three weeks of supply, fills 95.4 percent of demand. The forecast-based policy fills 96.9, and has 288 stockout weeks instead of 439. Inventory is about the same: three dollars lower per SKU, which is within the noise. Where it really pays off is a slower supplier: at a three-week lead time the spreadsheet rule falls to 69.7 percent and the policy holds 95.8." |
| 0:35-0:47 | Same table, hover the overstock column | "It is not free: the overstock flag trips more often, 458 SKU-weeks against 245. I show that trade-off." |
| 0:47-1:02 | Scroll to **Replenishment worklist**, filter is on needs_review | "The planner's worklist: forecast, safety stock, reorder point and order quantity per item. Fifty-seven percent have no stockout or overstock flag, a rule-based share, not a measured approval rate." |
| 1:02-1:12 | Scroll to the **What if supplier lead time changes?** charts | "Lead time is where the spreadsheet breaks: at three weeks its fill rate falls to 69.7 percent. The statistical policy holds 95.8, by holding more stock." |
| 1:12-1:22 | Click the **Copilot** tab, click **Which items are at risk of stockout?** | "Now the copilot. It does no math; it calls Python tools and quotes them. Fifty-one of 150 items are below their reorder point." |
| 1:22-1:38 | Type or click **Explain FOODS_1_006**; open the **Tool calls** expander | "Why FOODS_1_006? Forecast 11.0, safety stock 13.6, reorder point 24.6, position 23.1, so order 12.5. The green check confirms every number is in the tool output." |
| 1:38-1:50 | Click **What if lead time doubles?** | "If lead time doubles, the tool re-runs the simulation: fill rate 96.9 to 96.6 percent, inventory up 34.8 percent." |
| 1:50-2:00 | Click **Draft a purchase order for the auto-approve set**; show the download button | "It drafts a purchase order for approval, 71 lines at cost proxy. Public data, stated assumptions, nothing sent." |

## Numbers on this page and where they come from
Check each against the screen before recording (all from `outputs/tables/` or a copilot run; `replenishment_plan.csv` is rebuilt locally by the pipeline; re-run `python src/copilot_demo.py` to refresh `docs/copilot-examples.md`):
* 95.4% / 96.9% fill rate, inventory $ per SKU $34.87 vs $31.79 (not statistically significant: interval -$7.45 to +$0.76, README "Evidence"), 439 vs 288 stockout SKU-weeks, 245 vs 458 overstock SKU-weeks: `simulation_results.csv`.
* 57% no-flag share (86 of 150): `replenishment_plan.csv` (`review_status`).
* 69.7% and 95.8% at 3-week lead time: `sensitivity.csv`.
* 51 stockout-risk SKUs, FOODS_1_006 figures, lead-time-doubles result (96.9 to 96.6, +34.8%), 71-line PO: copilot output in `docs/copilot-examples.md`.

## If something goes wrong on camera
* Copilot answers with the help text: the question did not match a pattern. Use the example buttons.
* A number differs from the script: the data or model was re-run. Trust the screen, fix the narration.
* Say "per SKU" whenever you quote inventory dollars; never call $31.79 the store total (the store total is 150 times that).

## Do not claim
* That the 1.5-point fill-rate gain will hold in any other store or company.
* That the auto-approve share is a measured planner approval rate.
* That the copilot uses an LLM in this recording (no key is set; it is templated from tool output).
