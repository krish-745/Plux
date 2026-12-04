---
id: T277
type: task
owner: tech-lead
status: open
stream: 2
approver: product-lead
plan: []
links: [T161, T111]
assigned_by: tech-pm
updated: 2026-12-05
---
# T277: Backend saves that do not hold: six defects with a repro

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 11-persistence-defects. Draft ticket from the contract audit, not yet in ops/tasks. Label: **actual (reproduced against the backend)**, not read from code.

Owner (suggested, tech-pm decides): tech lead for backend; each fix goes to the owner of the route's file in `ops/streams.yaml`.

**Repro:** `python scripts/contract_persistence_proof.py` (needs the test Postgres on 127.0.0.1:5435, `LLM_FAKE=1`, fastapi>=0.110; it drops and recreates a throwaway database and touches no repo data). Two full runs gave the same 13 scenarios and the same 6 failing ones. Evidence: `raw/persistence-proof.json`.

| # | Route | What happens | Expected |
|---|---|---|---|
| 1 | POST /api/students/{sid}/blocks/{topic}/answers | An identical repeat returns 200 and doubles the evidence rows (8 -> 16) while the block is still in the plan | Idempotent (same answer id or attempt key) or a clear 409 |
| 2 | POST /api/professor/turn | Accepts 4000 characters, stores 1500 (`professor.MAX_IN`), tells the client nothing | Reject above the limit with 422, or store it all |
| 3 | POST /api/students/{sid}/speech/spoken-upto | Returns `{"ok": true}` for a turn id that does not exist; nothing written | 404 |
| 4 | POST /api/students/{sid}/plan-log/{v}/object | 200 for a version that does not exist, leaves an orphan `p1_plan_meta` row | 404, no row |
| 5 | POST /api/students/{sid}/sessions, POST /api/students/{sid}/habits/opt-in, POST /api/items/{id}/flag | An unknown student id is accepted; each call leaves an orphan row (`p1_sessions`, `p1_instructions`, `p1_flags`) | 404 for an unknown student, no row |
| 6 | POST /api/students/{sid}/profile | Grades, cgpa and headroom are saved, but no GET reads them back; they show only through plan effects | A GET that returns the saved fields (the You screen needs to show them) |

What held (write, read back, restart, read again, DB row, second student isolated): memory (add, edit, pin, confirm, reject, pause, delete, forget-all), threads and turns, off-the-record, nudges, speech prefs, goal, hours, cgpa, reject-course with put-back, proposals, voice confirm and cancel, feedback, GATE and quant mock submit, onboarding to a new student.

Not exercised: `options/choose` (the test student had no options) and the aside-save path.

**Done when:** each row has a regression test in `prototype/api/tests`, `scripts/contract_persistence_proof.py` shows 13 of 13 passing, and `scripts/contract-check.sh` is green.
