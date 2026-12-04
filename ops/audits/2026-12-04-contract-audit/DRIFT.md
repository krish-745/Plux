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
