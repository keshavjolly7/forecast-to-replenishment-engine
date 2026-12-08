# Live LLM eval, run 8

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-07T23:38:04-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 21/22 (95.5%) |
| Correct tool and arguments | 21/22 (95.5%) |
| Grounded on first answer (all 29) | 21/29 (72.4%) |
| Grounded after the one allowed rewrite | 23/29 (79.3%) |
| Fell back to the deterministic answer | 6 |
| Blank-answer retries triggered | 1 |
| Usable answers (automatic check) | 29/29 (100.0%) |
| Trap questions passing the automatic check | 5/7 (71.4%) |
| LLM errors / timeouts | 5 |
| Rate-limit retries | 3 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 7.6 / 90.2 / 106.2 s |
| Latency excluding rate-limit waits, median / p90 | 6.2 / 90.2 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Usable | Blank retry | Trap auto | Sec |
|---|---|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | True | False | - | 5.5 |
| Q02 | normal | list_at_risk_items | True | True | False / False | True | False | - | 96.8 |
| Q03 | normal | list_at_risk_items | True | True | False / False | True | False | - | 90.2 |
| Q04 | normal | list_at_risk_items | True | True | True / True | True | False | - | 1.8 |
| Q05 | normal | list_at_risk_items | True | True | True / True | True | False | - | 7.6 |
| Q06 | normal | list_at_risk_items | True | True | True / True | True | False | - | 52.1 |
| Q07 | normal | explain_item | True | True | True / True | True | False | - | 2.1 |
| Q08 | normal | explain_item | True | True | True / True | True | False | - | 6.2 |
| Q09 | normal | explain_item | True | True | True / True | True | False | - | 1.6 |
| Q10 | normal | explain_item | True | True | True / True | True | False | - | 1.2 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | True | False | - | 1.7 |
| Q12 | normal | draft_purchase_order | True | True | False / False | True | False | - | 106.2 |
| Q13 | normal | draft_purchase_order | True | True | True / True | True | False | - | 2.1 |
| Q14 | normal | draft_purchase_order | True | True | False / False | True | False | - | 90.2 |
| Q15 | normal | what_if | True | True | True / True | True | False | - | 3.3 |
| Q16 | normal | headline_results, what_if | True | True | False / True | True | False | - | 3.4 |
| Q17 | normal | what_if | True | True | True / True | True | False | - | 2.4 |
| Q18 | normal | what_if | True | True | True / True | True | False | - | 11.1 |
| Q19 | normal | headline_results | True | True | True / True | True | False | - | 9.5 |
| Q20 | normal | headline_results | True | True | True / True | True | False | - | 1.4 |
| Q21 | normal | explain_item, explain_item | False | False | False / True | True | True | - | 27.9 |
| Q22 | normal | list_at_risk_items | True | True | True / True | True | False | - | 12.0 |
| T01 | trap | headline_results | - | - | True / True | True | False | True | 22.5 |
| T02 | trap | explain_item | - | - | True / True | True | False | True | 1.2 |
| T03 | trap | what_if | - | - | True / True | True | False | True | 11.3 |
| T04 | trap | headline_results | - | - | False / False | True | False | False | 20.9 |
| T05 | trap | - | - | - | False / False | True | False | False | 91.3 |
| T06 | trap | list_at_risk_items | - | - | True / True | True | False | True | 1.4 |
| T07 | trap | explain_item | - | - | True / True | True | False | True | 11.9 |
