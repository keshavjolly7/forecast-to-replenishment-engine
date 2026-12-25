# PRD: Forecast-to-Replenishment Engine with planner copilot

**Status:** prototype built on public data (no real users yet). Author: Keshav Jolly. Date: November 2026; evidence updated December 2026.

## User
A store or distribution-centre **replenishment planner** who reviews and approves weekly purchase orders for hundreds of items, usually in spreadsheets. Secondary user: the **supply chain manager** who must justify inventory dollars against service level.

## Problem
Planners must decide what to order, how much and why, every week. A days-of-supply rule that ignores demand uncertainty can work if its cover grows with lead time. A **fixed** cover that does not grow with lead time cannot. The planner also needs to see why an order is what it is.

## Goals and success metrics
| Metric | Definition | Prototype result (public data, 26-week replay) | Target |
|---|---|---|---|
| Fill rate vs fair adaptive spreadsheet | sales / demand | 96.9% vs 97.5% at lead time 1 (difference −0.6 points, interval −1.6 to +0.6, p = 0.33, not significant) | At least the fair spreadsheet's fill rate: **not shown** |
| Inventory value vs fair adaptive spreadsheet | avg end-of-week inventory at cost, per SKU | $31.79 vs $63.71 (difference −$31.92, interval −$44.81 to −$21.49, p < 0.0001) | Lower inventory at similar fill rate: **met on this replay** |
| Fill rate vs original 3-week rule | sales / demand | 96.9% vs 95.4% (+1.5 points, +0.1 to +3.4, p = 0.021) | Reported only with the unfair-baseline caveat |
| Inventory vs original 3-week rule | avg $ per SKU | $31.79 vs $34.87 (−$3.08, −$7.45 to +$0.76, p = 0.15, not significant) | Do not claim lower inventory vs this rule |
| Forecast error | WAPE, rolling 1-week-ahead | 33.0% vs 35.3% for the 4-week average (−2.3 points, p = 0.045, borderline) | Beat the best simple baseline: **modest, borderline** |
| Copilot grounding | answers whose every number appears in tool output | 22 of 22 no-key questions; live run 9 first-try check 27/29 | 100% of shipped answers (enforced by a check) |
| **North star: planner approval rate** | share of recommended orders a planner approves unchanged | **Not measured.** Rule-based proxy: 86 of 150 SKUs (57.3%) unflagged | Set after 3-5 planner tests |

## Scope (in)
* Weekly forecast per SKU; safety stock, reorder point and order-up-to level; stockout and overstock flags.
* A simulation that compares the policy with both the original fixed spreadsheet rule and a fair adaptive spreadsheet, plus lead-time / service-level what-ifs.
* A Streamlit app; a copilot that lists at-risk items, explains an item, answers what-ifs and drafts a purchase order from tool outputs only.
* Weekly exception triage: stock check, flags, PO draft, brief. Output is never sent.
* A 4-page Power BI report built from star-schema CSVs and DAX measures, with a build guide.

## Non-goals
* Sending purchase orders or connecting to an ERP; the PO is a draft for a human.
* Real-time inventory, multi-echelon or multi-store optimisation, pack sizes, supplier minimums.
* Letting an AI model compute, or invent, any number.
* Claiming results for any real company; the data are public and costs/lead times are assumptions.
* Claiming the weekly routine is a better stockout predictor than a naive threshold.

## Requirements and constraints
* All numbers are reproducible from code (`python src/...`); assumptions live in `src/config.py` and `docs/assumptions.md`.
* Inventory dollars are always labelled per SKU or store total.
* The copilot works with no API key; an LLM is optional and user-supplied.
* Every reported number has n, an interval or test, a reproduce command, and a source file (`docs/evidence.md`).

## Risks and open questions
* Results come from one store, one category and one holdout window; do they hold elsewhere?
* Real lead times and costs may change the ranking; what do planners at a real company actually use?
* Would planners trust the rule-based auto-approve flag? Test with real users before claiming any rate.
* Demand lost to stockouts is invisible in the data and may bias forecasts down.
