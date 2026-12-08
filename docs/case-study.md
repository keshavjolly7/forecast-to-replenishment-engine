# Case study: ordering the right amount, with reasons

*Forecast-to-Replenishment Engine · public Walmart M5 data · every number below comes from code in this repo (`outputs/tables/`). Author: Keshav Jolly.*

## The problem
Replenishment planners must decide, for every item every week, how much to order. Order too little and the shelf is empty (lost sales); order too much and cash is tied up in stock that may not sell. A common spreadsheet shortcut is "days of supply": order up to N weeks of recent average demand. It uses one cover target for every item and ignores two things that matter: how uncertain each item's demand is, and how long the supplier takes to deliver.

## Approach
1. **Data:** M5 (Walmart) weekly unit sales for 150 food items in one California store, 277 weeks; the last 26 weeks (21 Nov 2015 - 20 May 2016) are held out and never used for training or tuning.
2. **Forecast:** baselines first (naive, moving averages, seasonal), then LightGBM. Forecasts are rolling one week ahead with no leakage. Because LightGBM lost to the 4-week average on slow items, the operational forecast uses LightGBM for fast and medium items and the 4-week average for slow ones. That rule was fixed on the 26 weeks *before* the holdout.
3. **Inventory policy:** safety stock = z x forecast-error spread x square root of (lead time + review period); reorder point and order-up-to level follow from it. Costs, lead time and service level are labelled assumptions (`docs/assumptions.md`).
4. **Test:** replay the 26 held-out weeks with actual demand, comparing this policy with a 3-weeks-of-supply spreadsheet rule on fill rate, inventory value and stockout weeks. Sensitivity runs vary lead time (1-3 weeks) and service level (90/95/98%).
5. **Planner copilot:** an assistant that calls the tools above (at-risk list, explain an item, what-if, draft purchase order). It never calculates; a number check blocks any answer containing a number the tools did not return (it checks numbers, not reasoning). Tested on 22 questions (22 passed in no-key mode); the optional LLM mode is untested with a live model.
6. **Reporting:** a Streamlit app and a 4-page Power BI report (executive KPIs, item worklist, forecast accuracy, what-if), both reading the same result tables.

## Results (default assumptions: lead time 1 week, 95% service level, unit cost = 70% of shelf price)
| | Spreadsheet (3 weeks of supply) | Statistical policy |
|---|---:|---:|
| Fill rate | 95.4% | **96.9%** |
| Lost sales (units, of 57,641 demanded) | 2,671 | **1,795** |
| Avg inventory $ per SKU (at cost) | $34.87 | **$31.79** |
| Avg inventory $, store total (150 SKUs) | $5,230.86 | **$4,768.29** |
| Stockout SKU-weeks (of 3,900) | 439 | **288** |
| Overstock SKU-weeks | **245** | 458 |

*How sure:* the fill-rate gain of 1.5 points is statistically significant but small (95% interval +0.1 to +3.4, paired p = 0.021). The inventory difference is **not** (-$3.08 per SKU, interval -$7.45 to +$0.76, p = 0.15), so at a 1-week lead time the two policies hold about the same stock. At a 3-week lead time the policy's fill-rate advantage is large (+26.1 points, interval +24.9 to +27.6) and it holds about four times the inventory. Details and files: README section "Evidence".

* **Forecast error (WAPE):** 4-week average 35.3%, LightGBM 33.5%, operational hybrid 33.0%.
* **Lead time:** if lead time grows from 1 to 2 to 3 weeks and the spreadsheet rule still covers 3 weeks, its fill rate falls from 95.4% to 84.4% then 69.7%. The 95% statistical policy stays at 96.6% then 95.8%, while average inventory per SKU rises from $31.79 to $42.85 to $55.15. Protection is bought with inventory.
* **Auto-approve candidates:** 86 of 150 SKUs (57.3%) in the final week have no stockout or overstock flag. This is a rule-based share, not a measured approval rate.

## Trade-offs and limitations
* **Overstock rises** (458 vs 245 SKU-weeks), most visibly on slow items, where the statistical policy also holds more stock (class C inventory $17.32 vs $13.15 per SKU) in return for a higher fill rate (92.5% vs 89.1%).
* **The fill-rate gain is modest** (1.5 points) on one store, one category and one 26-week window; I did not compute confidence intervals. It is evidence the method works, not a promise for any company.
* **The spreadsheet rule is my version of a common rule**, not any company's actual practice, and I tested it only at 3 weeks of cover, so a tuned spreadsheet might close part of the gap.
* **M5 has no costs, lead times or stock levels.** Cost = 70% of shelf price, lead time, service level and holding cost are assumptions; starting stock is simulated. Inventory dollars are per SKU unless stated.
* **Zero sales may include days the item was out of stock**, so demand may be understated. LightGBM is worse than the 4-week average on slow items (class C WAPE 57.9% vs 52.4%).
* **SKUs were chosen among items carried through the whole last year**, so discontinued items are not represented.
* **Order quantities are continuous** (no pack sizes or minimums), and the final-week plan is a replay of held-out data, not a live feed.
* **The copilot was not tested against a live LLM** (no key was used). The number check proves no number was invented, not that the wording is perfect.

## What I would do next
1. Put the worklist in front of 3-5 real planners and measure how many orders they approve unchanged (replacing the rule-based proxy).
2. Replace assumed costs and lead times with real ones; choose the service level from the cost of a lost sale versus holding cost.
3. Add pack sizes and minimum order quantities; test a tuned spreadsheet baseline (2 and 4 weeks of cover).
4. Handle demand lost to stockouts, extend to multiple stores, and add probabilistic forecasts.
5. Run the copilot with a live LLM and report its pass rate on the same 22 questions.
