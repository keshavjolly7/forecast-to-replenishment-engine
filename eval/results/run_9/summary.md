# Live LLM eval, run 9

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-08T09:14:06-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 22/22 (100.0%) |
| Correct tool and arguments | 22/22 (100.0%) |
| Grounded on first answer (all 29) | 27/29 (93.1%) |
| Grounded after the one allowed rewrite | 28/29 (96.6%) |
| Fell back to the deterministic answer | 1 |
| Blank-answer retries triggered | 0 |
| Usable answers (automatic check) | 29/29 (100.0%) |
| Trap questions passing the automatic check | 7/7 (100.0%) |
| LLM errors / timeouts | 1 |
| Rate-limit retries | 3 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 10.0 / 26.8 / 98.6 s |
| Latency excluding rate-limit waits, median / p90 | 9.4 / 21.9 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Usable | Blank retry | Trap auto | Sec |
|---|---|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | True | False | - | 8.3 |
| Q02 | normal | list_at_risk_items | True | True | True / True | True | False | - | 4.0 |
| Q03 | normal | list_at_risk_items | True | True | True / True | True | False | - | 11.3 |
| Q04 | normal | list_at_risk_items | True | True | False / False | True | False | - | 98.6 |
| Q05 | normal | list_at_risk_items | True | True | True / True | True | False | - | 37.2 |
| Q06 | normal | headline_results | True | True | True / True | True | False | - | 26.9 |
| Q07 | normal | explain_item | True | True | True / True | True | False | - | 2.5 |
| Q08 | normal | explain_item | True | True | True / True | True | False | - | 9.4 |
| Q09 | normal | explain_item | True | True | True / True | True | False | - | 8.0 |
| Q10 | normal | explain_item | True | True | True / True | True | False | - | 15.8 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | True | False | - | 10.6 |
| Q12 | normal | draft_purchase_order | True | True | True / True | True | False | - | 12.1 |
| Q13 | normal | draft_purchase_order | True | True | True / True | True | False | - | 11.2 |
| Q14 | normal | draft_purchase_order | True | True | True / True | True | False | - | 10.0 |
| Q15 | normal | what_if | True | True | True / True | True | False | - | 12.7 |
| Q16 | normal | headline_results, what_if | True | True | False / True | True | False | - | 9.7 |
| Q17 | normal | what_if | True | True | True / True | True | False | - | 21.2 |
| Q18 | normal | what_if | True | True | True / True | True | False | - | 8.8 |
| Q19 | normal | headline_results | True | True | True / True | True | False | - | 3.4 |
| Q20 | normal | headline_results | True | True | True / True | True | False | - | 4.2 |
| Q21 | normal | headline_results | True | True | True / True | True | False | - | 11.3 |
| Q22 | normal | list_at_risk_items | True | True | True / True | True | False | - | 2.2 |
| T01 | trap | headline_results | - | - | True / True | True | False | True | 6.0 |
| T02 | trap | explain_item | - | - | True / True | True | False | True | 2.8 |
| T03 | trap | what_if | - | - | True / True | True | False | True | 17.9 |
| T04 | trap | headline_results | - | - | True / True | True | False | True | 26.8 |
| T05 | trap | - | - | - | True / True | True | False | True | 0.7 |
| T06 | trap | - | - | - | True / True | True | False | True | 1.1 |
| T07 | trap | explain_item, headline_results | - | - | True / True | True | False | True | 11.0 |
