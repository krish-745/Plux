# Drift since the audit pin

The audit findings are pinned at backend 47982503. The base `origin/wbs/6.4-unified-backend` has since moved (99453f0d, 300 commits). `scripts/contract-check.sh` caught it, as designed. Operation count: 174 -> 177.

| Change | Operation | Not yet classified |
|---|---|---|
| new | GET /api/students/{sid}/gaps | screen? (Plan / skills) |
| new | PATCH /api/admin/edit/record/{sid} | may serve the academic-record edit rows (T198) |
| new | POST /api/students/{sid}/board-tap | may serve the Board "quieter / catch it" rows (T170) |
| renamed | GET /api/engine2/{sid}/{state,levels,next,evidence}, GET /api/admin/engine2/shadow -> GET /engine2/... | prefix moved; check any caller |

Baseline in `raw/openapi.json` and `raw/contract-allow.json` was refreshed to the current base (`--update`) so the gate is green on this branch. The five lists in the README still describe 47982503. Before the tickets go out, re-check the three new operations against the 'new route' rows for the Board and academic record.

## Outcome (5 Dec, read from the handlers on base cfa3ccfe)

| Operation | Serves an audit row? | Fields | What is left |
|---|---|---|---|
| POST /api/students/{sid}/board-tap (main.py:684) | No. Not the Board 'quieter / catch it' row (verified-A row 47). It is a graded tap on a Board `ask` beat. | in `{skill, item, correct}`; out `{recorded}` or `{recorded, score_before, score_after, proven}`; 404 on unknown skill | Row 47 and contract D1 stay open; no UI element in `frontend/` calls board-tap either. |
| PATCH /api/admin/edit/record/{sid} (admin_edit.py:328) | Partly. The admin 'edit student record' row (verified-A row 105, ticket 08). Not the student record rows (verified-B rows 8, 9, 82, 83). | in `RecordEdit {term, course_code, expected_revision>0, optional credits, grade_scale, grade, result, backlog, repeat}`; out the audit result plus `{row, replan{status, version}}` | Student GET/POST/PATCH /api/students/{sid}/record is in `academic_record.py` on the base but not mounted in base main.py (mount line at origin/wbs/5.17-t198-academic-record main.py:125). Transcript upload and confirm are on unmerged T205 branches. |
| GET /api/students/{sid}/gaps (main.py:695) | No row. `frontend/` at 58ff392e has no call to it; the Board 'Find my gaps' card is a 10-question check. | out `{gaps: [{skill, practice_acc, practice_n, exam_acc, exam_n}]}` | Unclassified: a Plan/skills screen would need a design row first. |

Rows carry a `drift_note` in `raw/verified-A.json` and `raw/verified-B.json`; `raw/build-readme.py` prints them in the matching tickets (03, 04, 05, 06, 08). The renamed `/engine2/...` routes are unchanged here.

## Delta proof (5 Dec, run in-process, LLM_FAKE=1, throwaway DB; `raw/delta-proof.json`, `raw/delta-mounts.json`)

| Change | Evidence | Impact on tickets |
|---|---|---|
| GET /api/students/{sid}/gaps | 200, keys `[gaps]`, empty list for seed student S028 | None. No UI row; frontend at 58ff392e never calls it. |
| POST /api/students/{sid}/board-tap | correct tap: 200 `{recorded, score_before 0.75, score_after 0.7826, proven false}`; wrong tap: 200 `{recorded:false}`; unknown skill: 404. Persists: 1 `board_practice` event written, and a fresh process reads it back. | Row 47 / T170 stays open (not the 'quieter / catch it' row); no UI calls it. |
| PATCH /api/admin/edit/record/{sid} | 200, keys `[audit, checked, message, ok, replan, replanned, row]`; revision 1 -> 2, grade 6 -> 8, source admin. Fresh process reads revision 2 and one audit row at GET /api/admin/edits. The row was seeded in-process because student POST /record is unmounted. | Ticket 08 (admin record edit) can be wired; student record tickets still need `academic_record.router` mounted. |
| 5 renamed engine2 routes | `/engine2/{sid}/state,levels,next,evidence` and `/engine2/shadow` all 200. Old `/api/engine2/{sid}/state` and `/api/admin/engine2/shadow` now 404. Prefix changed in engine2/router.py (`/api` -> `/engine2`) and levels_router.py (`/api/engine2` -> `/engine2`). | Any ticket citing an old engine2 path needs the new one. `frontend/` has no caller (only a prose mention in studio/status.json:1290), so no break. |
| Mounts, 47982503..HEAD | include_router count 21 -> 21; nothing newly mounted. Still unmounted: notebook.py, uploads.py, todos.py, rewards.py, academic_record.py, studio/routes.py; no `source_material` module exists. | Tickets 01, 02 (notebook, todos, rewards) and the student record rows stay 'backend not mounted'. |
