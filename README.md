# Forecast-to-Replenishment Engine with planner copilot

> **Status: forecast + inventory policy built (26 Nov 2026).** Numbers below come from code in this repo, never typed by hand. Lesson 1 is a draft only; teaching notes come later.

**One-line pitch:** a replenishment engine that turns a demand forecast into *what to order, how much, and why*, compares the policy with a days-of-supply spreadsheet, flags stockout and overstock risk, and uses an AI copilot only to explain tool results and draft the PO.

**Principle: math decides, AI explains.** Forecasts, safety stock, reorder points and simulation are computed by code. The copilot calls tools (`get_forecast`, `explain_order`, `run_simulation`) and never does the math itself. This matches how Lyric, Kinaxis and Blue Yonder describe their own products.

This is the flagship of four connected projects (a small Decision Mesh). This repo already defines the files Project 2 (freight planner) and Project 4 (exceptions agent) will read: see `docs/shared-data-model.md`. Projects 2-4 are not in the Nov 27-29 sprint.

## Why this project
Planners often forecast in one file and turn it into orders in another; fast movers run out while slow movers pile up. I ran replenishment for a distribution business (Jolly Enterprises, Delhi) using Excel and VBA. This project rebuilds that workflow on public Walmart data so the method, code and results are open to inspect. (It does not claim any result from my earlier employers; those are on my resume.) It is the same forecast-to-supply hand-off e.l.f. Beauty automated on Lyric.

**Target user:** a store or DC replenishment planner whose job is "tell me what to order, how much, and why."

## Data
* **M5 Forecasting (Walmart)**, daily unit sales + weekly prices + calendar, Jan 2011 - Jun 2016. Original: https://www.kaggle.com/competitions/m5-forecasting-accuracy ; downloaded from public mirror https://huggingface.co/datasets/kashif/M5 (no login). Details and licence note: `data/README.md`.
* **Scope (MVP cut):** store `CA_1`, category `FOODS`, **150 SKUs** chosen by a fixed rule (`src/prepare_data.py`): carried all of the last 52 weeks, ranked by pre-holdout volume, evenly spaced picks so fast, medium and slow movers are all represented (50 A / 50 B / 50 C).
* **Weekly planning grain** (Walmart weeks, Saturday-Friday), 277 full weeks, 2011-01-29 to 2016-05-20.
* **Not in M5:** costs, lead times, stock on hand. These are labelled assumptions: `docs/assumptions.md`.

### Data profile (from `outputs/tables/data_profile.csv`)
| Metric | Value |
|---|---|
| SKUs / weeks / SKU-weeks | 150 / 277 / 41,550 |
| Total units (all history) | 673,421 |
| Zero-sales share of SKU-days (all history) | 57.8% (includes days before an item launched) |
| Zero-sales share of SKU-weeks (weeks the item was priced) | 17.3% |
| Zero-sales share of SKU-weeks in holdout | 12.7% |
| SKUs with more than 50% zero days | 95 of 150 |
| Top 20% of SKUs' share of units | 72.2% |
| Median shelf price | $2.83 (range $0.20-$9.97) |

## Baseline forecast results (26-week holdout, 2015-11-21 to 2016-05-20, rolling 1-week-ahead, 3,900 SKU-weeks)
From `outputs/tables/baseline_metrics.csv`. WAPE = total absolute error / total actual units (lower is better).

| Method | MAE (units/SKU-week) | WAPE | Bias |
|---|---|---|---|
| Naive: last week | 5.51 | 37.3% | -0.5% |
| **Moving average, 4 weeks** | **5.21** | **35.3%** | -0.9% |
| Moving average, 13 weeks | 6.09 | 41.2% | -1.2% |
| Seasonal naive (same week last year) | 9.54 | 64.5% | +1.7% |

Best baseline to beat: **4-week moving average, WAPE 35.3%**. Weekly SKU-level grocery demand at a single store is noisy (many slow, intermittent items), so high WAPE is expected; for the 4-week MA, WAPE is lower for fast movers (class A: 31.3%) than slow ones (class C: 52.4%).

## Results
Every figure below is from a file in `outputs/tables/`. The 26-week holdout is 21 Nov 2015 – 20 May 2016 (3,900 SKU-weeks, 57,641 units of demand). Order quantities are left continuous (not rounded to packs).

### Forecast error (`outputs/tables/model_metrics.csv`)
Rolling 1-week-ahead, same window as the baseline. Lower WAPE is better.

| Method | MAE (units/SKU-week) | WAPE | Bias |
|---|---:|---:|---:|
| **Operational hybrid** (LightGBM on A/B, 4-week MA on C) | **4.88** | **33.0%** | −0.7% |
| LightGBM only | 4.95 | 33.5% | +0.7% |
| 4-week moving average | 5.21 | 35.3% | −0.9% |

LightGBM alone beats the 4-week average overall (**33.5% vs 35.3% WAPE**, a 1.8 point gain) and on class A (28.4% vs 31.3%) and B (40.6% vs 41.7%). **It loses on class C** (57.9% vs 52.4%) and over-forecasts those slow items (bias +11.9%). That pattern already showed up on the 26 weeks *before* the holdout, so the operational rule — LightGBM for A/B, 4-week average for C — was locked on the calibration window, then scored on the holdout. The hybrid’s holdout WAPE is **33.0%**.

### Inventory policy vs a days-of-supply spreadsheet (`outputs/tables/simulation_results.csv`)
Default assumptions: lead time 1 week, weekly review, 95% service level, unit cost = 70% of shelf price, spreadsheet rule = order up to 3 weeks of the 4-week average. Full list: `docs/assumptions.md`.

| Policy | Fill rate | Lost units | Avg inventory (units) | Avg inventory $ (at cost) | Avg inventory $ (shelf price) | Stockout SKU-weeks | Overstock SKU-weeks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Days-of-supply (3 weeks of 4-week MA) | 95.4% | 2,671 | 20.02 | $34.87 | $49.82 | 439 (11.3%) | 245 |
| Statistical (forecast + 95% safety stock) | **96.9%** | **1,795** | 20.19 | **$31.79** | **$45.41** | **288 (7.4%)** | 458 |

On this holdout the statistical policy **raised fill rate by 1.5 percentage points** (95.4% → 96.9%) and **cut average inventory value at cost by 8.8%** ($34.87 → $31.79). Average units on hand were almost unchanged (+0.8%); the dollar reduction comes from holding less of the higher-priced mix, especially in class A (inventory $ at cost $53.76 vs $67.91, with fill rate 98.0% vs 97.1%). Class C gets a higher fill rate (92.5% vs 89.1%) but holds more stock, and more SKU-weeks trip the overstock flag (weeks of cover > 6). That trade-off is real and is not hidden.

If lead time is 2 or 3 weeks and the spreadsheet rule still targets 3 weeks of cover, fill rate falls to 84.4% and 69.7%. The statistical policy, which scales safety stock with lead time, stays in the mid-90s. Grid: `outputs/tables/sensitivity.csv`.

### Auto-approve share (`outputs/tables/replenishment_plan.csv`)
On the last holdout week, under the rule “auto-approve if there is no stockout-risk or overstock flag,” **86 of 150 SKUs (57.3%)** are auto-approve candidates and 64 need review. This is a **rule-based share**, not a measured rate of planner approvals.

The planner copilot (explain-an-order / what-if) is not built yet.

Result statement (from this run):
> On 26 weeks of held-out Walmart data (150 food items, one store), a forecast-based policy with 95% safety stock kept fill rate at 96.9% while cutting average inventory value (at a 70% cost-to-price assumption) by 8.8% versus a 3-week days-of-supply spreadsheet rule, which filled 95.4%.

## Project structure
```
data/raw/               original M5 files (git-ignored; run src/download_data.py)
data/processed/         tidy tables built by the scripts (small, committed)
src/                    readable, commented Python
app.py                  Streamlit demo (wired on Day 2-3)
notebooks/              optional exploration
outputs/tables/         metrics and result tables (also feed Power BI)
outputs/figures/        charts
outputs/interfaces/     files for Projects 2 and 4 (populated Day 2)
powerbi/                Power BI file + screenshots (Day 3)
docs/                   3-day plan, assumptions, shared data model, case study, demo script, PRD
```

## How to run
```
python -m venv .venv
.venv\Scripts\Activate.ps1            # Windows PowerShell   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python src/download_data.py           # ~325 MB, once
python src/check_setup.py             # confirms everything loads
python src/prepare_data.py            # build 150-SKU weekly tables
python src/profile_data.py            # data profile
python src/baseline.py                # baseline forecasts + metrics
python src/export_csv.py              # CSVs for Excel / Power BI
python src/features.py                # lag / price / calendar features
python src/train_lgbm.py              # rolling LightGBM + hybrid rule (a few minutes)
python src/simulate.py                # safety stock, orders, 26-week simulation, sensitivity
python src/export_interfaces.py       # files for later freight / exceptions projects
streamlit run app.py                  # local demo of the numbers we have so far
```
Run all commands from the project root.

## Roadmap
Forecasting and the inventory simulation are in place. Still to build: the planner copilot, a finished Streamlit/Power BI demo, and the case study. The 3-day deadline was dropped; see `docs/3-day-plan.md`.

## Limitations (honest list)
* One store, one category, public 2011-2016 data; no real costs or lead times (assumptions, tested for sensitivity).
* Zero sales may include stockout days that M5 does not reveal, so demand can be under-stated.
* The auto-approve share is a rule, not a measured planner approval rate, until testers use the tool.
* Results show the method, not a guarantee for any specific company.

## Author
Keshav Jolly - M.Eng. Engineering Management, Washington University in St. Louis. TODO: LinkedIn link.
