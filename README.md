# Forecast-to-Replenishment Engine with planner copilot

> **Project 1 of the Supply Chain AI Portfolio** (plan started Nov 21, 2026). **Status: Day 0 (scaffold + baseline done, Nov 26 2026).** Sections marked TODO are filled in during the Nov 27-29 sprint. Numbers below come from code in this repo, never typed by hand.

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
Headline results use the language from the portfolio plan. Every X and Y is filled from a file in `outputs/tables/`, or left as TODO until that file exists.

| Item | Type | Result |
|---|---|---|
| Fill rate and average inventory $ vs a days-of-supply spreadsheet policy | Headline | TODO Day 2 (`simulation_results.csv`) |
| Share of orders that are auto-approve candidates under the risk rule | North star (rule-based proxy until testers review after Nov 29) | TODO Day 2 (`replenishment_plan.csv`) |
| LightGBM forecast WAPE vs 4-week moving average (35.3%) | Supporting | TODO Day 1 (`model_metrics.csv`) |
| Copilot answers grounded in tool results | Guardrail | TODO Day 2 (test-set score) |

Result statement to complete on Day 2 (do not fill in ahead of the run):
> On 6 months of held-out Walmart data, the AI policy kept fill rate at X% while cutting average inventory by Y% versus a days-of-supply spreadsheet policy.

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
# After Day 2-3:
# streamlit run app.py
```
Run all commands from the project root.

## Roadmap
The Nov 27-29 sprint gets this project to a **demo-able** state (see `docs/3-day-plan.md`): Day 1 forecasting vs baseline; Day 2 safety stock, simulation, copilot; Day 3 Streamlit, Power BI, README, demo script, case study. Work after Nov 29 (user tests, Projects 2-4, SAP course, hosting) is listed as deferred in that plan.

## Limitations (honest list)
* One store, one category, public 2011-2016 data; no real costs or lead times (assumptions, tested for sensitivity).
* Zero sales may include stockout days that M5 does not reveal, so demand can be under-stated.
* The auto-approve share is a rule, not a measured planner approval rate, until testers use the tool.
* Results show the method, not a guarantee for any specific company.

## Author
Keshav Jolly - M.Eng. Engineering Management, Washington University in St. Louis. TODO: LinkedIn link.
