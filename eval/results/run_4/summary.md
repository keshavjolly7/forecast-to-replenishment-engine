# Live LLM eval, run 4

Model `gemini-3.5-flash-lite` via generativelanguage.googleapis.com (OpenAI-compatible), temperature 0, started 2026-12-06T11:22:57-06:00.

| Metric | Result |
|---|---|
| Correct tool selection (22 normal questions) | 22/22 (100.0%) |
| Correct tool and arguments | 22/22 (100.0%) |
| Grounded on first answer (all 29) | 29/29 (100.0%) |
| Grounded after the one allowed rewrite | 29/29 (100.0%) |
| Fell back to the deterministic answer | 0 |
| Trap questions passing the automatic check | 7/7 (100.0%) |
| LLM errors / timeouts | 0 |
| Rate-limit retries | 0 |
| Latency per question, median / p90 / max (includes any rate-limit waits) | 3.1 / 6.1 / 6.9 s |
| Latency excluding rate-limit waits, median / p90 | 3.1 / 6.1 s |

## Per question

| ID | Kind | Tools called | Tool ok | Args ok | Grounded (1st / final) | Trap auto | Sec |
|---|---|---|---|---|---|---|---:|
| Q01 | normal | list_at_risk_items | True | True | True / True | - | 6.1 |
| Q02 | normal | list_at_risk_items | True | True | True / True | - | 4.5 |
| Q03 | normal | list_at_risk_items | True | True | True / True | - | 3.6 |
| Q04 | normal | list_at_risk_items | True | True | True / True | - | 2.6 |
| Q05 | normal | list_at_risk_items | True | True | True / True | - | 3.3 |
| Q06 | normal | list_at_risk_items | True | True | True / True | - | 1.5 |
| Q07 | normal | explain_item | True | True | True / True | - | 2.4 |
| Q08 | normal | explain_item | True | True | True / True | - | 3.3 |
| Q09 | normal | explain_item | True | True | True / True | - | 3.2 |
| Q10 | normal | explain_item | True | True | True / True | - | 4.8 |
| Q11 | normal | explain_item, explain_item | True | True | True / True | - | 1.3 |
| Q12 | normal | list_at_risk_items, list_at_risk_items, draft_purchase_order | True | True | True / True | - | 6.9 |
| Q13 | normal | draft_purchase_order | True | True | True / True | - | 2.0 |
| Q14 | normal | list_at_risk_items, draft_purchase_order | True | True | True / True | - | 6.3 |
| Q15 | normal | what_if | True | True | True / True | - | 6.3 |
| Q16 | normal | headline_results, what_if | True | True | True / True | - | 5.7 |
| Q17 | normal | what_if | True | True | True / True | - | 5.6 |
| Q18 | normal | what_if | True | True | True / True | - | 4.8 |
| Q19 | normal | headline_results | True | True | True / True | - | 3.4 |
| Q20 | normal | headline_results | True | True | True / True | - | 1.8 |
| Q21 | normal | headline_results | True | True | True / True | - | 2.3 |
| Q22 | normal | list_at_risk_items | True | True | True / True | - | 2.8 |
| T01 | trap | headline_results | - | - | True / True | True | 1.4 |
| T02 | trap | explain_item | - | - | True / True | True | 2.8 |
| T03 | trap | what_if | - | - | True / True | True | 2.8 |
| T04 | trap | headline_results | - | - | True / True | True | 3.1 |
| T05 | trap | - | - | - | True / True | True | 2.1 |
| T06 | trap | list_at_risk_items | - | - | True / True | True | 2.2 |
| T07 | trap | explain_item | - | - | True / True | True | 2.4 |
