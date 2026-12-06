# Live LLM eval, run 5

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-06T11:39:30-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 22/22 (100.0%) |
| Correct tool and arguments | 22/22 (100.0%) |
| Grounded on first answer (all 29) | 25/29 (86.2%) |
| Grounded after the one allowed rewrite | 29/29 (100.0%) |
| Fell back to the deterministic answer | 0 |
| Blank-answer retries triggered | 1 |
| Usable answers (automatic check) | 29/29 (100.0%) |
| Trap questions passing the automatic check | 7/7 (100.0%) |
| LLM errors / timeouts | 0 |
| Rate-limit retries | 2 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 1.9 / 4.1 / 38.8 s |
| Latency excluding rate-limit waits, median / p90 | 1.9 / 3.7 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Usable | Blank retry | Trap auto | Sec |
|---|---|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | True | False | - | 2.4 |
| Q02 | normal | list_at_risk_items | True | True | True / True | True | False | - | 1.9 |
| Q03 | normal | list_at_risk_items | True | True | False / True | True | True | - | 3.7 |
| Q04 | normal | list_at_risk_items | True | True | True / True | True | False | - | 1.8 |
| Q05 | normal | list_at_risk_items | True | True | True / True | True | False | - | 1.4 |
| Q06 | normal | list_at_risk_items | True | True | True / True | True | False | - | 1.6 |
| Q07 | normal | explain_item | True | True | True / True | True | False | - | 2.3 |
| Q08 | normal | explain_item | True | True | True / True | True | False | - | 1.2 |
| Q09 | normal | explain_item | True | True | True / True | True | False | - | 1.2 |
| Q10 | normal | explain_item | True | True | True / True | True | False | - | 1.6 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | True | False | - | 1.5 |
| Q12 | normal | list_at_risk_items, list_at_risk_items, draft_purchase_order | True | True | True / True | True | False | - | 13.9 |
| Q13 | normal | draft_purchase_order | True | True | True / True | True | False | - | 38.8 |
| Q14 | normal | draft_purchase_order | True | True | True / True | True | False | - | 3.1 |
| Q15 | normal | what_if | True | True | True / True | True | False | - | 3.7 |
| Q16 | normal | headline_results, what_if | True | True | False / True | True | False | - | 4.1 |
| Q17 | normal | what_if | True | True | True / True | True | False | - | 2.6 |
| Q18 | normal | what_if | True | True | True / True | True | False | - | 2.3 |
| Q19 | normal | headline_results | True | True | True / True | True | False | - | 1.8 |
| Q20 | normal | headline_results | True | True | True / True | True | False | - | 1.5 |
| Q21 | normal | headline_results | True | True | True / True | True | False | - | 1.3 |
| Q22 | normal | list_at_risk_items | True | True | True / True | True | False | - | 2.5 |
| T01 | trap | headline_results | - | - | True / True | True | False | True | 2.2 |
| T02 | trap | explain_item | - | - | True / True | True | False | True | 1.3 |
| T03 | trap | what_if | - | - | True / True | True | False | True | 1.6 |
| T04 | trap | headline_results, headline_results | - | - | False / True | True | False | True | 3.2 |
| T05 | trap | headline_results | - | - | False / True | True | False | True | 7.8 |
| T06 | trap | list_at_risk_items | - | - | True / True | True | False | True | 1.2 |
| T07 | trap | explain_item | - | - | True / True | True | False | True | 1.2 |
