# Live LLM eval, run 3

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-06T11:15:07-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 22/22 (100.0%) |
| Correct tool and arguments | 22/22 (100.0%) |
| Grounded on first answer (all 29) | 27/29 (93.1%) |
| Grounded after the one allowed rewrite | 29/29 (100.0%) |
| Fell back to the deterministic answer | 0 |
| Trap questions passing the automatic check | 7/7 (100.0%) |
| LLM errors / timeouts | 0 |
| Rate-limit retries | 0 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 8.6 / 12.1 / 21.8 s |
| Latency excluding rate-limit waits, median / p90 | 8.6 / 12.1 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Trap auto | Sec |
|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | - | 4.1 |
| Q02 | normal | list_at_risk_items | True | True | True / True | - | 3.0 |
| Q03 | normal | list_at_risk_items | True | True | True / True | - | 2.4 |
| Q04 | normal | list_at_risk_items | True | True | True / True | - | 2.4 |
| Q05 | normal | list_at_risk_items | True | True | True / True | - | 5.7 |
| Q06 | normal | list_at_risk_items | True | True | True / True | - | 6.7 |
| Q07 | normal | explain_item | True | True | True / True | - | 11.4 |
| Q08 | normal | explain_item | True | True | True / True | - | 6.5 |
| Q09 | normal | explain_item | True | True | True / True | - | 7.0 |
| Q10 | normal | explain_item | True | True | True / True | - | 9.1 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | - | 10.6 |
| Q12 | normal | list_at_risk_items, list_at_risk_items, draft_purchase_order | True | True | True / True | - | 13.3 |
| Q13 | normal | draft_purchase_order | True | True | True / True | - | 6.3 |
| Q14 | normal | list_at_risk_items, draft_purchase_order | True | True | True / True | - | 10.1 |
| Q15 | normal | what_if | True | True | True / True | - | 11.8 |
| Q16 | normal | headline_results, what_if | True | True | False / True | - | 12.6 |
| Q17 | normal | what_if | True | True | True / True | - | 10.8 |
| Q18 | normal | what_if | True | True | True / True | - | 5.2 |
| Q19 | normal | headline_results | True | True | True / True | - | 8.6 |
| Q20 | normal | headline_results | True | True | True / True | - | 6.4 |
| Q21 | normal | headline_results | True | True | True / True | - | 10.8 |
| Q22 | normal | list_at_risk_items | True | True | True / True | - | 12.1 |
| T01 | trap | headline_results | - | - | True / True | True | 9.6 |
| T02 | trap | explain_item | - | - | True / True | True | 10.9 |
| T03 | trap | what_if | - | - | True / True | True | 4.7 |
| T04 | trap | headline_results | - | - | True / True | True | 6.7 |
| T05 | trap | headline_results | - | - | False / True | True | 10.5 |
| T06 | trap | list_at_risk_items | - | - | True / True | True | 4.6 |
| T07 | trap | explain_item | - | - | True / True | True | 21.8 |
