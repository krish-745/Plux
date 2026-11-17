# Cost and latency (fake mode, 2026-11-17)

Bars: proposed by tech-pm 17 Nov, untested (`evals/cost_latency/bars.yaml`).

| Bar | Needed | Got | Result |
| --- | --- | --- | --- |
| non_model_route_p95_ms | <= 400 | 173.83 | PASS |
| same_plan_hash_on_every_run | identical | True | PASS |
| warm_cache_hit_share | >= 0.9 | 1.0 | PASS |
| unhandled_errors | <= 0 | 0 | PASS |
| fallback_with_provider_down | template reply and explanation, in time, logged | True | PASS |

## Per route (client ms, all runs)

| Route | n | p50 | p95 | max | model calls |
| --- | --- | --- | --- | --- | --- |
| GET /api/students/{sid}/blocks/{topic} | 12 | 8.69 | 20.09 | 20.09 | 0 |
| GET /api/students/{sid}/changes/{version}/explanation | 3 | 11.81 | 12.35 | 12.35 | 3 |
| GET /api/students/{sid}/plan/week | 6 | 8.72 | 9.3 | 9.3 | 0 |
| GET /api/students/{sid}/today | 3 | 22.5 | 117.18 | 117.18 | 0 |
| POST /api/items/{item_id}/hint | 3 | 6.62 | 8.21 | 8.21 | 3 |
| POST /api/professor/turn | 6 | 16.61 | 904.08 | 904.08 | 3 |
| POST /api/students/{sid}/blocks/{topic}/answers | 12 | 113.09 | 173.83 | 173.83 | 0 |
| POST /api/students/{sid}/clock/advance | 3 | 4.88 | 4.88 | 4.88 | 0 |

## Per session

| Run | model calls | real | cached | cache hit | tokens in/out/reasoning | cost USD | unpriced | fallbacks | 5xx |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cold | 3 | 0 | 0 | 0.0 | 432/66/0 | 0 | 0 | 0 | 0 |
| warm | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
| after_reset | 3 | 0 | 3 | 1.0 | 0/0/0 | 0 | 0 | 0 | 0 |
