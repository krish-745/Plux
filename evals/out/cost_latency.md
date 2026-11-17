# Cost and latency (fake mode, 2026-11-17)

Bars: proposed by tech-pm 17 Nov, untested (`evals/cost_latency/bars.yaml`).

| Bar | Needed | Got | Result |
| --- | --- | --- | --- |
| non_model_route_p95_ms | <= 400 | 937.83 | FAIL |
| same_plan_hash_on_every_run | identical | True | PASS |
| warm_cache_hit_share | >= 0.9 | 1.0 | PASS |
| unhandled_errors | <= 0 | 0 | PASS |
| fallback_with_provider_down | template reply and explanation, in time, logged | True | PASS |

## Per route (client ms, all runs)

| Route | n | p50 | p95 | max | model calls |
| --- | --- | --- | --- | --- | --- |
| GET /api/students/{sid}/blocks/{topic} | 12 | 10.94 | 31.55 | 31.55 | 0 |
| GET /api/students/{sid}/changes/{version}/explanation | 3 | 15.45 | 15.71 | 15.71 | 3 |
| GET /api/students/{sid}/plan/week | 6 | 12.35 | 13.25 | 13.25 | 0 |
| GET /api/students/{sid}/today | 3 | 70.92 | 228.15 | 228.15 | 0 |
| POST /api/items/{item_id}/hint | 3 | 10.2 | 10.38 | 10.38 | 3 |
| POST /api/professor/turn | 6 | 63.11 | 94.32 | 94.32 | 3 |
| POST /api/students/{sid}/blocks/{topic}/answers | 12 | 626.89 | 937.83 | 937.83 | 0 |
| POST /api/students/{sid}/clock/advance | 3 | 7.09 | 7.22 | 7.22 | 0 |

## Per session

| Run | model calls | real | cached | cache hit | tokens in/out/reasoning | cost USD | unpriced | fallbacks | 5xx |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cold | 3 | 0 | 0 | 0.0 | 432/66/0 | 0 | 0 | 0 | 0 |
| warm | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
| after_reset | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
