# Forecast-to-Replenishment Engine with planner copilot

![tests](https://github.com/keshavjolly7/forecast-to-replenishment-engine/actions/workflows/tests.yml/badge.svg)

**Business outcome.** A weekly replenishment policy that sizes safety stock per item holds about the same fill rate as a fair spreadsheet rule, with substantially less inventory. Against the original fixed 3-weeks-of-cover rule the fill-rate gap looks large at long lead times, because that rule does not cover lead time.

**[Open the live demo](https://replenishment-engine.streamlit.app/)**. Nothing to install. The free host may take about a minute to wake.

Public Walmart M5 data, store CA_1, 150 food SKUs, 26 held-out weeks (21 Nov 2015 – 20 May 2016). Default assumptions: lead time 1 week, weekly review, 95% service level, unit cost = 70% of shelf price. Inventory dollars are an **average per SKU**. Details: `docs/assumptions.md`.

## Quickstart
Python 3.12 or 3.13. From the project root:

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/download_data.py        # or put the three M5 files in data/raw/ (data/README.md)
python src/run_all.py
python src/backing_stats.py
python -m pytest -q
streamlit run app.py
```

M5 data is not in this repo (Kaggle rules). GitHub Actions therefore runs **31 tests and skips 8**. With the data built locally the full suite is **137 passed, 1 skipped** (live-model test needs a key). Command: `python -m pytest -q`.

## Key results
Every number below has n, a 95% interval, a paired test, a reproduce command, and a source file in `docs/evidence.md` and `outputs/tables/backing_stats.csv`. Reproduce with `python src/simulate.py` then `python src/backing_stats.py`.

**Fair baseline (the comparison to quote).** Adaptive spreadsheet cover = lead time + review + 2-week buffer. The buffer is the smallest candidate whose fill rate on the 26 calibration weeks (n = 150 SKUs × 26 weeks) is at least 95%: 97.0% (95.2 to 98.2). File: `outputs/tables/dos_adaptive_tune.csv`.

| Holdout, n = 150 SKUs | Adaptive spreadsheet | Statistical policy | Difference, policy minus adaptive (95% interval), p |
|---|---|---|---|
| Fill rate, lead time 1 week | 97.5% | 96.9% | −0.6 points (−1.6 to +0.6), p = 0.33, **not significant** |
| Inventory $ per SKU, lead time 1 week | $63.71 | $31.79 | **−$31.92 (−$44.81 to −$21.49), p < 0.0001** |
| Fill rate, lead time 3 weeks | 95.3% | 95.8% | +0.5 points (−0.9 to +2.3), p = 0.56, **not significant** |
| Inventory $ per SKU, lead time 3 weeks | $77.77 | $55.15 | **−$22.62 (−$34.56 to −$12.47), p < 0.0001** |

**Original fixed 3-week spreadsheet (kept for transparency).** Cover stays at 3 weeks when lead time is 3 and review is 1 (protection period 4), so this rule cannot cover lead time. At lead time 1: fill rate 96.9% vs 95.4% (+1.5 points, +0.1 to +3.4, p = 0.021); inventory $31.79 vs $34.87 (−$3.08, −$7.45 to +$0.76, p = 0.15, **not significant**). At lead time 3: fill rate 95.8% vs 69.7% (+26.1 points, +24.9 to +27.6, p < 0.0001), paid for with more inventory ($55.15 vs $14.30). Do not quote the 3-week fill-rate gap as the policy’s value.

**Forecast.** Hybrid WAPE 33.0% vs 4-week moving average 35.3% (−2.3 points, −4.4 to −0.1, p = 0.045, borderline). n = 150 SKUs.

**Weekly exception triage, not a smarter stockout predictor.** At matched flag count the reorder-point flag is not better than a naive threshold (precision 58.5% vs 65.9%, −7.3 points, −14.5 to −0.9, p = 0.027). The useful output is a guarded Monday worklist, a full PO draft, and a checked brief. `python -m src.agent.replay --llm-weeks none`.

**Copilot.** No-key mode: 22/22 scripted questions. Live run 9 (`gemini-3.5-flash-lite`, 29 questions I wrote): first-try number check 27/29 (78.0 to 98.1). The model never sets order quantities.

## Limitations and what I’d do in production
* One store, one category, one 26-week window of 2011–2016 public data. Costs, lead times, and starting stock are assumptions. M5 records sales, not demand.
* Safety stock uses a normal approximation on forecast-error std. In production I would use empirical or Poisson quantiles for intermittent SKUs, and put lead-time variance into safety stock (`σ_dmd × √(L+R)` is not enough when L itself varies).
* The adaptive buffer is one number for every SKU. A production rule would still be days-of-supply by class, with pack sizes and MOQs.
* Overstock flags rise under the statistical policy vs the original rule at lead time 1: 458 vs 245 SKU-weeks (n = 3,900; difference +5.5 points, +3.6 to +7.6). The worklist has not been tested with real planners.
* Full limitations, evidence tables, and “what I would do next”: `docs/evidence.md`, `docs/case-study.md`.

## What this repo contains
Forecast → safety stock / reorder point / order-up-to → 26-week replay → Streamlit app and Power BI report → copilot that may only quote tool numbers → weekly exception-triage draft (never sent). Principle: **math decides, AI explains.**

Power BI `.pbix` is not committed (it embeds M5-derived tables). Rebuild with `powerbi/BUILD_GUIDE.md`. Code is MIT; the M5 data is not.

## Author
**Keshav Jolly** · [LinkedIn](https://www.linkedin.com/in/keshavjolly-builds-one/) · [GitHub](https://github.com/keshavjolly7)
