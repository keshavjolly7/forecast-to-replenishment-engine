# Forecast-to-Replenishment Engine with planner copilot

**The problem every retailer and distributor has:** order too little and shelves run empty (lost sales); order too much and cash sits in stock that may not sell. A common spreadsheet shortcut, "order up to N weeks of supply", treats every item the same and ignores both demand uncertainty and supplier lead time.

**What this project does:** turns a demand forecast into *what to order, how much, and why*, tests that policy against the spreadsheet rule on real held-out data, flags items at risk, and lets a planner ask questions of the results through a copilot that is only allowed to quote numbers the math produced.

**Principle: math decides, AI explains.** Forecasts, safety stock, reorder points and the simulation are computed by code. The copilot calls those tools and never does the math itself; a check rejects any number the tools did not return.

## Headline result (public Walmart M5 data, 150 food items, one store, 26 held-out weeks)
| | Spreadsheet (3 weeks of supply) | Statistical policy |
|---|---:|---:|
| Fill rate | 95.4% | **96.9%** |
| Avg inventory $ **per SKU** (at cost) | $34.87 | **$31.79** |
| Stockout SKU-weeks (of 3,900) | 439 | **288** |
| Overstock SKU-weeks | **245** | 458 |

Forecast error (WAPE): 4-week average 35.3%, LightGBM 33.5%, operational hybrid **33.0%**. If supplier lead time rises to 3 weeks the spreadsheet rule's fill rate falls to 69.7% while the statistical policy holds 95.8%, by holding more stock. The gain is modest, the overstock trade-off is real, and costs and lead times are assumptions: read **Limitations** below and `docs/case-study.md` before quoting any of this.

Inventory dollars are an average **per SKU**; multiply by 150 SKUs for the store total ($4,768.29 vs $5,230.86).

## Start here
| I want to... | Open |
|---|---|
| See the story on one page | `docs/case-study.md` |
| Know what was built and why | `docs/prd.md` |
| Run the app / record the demo | `streamlit run app.py` (KPI cards, charts, worklist, copilot), `docs/demo-script.md` |
| Build the Power BI report | `powerbi/BUILD_GUIDE.md` (the `.pbix` is not included; see below) |
| See the assumptions | `docs/assumptions.md`, `src/config.py` |
| See copilot example answers | `docs/copilot-examples.md` |

## Run it on Windows (PowerShell)
Install Python 3.11 or 3.12 from python.org (tick "Add python.exe to PATH"). From the project folder:
```
py -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
streamlit run app.py                  # opens the app in your browser (Results + Copilot tabs)
python tests/test_copilot.py          # copilot tests, no key needed
python tests/test_powerbi_export.py   # Power BI star-schema checks
```
The processed tables and results are committed, so the app and tests run without downloading anything. To rebuild everything from the raw data (about 325 MB download, a few minutes of model training), see **How to rebuild from raw data** below. Mac/Linux: use `python3 -m venv .venv` and `source .venv/bin/activate`.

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

On this holdout the statistical policy **raised fill rate by 1.5 percentage points** (95.4% → 96.9%) and **cut average inventory value at cost by 8.8%** ($34.87 → $31.79 per SKU on average; multiply by 150 SKUs for the store total). Average units on hand were almost unchanged (+0.8%); the dollar reduction comes from holding less of the higher-priced mix, especially in class A (inventory $ at cost $53.76 vs $67.91, with fill rate 98.0% vs 97.1%). Class C gets a higher fill rate (92.5% vs 89.1%) but holds more stock, and more SKU-weeks trip the overstock flag (weeks of cover > 6). That trade-off is real and is not hidden.

If lead time is 2 or 3 weeks and the spreadsheet rule still targets 3 weeks of cover, fill rate falls to 84.4% and 69.7%. The statistical policy, which scales safety stock with lead time, stays in the mid-90s. Grid: `outputs/tables/sensitivity.csv`.

### Auto-approve share (`outputs/tables/replenishment_plan.csv`)
On the last holdout week, under the rule “auto-approve if there is no stockout-risk or overstock flag,” **86 of 150 SKUs (57.3%)** are auto-approve candidates and 64 need review. This is a **rule-based share**, not a measured rate of planner approvals.

Result statement (from this run):
> On 26 weeks of held-out Walmart data (150 food items, one store), a forecast-based policy with 95% safety stock kept fill rate at 96.9% while cutting average inventory value (at a 70% cost-to-price assumption) by 8.8% versus a 3-week days-of-supply spreadsheet rule, which filled 95.4%.

## Planner copilot
**Principle: math decides, AI explains.** The copilot never calculates. It calls five Python tools (`src/copilot/tools.py`) over the tables this project already produced and may only quote numbers those tools return.

| Tool | What it returns |
|---|---|
| `list_at_risk_items(flag)` | SKUs flagged `stockout_risk`, `overstock`, `slow_mover`, `needs_review` or `auto_approve`, most urgent first |
| `explain_item(sku)` | forecast, safety stock, reorder point, on-hand, recommended order, and why the SKU is (or is not) flagged |
| `what_if(lead_time, service_level)` | re-runs this project's own 26-week simulation (`src/simulate.py`) with new assumptions and compares the statistical policy with the 3-week spreadsheet rule |
| `draft_purchase_order(skus or "auto-approve")` | PO table (SKU, qty rounded up to whole units, unit-cost proxy, extended cost, reason) saved as CSV + markdown in `outputs/copilot/`; a draft, never sent anywhere |
| `headline_results()` | fill rate, inventory dollars, forecast error, auto-approve share |

**Two modes**
* **No-key mode (default).** A deterministic router picks the tool and a template writes the answer from the tool output. Works offline; this is what the demo uses unless you add a key.
* **LLM mode (optional, your own key).** A language model chooses tools (tool calling) and explains the results in its own words. Supports any OpenAI-compatible API (`COPILOT_PROVIDER=openai`, the default) and Anthropic (`COPILOT_PROVIDER=anthropic`). Uses only the standard library, so there is nothing extra to install. Only variables named `COPILOT_*` are read; keys from other tools on your machine are never touched.

**Number-grounding check (`src/copilot/grounding.py`).** Every number in an answer must also appear in the output of a tool called for that answer. Integers must match exactly; decimals must match a tool value rounded to the same precision. In LLM mode, an answer that fails gets one rewrite request, then the app shows the deterministic answer and says why. Limits: numbers spelled out as words are not checked, and the check proves no number was invented or computed outside the tools, not that the wording around it is perfect.

**Set your key on Windows (PowerShell).** Do not paste a key into chat, code or git.
```
# this PowerShell window only
$env:COPILOT_API_KEY = "paste-your-key-here"
$env:COPILOT_MODEL   = "a-model-name-your-provider-offers"
$env:COPILOT_PROVIDER = "openai"      # or "anthropic"
# optional: $env:COPILOT_BASE_URL = "https://your-openai-compatible-endpoint/v1"
streamlit run app.py
```
To keep it across sessions, either use `setx COPILOT_API_KEY "..."` (then open a new PowerShell) or create a file named `.env` in the project root with lines like `COPILOT_API_KEY=...` and `COPILOT_MODEL=...` (`.env` is git-ignored). Provider usage may cost money; set a spending limit with your provider first.

**Tests (`tests/test_copilot.py`, run `python tests/test_copilot.py`).** 21 planner questions run in no-key mode must call the expected tool(s), pass the grounding check, and match a fact recomputed directly from the CSV tables. Further tests check that the grounding checker catches invented numbers, and that the LLM tool-calling loop (OpenAI-style and Anthropic-style) works against a local mock server, including repair, fallback and key handling. The mock tests exercise our code, not a real model; a live-LLM test runs only if a key is set. Latest results: `outputs/tables/copilot_test_results.csv`; real example answers: `docs/copilot-examples.md`.


## How to rebuild from raw data
Run from the project root with the virtual environment active:
```
python src/download_data.py           # ~325 MB, once
python src/check_setup.py             # confirms everything loads
python src/prepare_data.py            # build the 150-SKU weekly tables
python src/profile_data.py            # data profile
python src/baseline.py                # baseline forecasts + metrics
python src/export_csv.py              # CSV copies of the processed tables
python src/features.py                # lag / price / calendar features
python src/train_lgbm.py              # rolling LightGBM + hybrid rule (a few minutes)
python src/simulate.py                # safety stock, orders, 26-week simulation, sensitivity
python src/export_interfaces.py       # files for later freight / exceptions projects
python src/powerbi_export.py          # star-schema CSVs + expected values for Power BI
python src/key_visuals.py             # four preview charts in outputs/figures/
python src/copilot_demo.py            # refreshes docs/copilot-examples.md and sample PO files
```

## Power BI pack (`powerbi/`)
* `data/` nine star-schema CSVs: dimensions `dim_sku`, `dim_abc`, `dim_calendar`, `dim_policy`, `dim_method`; facts `fact_forecast` (SKU x week x method), `fact_sim_weekly` (SKU x week x policy), `fact_replenishment_plan` (SKU, last week), `fact_sensitivity` (policy x lead time x service level).
* `measures.dax` 46 measures (fill rate, inventory $ per SKU and total, stockout weeks, auto-approve share, WAPE, and more).
* `BUILD_GUIDE.md` step-by-step for four pages: Executive KPIs, Item worklist, Forecast accuracy, What-if sensitivity.
* `expected_values.csv` the same KPIs computed in pandas, to check your measures against.
* **Not included:** the `.pbix` report itself. Power BI Desktop is Windows-only and was not available where this was prepared, so the DAX measures have not been run inside Power BI. The preview charts `outputs/figures/04_exec_kpis.png`, `05_item_worklist.png`, `06_forecast_accuracy.png` and `07_whatif_sensitivity.png` show what each page should say.

## Project structure
```
data/raw/               original M5 files (git-ignored; run src/download_data.py)
data/processed/         tidy tables built by the scripts (small, committed)
src/                    readable, commented Python (one script per pipeline step)
src/copilot/            planner copilot: tools, grounding check, optional LLM layer
tests/                  copilot and Power BI export tests
app.py                  Streamlit app: Results (KPI cards, charts, worklist) + Copilot
.streamlit/             app theme (config.toml)
outputs/tables/         metrics and result tables
outputs/figures/        charts (01-03 data profile, 04-07 Power BI page previews)
outputs/copilot/        sample draft purchase orders (CSV + markdown)
outputs/interfaces/     files a later freight / exceptions project could read
powerbi/                star-schema CSVs, DAX measures, build guide
docs/                   case study, PRD, demo script, assumptions, copilot examples, notes
notebooks/              optional exploration (empty)
```
`docs/lessons/01-the-problem-and-the-data.md` is an unfinished draft; `docs/3-day-plan.md` and `docs/shared-data-model.md` are earlier planning notes (the deadline was dropped).

## Limitations (honest list)
* One store, one category, public 2011-2016 data; no real costs, lead times or stock levels (assumptions, with a lead-time and service-level sensitivity). The spreadsheet baseline is a common rule, tested only at 3 weeks of cover.
* The fill-rate gain is 1.5 points on one 26-week window; no confidence interval was computed. The overstock count is higher under the statistical policy, especially for slow items, where LightGBM also forecasts worse than the 4-week average.
* Zero sales may include stockout days that M5 does not reveal, so demand can be under-stated.
* The auto-approve share is a rule, not a measured planner approval rate, until real planners use the tool.
* The final-week plan is a replay of held-out data; order quantities are continuous (no pack sizes).
* The copilot has been tested only in no-key mode and against local mock servers, not a live LLM. The number check proves no number was invented, not that the wording is perfect.
* The Power BI report was not built or opened by me; only its data, measures and guide are provided and tested as described above.
* Results show the method, not a guarantee for any specific company.

## Licence and data note
* **Code:** MIT licence (`LICENSE`). Change it before publishing if you prefer another.
* **Data:** the M5 Forecasting (Walmart) competition data is governed by the Kaggle competition rules (research / non-commercial use, limits on redistribution). The raw files are not committed. Small derived tables for a 150-SKU subset (`data/processed/`, `outputs/`, `powerbi/data/`) are committed as a judgement call; re-read the rules (link in `data/README.md`) before making the repository public, and if in doubt git-ignore those folders and let people regenerate them.
* **No private data:** nothing here comes from any employer or company; costs and lead times are assumptions stated in `docs/assumptions.md`.

## Author
Keshav Jolly - M.Eng. Engineering Management, Washington University in St. Louis. Background in replenishment planning for a distribution business (Excel and VBA), which is the workflow this project rebuilds on public data. TODO: add LinkedIn link.
