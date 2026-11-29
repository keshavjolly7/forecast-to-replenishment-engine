# PRD: Forecast-to-Replenishment Engine with planner copilot

**Status:** prototype built on public data (no real users yet). Author: Keshav Jolly. Date: November 2026.

## User
A store or distribution-centre **replenishment planner** who reviews and approves weekly purchase orders for hundreds of items, usually in spreadsheets. Secondary user: the **supply chain manager** who must justify inventory dollars against service level.

## Problem
Planners must decide what to order, how much and why, every week. Today the answer often comes from a days-of-supply rule that treats every item the same and ignores demand uncertainty and supplier lead time. The result is stockouts on some items and overstock on others, and a planner who cannot see why an order is what it is.

## Goals and success metrics
| Metric | Definition | Prototype result (public data, 26-week replay) | Target |
|---|---|---|---|
| Fill rate | sales / demand | 96.9% vs 95.4% spreadsheet | At least the spreadsheet's, at no higher inventory $ per SKU: **met** ($31.79 vs $34.87) |
| Inventory value | avg end-of-week inventory at cost (assumed 70% of shelf price), per SKU | $31.79 vs $34.87 | see above |
| Stockout SKU-weeks | weeks with lost sales | 288 vs 439 | Lower than spreadsheet: **met** |
| Forecast error | WAPE, rolling 1-week-ahead | 33.0% vs 35.3% for the 4-week average | Beat the best simple baseline: **met** |
| Overstock SKU-weeks | weeks of cover above 6 | 458 vs 245 | Track; trade-off accepted for now (worse than spreadsheet) |
| Copilot grounding | answers whose every number appears in tool output | 21 of 21 test questions passed (no-key mode; LLM mode untested with a live model) | 100% of shipped answers (enforced by a check) |
| **North star: planner approval rate** | share of recommended orders a planner approves unchanged | **Not measured.** Rule-based proxy: 86 of 150 SKUs (57.3%) unflagged | Set after 3-5 planner tests |

## Scope (in)
* Weekly forecast per SKU; safety stock, reorder point and order-up-to level; stockout and overstock flags.
* A simulation that compares the policy with a spreadsheet rule and runs lead-time / service-level what-ifs.
* A Streamlit app (results tab and copilot tab); a copilot that lists at-risk items, explains an item, answers what-ifs and drafts a purchase order (CSV and markdown) from tool outputs only.
* A 4-page Power BI report (executive KPIs, item worklist, forecast accuracy, what-if) built from star-schema CSVs and DAX measures, with a build guide.

## Non-goals
* Sending purchase orders or connecting to an ERP; the PO is a draft for a human.
* Real-time inventory, multi-echelon or multi-store optimisation, pack sizes, supplier minimums.
* Letting an AI model compute, or invent, any number.
* Claiming results for any real company; the data are public and costs/lead times are assumptions.

## Requirements and constraints
* All numbers are reproducible from code (`python src/...`); assumptions live in `src/config.py` and `docs/assumptions.md`.
* Inventory dollars are always labelled per SKU or store total.
* The copilot works with no API key; an LLM is optional and user-supplied.

## Risks and open questions
* Results come from one store, one category and one holdout window; do they hold elsewhere?
* Real lead times and costs may change the ranking; what do planners at a real company actually use?
* Would planners trust the rule-based auto-approve flag? Test with real users before claiming any rate.
* Demand lost to stockouts is invisible in the data and may bias forecasts down.
