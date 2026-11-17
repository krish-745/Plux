# Cost and latency (fake mode, 2026-11-17)

Bars: proposed by tech-pm 17 Nov, untested (`evals/cost_latency/bars.yaml`).

| Bar | Needed | Got | Result |
| --- | --- | --- | --- |
| non_model_route_p95_ms | <= 400 | 400.16 | FAIL |
| same_plan_hash_on_every_run | identical | True | PASS |
| warm_cache_hit_share | >= 0.9 | 1.0 | PASS |
| unhandled_errors | <= 0 | 0 | PASS |
| fallback_with_provider_down | template reply and explanation, in time, logged | True | PASS |

## Per route (client ms, all runs)

| Route | n | p50 | p95 | max | model calls |
| --- | --- | --- | --- | --- | --- |
| GET /api/students/{sid}/blocks/{topic} | 12 | 9.61 | 25.43 | 25.43 | 0 |
| GET /api/students/{sid}/changes/{version}/explanation | 3 | 12.45 | 15.44 | 15.44 | 3 |
| GET /api/students/{sid}/plan/week | 6 | 9.9 | 12.14 | 12.14 | 0 |
| GET /api/students/{sid}/today | 3 | 20.27 | 162.35 | 162.35 | 0 |
| POST /api/items/{item_id}/hint | 3 | 6.97 | 10.37 | 10.37 | 3 |
| POST /api/professor/turn | 6 | 16.1 | 42.96 | 42.96 | 3 |
| POST /api/students/{sid}/blocks/{topic}/answers | 12 | 136.36 | 400.16 | 400.16 | 0 |
| POST /api/students/{sid}/clock/advance | 3 | 5.81 | 6.6 | 6.6 | 0 |

## Per session

| Run | model calls | real | cached | cache hit | tokens in/out/reasoning | cost USD | unpriced | fallbacks | 5xx |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cold | 3 | 0 | 0 | 0.0 | 432/66/0 | 0 | 0 | 0 | 0 |
| warm | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
| after_reset | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
