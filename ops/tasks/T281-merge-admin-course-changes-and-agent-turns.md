---
id: T281
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: [T256, T257, T162]
assigned_by: tech-pm
updated: 2026-12-05
---
# T281: Merge the admin course-changes and agent-turns work (backend, then the new frontend)

**Why:** T256 (course changes screen) and T257 (agent turns view) are built and tested; both branches below merge cleanly with no conflicts (checked 5 Dec). Most of the backend is already on `wbs/6.4-unified-backend`; this lands the rest and the screens.

**Do, in this order (tech lead at a merge window):**
1. **Backend:** merge `wbs/6.52-admin-t256-t257-backend` into `wbs/6.4-unified-backend` (fast-forward, 5 commits ahead, 0 behind at 53d97727). New since the last merge: the preview warns when a move pushes a semester past the contact-hours cap, the edit log keeps failed re-plan errors, and the old `/admin` console shows the Plux name and colours. Already on 6.4: `/api/admin/course-changes` edit-log write, `GET /api/admin/students/{sid}/turns`, the `p1_tool_calls.result` column.
2. **Frontend (tech-3's integration branch):** merge `wbs/3.50-t256-t257-frontend-port` into `wbs/3.14-integration` (3.14 already merged into it, so it fast-forwards). Adds the Admin tabs "Course changes" (`#admin/courses`) and "Agent turns" (`#admin/turns`) on the live backend, and the Plux admin look. Playbook for the next screen: `frontend/src/mvp/ADMIN-SCREENS.md`.
3. Then the usual path of the integration and unified backend to `main`.

**Checked:** vitest 7 of 7 for both screens, `tsc` clean, headless screenshots of both tabs; API run on the real DB (add, edit, move, undo, Reset-1; edit-log rows written).

**Done when:**
- Both merges are in and the two tabs load against the merged backend.
- T257's live item is closed by someone with a model key (see the Handoff on T257): one real agent turn, numbers equal `llm.llm_calls`.
- Open items filed from T256: failed re-plans are slow (solver timeouts, up to 7 minutes) and an infeasible move still applies the catalogue change; the preview now warns, it does not block.
