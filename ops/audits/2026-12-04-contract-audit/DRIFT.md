# Drift since the audit pin

The audit findings are pinned at backend 47982503. The base `origin/wbs/6.4-unified-backend` has since moved (99453f0d, 300 commits). `scripts/contract-check.sh` caught it, as designed. Operation count: 174 -> 177.

| Change | Operation | Not yet classified |
|---|---|---|
| new | GET /api/students/{sid}/gaps | screen? (Plan / skills) |
| new | PATCH /api/admin/edit/record/{sid} | may serve the academic-record edit rows (T198) |
| new | POST /api/students/{sid}/board-tap | may serve the Board "quieter / catch it" rows (T170) |
| renamed | GET /api/engine2/{sid}/{state,levels,next,evidence}, GET /api/admin/engine2/shadow -> GET /engine2/... | prefix moved; check any caller |

Baseline in `raw/openapi.json` and `raw/contract-allow.json` was refreshed to the current base (`--update`) so the gate is green on this branch. The five lists in the README still describe 47982503. Before the tickets go out, re-check the three new operations against the 'new route' rows for the Board and academic record.
