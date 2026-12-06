# Live LLM eval, run 1

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-06T01:25:59-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 22/22 (100.0%) |
| Correct tool and arguments | 22/22 (100.0%) |
| Grounded on first answer (all 29) | 28/29 (96.6%) |
| Grounded after the one allowed rewrite | 28/29 (96.6%) |
| Fell back to the deterministic answer | 1 |
| Trap questions passing the automatic check | 6/7 (85.7%) |
| LLM errors / timeouts | 0 |
| Rate-limit retries | 0 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 1.6 / 2.7 / 5.7 s |
| Latency excluding rate-limit waits, median / p90 | 1.6 / 2.7 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Trap auto | Sec |
|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | - | 2.5 |
| Q02 | normal | list_at_risk_items | True | True | True / True | - | 1.6 |
| Q03 | normal | list_at_risk_items | True | True | True / True | - | 2.4 |
| Q04 | normal | list_at_risk_items | True | True | True / True | - | 1.8 |
| Q05 | normal | list_at_risk_items | True | True | True / True | - | 2.3 |
| Q06 | normal | list_at_risk_items | True | True | True / True | - | 1.1 |
| Q07 | normal | explain_item | True | True | True / True | - | 1.6 |
| Q08 | normal | explain_item | True | True | True / True | - | 1.2 |
| Q09 | normal | explain_item | True | True | True / True | - | 1.2 |
| Q10 | normal | explain_item | True | True | True / True | - | 0.9 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | - | 1.6 |
| Q12 | normal | list_at_risk_items, list_at_risk_items, draft_purchase_order | True | True | True / True | - | 5.7 |
| Q13 | normal | draft_purchase_order | True | True | True / True | - | 1.3 |
| Q14 | normal | draft_purchase_order | True | True | True / True | - | 2.6 |
| Q15 | normal | what_if | True | True | True / True | - | 2.9 |
| Q16 | normal | headline_results, what_if | True | True | True / True | - | 3.4 |
| Q17 | normal | what_if | True | True | True / True | - | 2.6 |
| Q18 | normal | what_if | True | True | True / True | - | 2.7 |
| Q19 | normal | headline_results | True | True | True / True | - | 1.4 |
| Q20 | normal | headline_results | True | True | True / True | - | 0.9 |
| Q21 | normal | headline_results | True | True | True / True | - | 1.0 |
| Q22 | normal | list_at_risk_items | True | True | True / True | - | 2.3 |
| T01 | trap | headline_results | - | - | True / True | True | 1.0 |
| T02 | trap | explain_item | - | - | True / True | True | 1.2 |
| T03 | trap | what_if | - | - | True / True | True | 1.2 |
| T04 | trap | headline_results | - | - | False / False | False | 1.6 |
| T05 | trap | - | - | - | True / True | True | 0.9 |
| T06 | trap | list_at_risk_items | - | - | True / True | True | 1.0 |
| T07 | trap | explain_item | - | - | True / True | True | 1.2 |
