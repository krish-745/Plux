# Admin: CourseEdit fields, event kinds, eval lab and review queues (T208)

Area: 08-admin-courseedit-review-queues. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 7 runtime-and-platform (tech-3); stream 2 truth (tech-pm).

65 admin operations exist and answered in the endpoint run. The shape-gaps below are fields the admin screen edits that the route drops (CourseEdit has only credits and semester). T196/T208 run reviews on a file-based page; add a live write only if the admin screen must save. Label: intended (frontend/ not wired yet) + reference (prototype/web admin already uses these routes).

## Draft contracts (copied from raw/contracts-A.md)

Label: intended (frontend/ not wired yet)

### E1. Review queue verdicts (row 192)
- Method and path: `POST /api/admin/review/{queue}/{item_id}` where queue is `eval-cases`
- Request (AdminParts.tsx:486-497 `decide(q.id, 'added' | 'dismissed')`): `{decision: "added"|"dismissed", reviewer?: string, note?: string}`
- Response: `{item_id, decision, decided_at}`.
- Persistence: a verdict table with reviewer and date; today reviews run on the file-based page of T196/T208 (jsonl under evals/labels), so a route is only needed if the admin screen must write live.
- Owner: stream 2 (tech-pm).

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference | shape-gap | confirmed | Inject event buttons (EVENTS) into selected student | event kinds exam/course change/skip (live takes weeks, pattern) | frontend/src/mvp/AdminScreen.tsx:201 |
| intended + reference | shape-gap | confirmed | Catalogue: courses table (code, title, credits, sem, feeds)~ | feeds (course to skills) and plansUsing | frontend/src/mvp/AdminScreen.tsx:41 |
| intended + reference | shape-gap | confirmed | Edit a course: credits and semester, then recheck cap | sem and feeds editable in UI; CourseEdit has only name, credits | frontend/src/mvp/AdminScreen.tsx:94 |
| intended + reference | shape-gap | confirmed | Eval lab: held-out aggregates, baselines, kappa, review que~ | dated held-out aggregates, baselines, kappa (proposed /api/admin/eval~ | frontend/src/mvp/AdminParts.tsx:4 |
| intended | missing-route | new | Review queue: 'Add as a case' / 'Not a failure' |  | frontend/src/mvp/AdminParts.tsx:492 |
| intended | missing-route | planned(tech-pm/T196) | Human review queues, reviewer sign-off, held keys, figure-c~ |  | frontend/src/mvp/AdminParts.tsx:43 |

Drift since the pin (5 Dec, base `cfa3ccfe`):

- row `frontend/src/mvp/AdminScreen.tsx:52`: Grades-shape-plan simulation and edit student record. partly served: PATCH /api/admin/edit/record/{sid} now on base (admin_edit.py:328). Request RecordEdit {term, course_code, expected_revision>0, optional credits, grade_scale, grade, result, backlog, repeat}; response is the audit result plus {row, replan{status: replanned/unchanged, version}}. Covers the admin term-by-term record edit. Remaining gap: no admin GET of the record rows was checked here, and PATCH /api/admin/edit/student/{sid} is unchanged (still 422 in the run).

Unverified rows in this area (no live sample, not a finding): 2.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
