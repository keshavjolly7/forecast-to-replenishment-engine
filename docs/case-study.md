# Case study: ordering the right amount, with reasons

*Forecast-to-Replenishment Engine · public Walmart M5 data · every number below comes from code in this repo (`outputs/tables/`). Author: Keshav Jolly.*

## The problem
Replenishment planners must decide, for every item every week, how much to order. Order too little and the shelf is empty (lost sales); order too much and cash is tied up in stock that may not sell. A common spreadsheet shortcut is "days of supply": order up to N weeks of recent average demand. A **fixed** N that does not grow with lead time is an unfair baseline once lead time plus review exceeds N. A fair spreadsheet comparison lets cover grow with lead time.

## Approach
1. **Data:** M5 (Walmart) weekly unit sales for 150 food items in one California store, 277 weeks; the last 26 weeks (21 Nov 2015 - 20 May 2016) are held out and never used for training or tuning.
2. **Forecast:** baselines first (naive, moving averages, seasonal), then LightGBM. Forecasts are rolling one week ahead with no leakage. Because LightGBM lost to the 4-week average on slow items, the operational forecast uses LightGBM for fast and medium items and the 4-week average for slow ones. That rule was fixed on the 26 weeks *before* the holdout.
3. **Inventory policy:** safety stock = z × forecast-error spread × square root of (lead time + review period); reorder point and order-up-to level follow from it. Costs, lead time and service level are labelled assumptions (`docs/assumptions.md`).
4. **Test:** replay the 26 held-out weeks with actual demand. Compare the statistical policy with (a) the original fixed 3-weeks-of-supply rule and (b) a fair adaptive spreadsheet whose cover = lead time + review + a buffer. The buffer is the smallest candidate whose fill rate on the 26 calibration weeks is at least 95% (chosen value: 2 weeks). Sensitivity runs vary lead time (1-3 weeks) and service level (90/95/98%).
5. **Planner copilot:** an assistant that calls the tools above (at-risk list, explain an item, what-if, draft purchase order). It never calculates; a number check blocks any answer containing a number the tools did not return (it checks numbers, not reasoning). No-key mode: 22 of 22 scripted questions passed. Live LLM mode was measured on 29 questions (`eval/results/run_9/`): first-try number check 27/29 (Wilson 95% interval 78.0 to 98.1).
6. **Weekly exception triage:** a guarded Monday routine that flags SKUs below the reorder point, drafts one PO for the full flagged set, and writes a one-page brief. It is not a better stockout predictor than a naive threshold at matched flag count (precision 58.5% vs 65.9%).
7. **Reporting:** a Streamlit app and a 4-page Power BI report, both reading the same result tables.

## Results (default assumptions: lead time 1 week, 95% service level, unit cost = 70% of shelf price)
Holdout n = 150 SKUs × 26 weeks = 3,900 SKU-weeks. Intervals and tests: `docs/evidence.md`, `outputs/tables/backing_stats.csv`. Reproduce: `python src/simulate.py` then `python src/backing_stats.py`.

### Fair adaptive spreadsheet (cover = lead time + review + 2)
| | Adaptive spreadsheet | Statistical policy |
|---|---:|---:|
| Fill rate, lead time 1 week | 97.5% | 96.9% |
| Avg inventory $ per SKU, lead time 1 week | $63.71 | **$31.79** |
| Fill rate, lead time 3 weeks | 95.3% | 95.8% |
| Avg inventory $ per SKU, lead time 3 weeks | $77.77 | **$55.15** |

*How sure:* at lead time 1 the fill-rate difference is −0.6 points (95% interval −1.6 to +0.6, paired p = 0.33, not significant). Inventory is $31.92 lower per SKU (−$44.81 to −$21.49, p < 0.0001). At lead time 3 the fill-rate difference is +0.5 points (−0.9 to +2.3, p = 0.56, not significant) and inventory is $22.62 lower (−$34.56 to −$12.47, p < 0.0001). Against a spreadsheet that can cover lead time, the measured value is lower inventory at a similar fill rate.

### Original fixed 3-week spreadsheet (kept for transparency)
| | Spreadsheet (3 weeks of supply) | Statistical policy |
|---|---:|---:|
| Fill rate | 95.4% | **96.9%** |
| Lost sales (units, of 57,641 demanded) | 2,671 | **1,795** |
| Avg inventory $ per SKU (at cost) | $34.87 | $31.79 |
| Stockout SKU-weeks (of 3,900) | 439 | **288** |
| Overstock SKU-weeks | **245** | 458 |

*How sure:* the fill-rate gain of 1.5 points is statistically significant but small (95% interval +0.1 to +3.4, paired p = 0.021). The inventory difference is **not** (−$3.08 per SKU, interval −$7.45 to +$0.76, p = 0.15). At a 3-week lead time this fixed rule fills 69.7% because cover stays at 3 weeks while the protection period is 4; that 26.1-point gap is **not** the fair comparison.

* **Forecast error (WAPE):** 4-week average 35.3%, LightGBM 33.5%, operational hybrid 33.0% (−2.3 points vs the moving average, interval −4.4 to −0.1, p = 0.045, borderline).
* **Auto-approve candidates:** 86 of 150 SKUs (57.3%) in the final week have no stockout or overstock flag. This is a rule-based share, not a measured approval rate.

## Trade-offs and limitations
* **Against the fair baseline, fill rate is not higher.** The statistical policy holds less stock; the adaptive spreadsheet buys fill rate with inventory.
* **Overstock rises** vs the original 3-week rule (458 vs 245 SKU-weeks), most visibly on slow items.
* **One store, one category, one 26-week window.** Intervals are in `docs/evidence.md`. This is evidence on this replay, not a promise for any company.
* **M5 has no costs, lead times or stock levels.** Cost = 70% of shelf price; starting stock is simulated. Inventory dollars are per SKU unless stated.
* **Zero sales may include days the item was out of stock**, so demand may be understated. LightGBM is worse than the 4-week average on slow items (class C WAPE 57.9% vs 52.4%).
* **Safety stock uses a normal approximation.** Intermittent SKUs would be better served by empirical or Poisson quantiles; lead-time variance is not in the safety-stock formula.
* **The copilot was tested with a live LLM** on 29 self-written questions (run 9). That is a smoke test, not a benchmark. The number check proves no number was invented, not that the wording is perfect.

## What I would do next
1. Put the worklist in front of 3-5 real planners and measure how many orders they approve unchanged.
2. Replace assumed costs and lead times with real ones; choose the service level from the cost of a lost sale versus holding cost.
3. Add pack sizes and minimum order quantities; use empirical/Poisson safety stock for intermittent SKUs and include lead-time variance.
4. Handle demand lost to stockouts, extend to multiple stores, and add probabilistic forecasts.
5. Test the copilot on questions written by real planners, and add a check that it corrects a wrong premise in the question.
