# Evidence: how sure am I about each number?

Every number below carries its sample size (n), a 95% interval, and, where two methods are compared on the same items, a paired test. Produced by `python src/backing_stats.py` (seed fixed) into `outputs/tables/backing_stats.csv`. `tests/test_backing_stats.py` checks that the table equals the source files.

Reproduce the simulations with `python src/simulate.py` (needs the M5 files and the earlier pipeline steps; `python src/run_all.py` rebuilds everything). Then `python src/backing_stats.py`.

**Methods.** Rates that are a count out of n get a Wilson 95% interval. Fill rate, inventory dollars, forecast error, AUC and every difference get a bootstrap interval: re-draw the 150 SKUs with replacement 5,000 times (2,000 for the exception-triage comparison), keep each SKU's weeks together, and recompute. Paired tests: sign-flip permutation over the 150 SKUs, exact McNemar where the same SKU-week is caught / not caught, and the bootstrap p-value (twice the smaller tail). SKU-weeks are not independent, so SKU-level bootstrap intervals are the ones to trust.

## Fair adaptive spreadsheet vs statistical policy
Cover = lead time + review + buffer. Buffer chosen on the 26 calibration weeks **before** the holdout: smallest candidate in {0, 1, 2, 3} whose calibration fill rate is at least 95%. Chosen buffer: **2 weeks**. File: `outputs/tables/dos_adaptive_tune.csv`. Holdout results: `outputs/tables/simulation_adaptive.csv`.

### Calibration fill rate by buffer (n = 150 SKUs × 26 weeks = 3,900 SKU-weeks)
| Buffer | Cover at L=1 | Fill rate (95% interval) | Meets 95% target? | Row id |
|---|---:|---|---|---|
| 0 weeks | 2 | 83.7% (80.7 to 85.9) | no | `fill_adaptive_cal_buf0` |
| 1 week | 3 | 94.2% (92.0 to 95.8) | no | `fill_adaptive_cal_buf1` |
| **2 weeks (chosen)** | **4** | **97.0% (95.2 to 98.2)** | **yes** | `fill_adaptive_cal_chosen` |
| 3 weeks | 5 | 97.9% (96.2 to 99.1) | yes | `fill_adaptive_cal_buf3` |

### Holdout comparison (n = 150 SKUs × 26 weeks)
| Result | Adaptive spreadsheet | Statistical policy | Difference, policy minus adaptive (95% interval) | Paired test, p | Row ids |
|---|---|---|---|---|---|
| Fill rate, lead time 1 wk, cover 4 | 97.5% (96.2 to 98.5) | 96.9% (96.0 to 97.6) | −0.6 points (−1.6 to +0.6) | 0.33, **not significant** | `fill_adaptive_L1`, `fill_diff_adaptive_L1` |
| Avg inventory $ per SKU, lead time 1 wk | $63.71 | $31.79 | **−$31.92 (−$44.81 to −$21.49)** | < 0.0001 | `inv_diff_adaptive_L1` |
| Stockout SKU-weeks, lead time 1 wk (n = 3,900) | 166 | 288 | +3.1 points (+1.8 to +4.5) | bootstrap excludes 0 | `stockout_*_adaptive_L1` |
| Fill rate, lead time 2 wk, cover 5 | 96.4% (94.4 to 97.8) | 96.6% (`sensitivity.csv`; paired test is the difference) | +0.2 points (−1.0 to +1.8) | 0.77, **not significant** | `fill_*_adaptive_L2` |
| Avg inventory $ per SKU, lead time 2 wk | $69.89 | $42.85 | **−$27.03 (−$39.69 to −$17.04)** | < 0.0001 | `inv_diff_adaptive_L2` |
| Fill rate, lead time 3 wk, cover 6 | 95.3% (93.0 to 97.0) | 95.8% (94.3 to 96.9) | +0.5 points (−0.9 to +2.3) | 0.56, **not significant** | `fill_*_adaptive_L3` |
| Avg inventory $ per SKU, lead time 3 wk | $77.77 | $55.15 | **−$22.62 (−$34.56 to −$12.47)** | < 0.0001 | `inv_diff_adaptive_L3` |

Plain reading: against a spreadsheet rule that can cover lead time, the statistical policy does **not** show a fill-rate win. It holds substantially less inventory at a similar fill rate.

## Original fixed 3-week spreadsheet vs statistical policy
The original rule orders up to 3 weeks of the 4-week average and does **not** grow cover when lead time grows. At lead time 3 and review 1 the protection period is 4 weeks, so this baseline cannot cover lead time. Kept because it was the project's first comparison. Files: `outputs/tables/simulation_results.csv`, `outputs/tables/sensitivity.csv`.

| Result | n | Statistical policy | Spreadsheet rule | Difference, policy minus rule (95% interval) | Paired test, p | Row ids |
|---|---:|---|---|---|---|---|
| Fill rate, lead time 1 wk | 150 SKUs | 96.9% (96.0 to 97.6) | 95.4% (93.3 to 96.8) | **+1.5 points (+0.1 to +3.4)** | 0.021 | `fill_*_L1` |
| Avg inventory $ per SKU, lead time 1 wk | 150 SKUs | $31.79 | $34.87 | **−$3.08 (−$7.45 to +$0.76)** | 0.15, **NOT significant** | `inv_diff_L1` |
| Stockout SKU-weeks, lead time 1 wk | 3,900 | 7.4% (6.6 to 8.2; 288) | 11.3% (10.3 to 12.3; 439) | **−3.9 points (−5.4 to −2.4)** | bootstrap excludes 0 | `stockout_*_L1` |
| Overstock SKU-weeks, lead time 1 wk | 3,900 | 458 | 245 | +5.5 points (+3.6 to +7.6) | bootstrap excludes 0 | `overstock_diff_L1` |
| Fill rate, lead time 3 wks | 150 SKUs | 95.8% (94.3 to 96.9) | 69.7% (67.6 to 71.2) | **+26.1 points (+24.9 to +27.6)** | < 0.0001 | `fill_*_L3` |
| Avg inventory $ per SKU, lead time 3 wks | 150 SKUs | $55.15 | $14.30 | **+$40.85 (+$34.18 to +$48.83)** | < 0.0001 | `inv_diff_L3` |
| Forecast error WAPE (hybrid vs 4-week MA) | 150 SKUs | 33.0% (29.5 to 37.7) | 35.3% (31.0 to 39.8) | **−2.3 points (−4.4 to −0.1)** | 0.045 (borderline) | `wape_*` |

The −8.8% inventory claim is withdrawn. The point estimate is −$3.08 per SKU, but the interval includes 0 and p = 0.15. At lead time 1 the two policies hold about the same inventory.

Store totals at lead time 1: $5,230.86 (original spreadsheet) vs $4,768.29 (statistical), from `powerbi/expected_values.csv`. Cost is 70% of shelf price.

## Weekly exception-triage flag vs a naive rule
Lead time 1 week, 26 weeks, 3,900 SKU-weeks, 288 actual stockouts. Source: `eval/results/agent_replay/summary.json`. Reproduce: `python -m src.agent.replay --llm-weeks none` then `python src/backing_stats.py`.

The flag is the statistical reorder-point check (inventory position below forecast × lead time + safety stock). It is a wide net for a worklist, not a calibrated stockout predictor.

| Result | n | Reorder-point flag | Naive rule (position below 4-week average × lead time) | Paired difference (95% interval), p | Row ids |
|---|---:|---|---|---|---|
| Precision | 1,490 vs 164 flags | 16.6% (14.8 to 18.6; 247 of 1,490) | 65.9% (58.3 to 72.7; 108 of 164) | different flag counts, not comparable | `precision_*` |
| Recall | 288 stockouts | 85.8% (81.3 to 89.3) | 37.5% (32.1 to 43.2) | different flag counts, not comparable | `recall_*` |
| AUC | 3,900 | 0.858 (0.833 to 0.884) | 0.846 (0.823 to 0.870) | +0.011 (−0.014 to +0.039), p = 0.36, **NOT significant** | `auc_diff` |
| At the naive rule's flag count: precision | 164 flags | 58.5% | 65.9% | **−7.3 points (−14.5 to −0.9), p = 0.027** | `precision_diff_matchedKb` |
| At the naive rule's flag count: recall | 288 | 33.3% | 37.5% | −4.2 points (−8.3 to −0.5), p = 0.027; exact McNemar p = 0.12 | `recall_diff_matchedKb` |
| At the reorder-point flag count: precision | 1,490 flags | 16.6% | 16.4% | +0.2 points (−0.8 to +1.1), p = 0.64, NOT significant | `precision_diff_matchedKa` |

Plain reading: given the same number of flags, the reorder-point flag is **not better** than the naive rule. The value is the workflow: a complete PO draft that matched the engine's plan in 26 of 26 weeks (Wilson 95% lower bound 87%), and a checked brief.

## Copilot with a live model (29 questions I wrote; small n)
| Result | Run 9 (final code) | Run 7 (previous code) | Run 9 vs run 7 |
|---|---|---|---|
| Right tool and arguments, 22 normal questions | 22/22 (85.1 to 100) | 21/22 (78.2 to 99.2) | not testable at this size |
| Number check passed first try | 27/29 = 93.1% (78.0 to 98.1) | 26/29 = 89.7% (73.6 to 96.4) | exact McNemar p = 1.0: **no difference** |
| Passed after one rewrite | 28/29 = 96.6% (82.8 to 99.4) | 29/29 (88.3 to 100) | p = 1.0: **no difference** |
| Trap questions passed (automatic) | 7/7 (64.6 to 100) | 7/7 (64.6 to 100) | n too small |

Files: `eval/results/run_9/summary.json`, `eval/results/run_7/summary.json`.

## Weekly brief
`gemini-3.5-flash-lite` wrote the summary for all 26 weeks; 26/26 passed the number and content checks on the first try (Wilson 95% lower bound 87%). Source: `eval/results/agent_replay/weekly_results.csv`.

## Forecast and original policy tables
Holdout: 3,900 SKU-weeks, 57,641 units of demand.

| Method | MAE | WAPE | Bias | File |
|---|---:|---:|---:|---|
| Operational hybrid | 4.88 | 33.0% | −0.7% | `outputs/tables/model_metrics.csv` |
| LightGBM only | 4.95 | 33.5% | +0.7% | same |
| 4-week moving average | 5.21 | 35.3% | −0.9% | same |

| Policy (lead time 1) | Fill rate | Lost units | Avg inventory $ per SKU | Stockout SKU-weeks | Overstock SKU-weeks |
|---|---:|---:|---:|---:|---:|
| Original spreadsheet (3 weeks) | 95.4% | 2,671 | $34.87 | 439 | 245 |
| Adaptive spreadsheet (4 weeks) | 97.5% | 1,421 | $63.71 | 166 | 336 |
| Statistical (forecast + 95% safety stock) | 96.9% | 1,795 | $31.79 | 288 | 458 |

Sensitivity of the original rule: fill rate 95.4% / 84.4% / 69.7% at lead time 1 / 2 / 3 (`outputs/tables/sensitivity.csv`).
