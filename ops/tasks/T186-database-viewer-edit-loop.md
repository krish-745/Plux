---
id: T186
type: task
owner: tech-lead
status: done
stream: 6
approver: tech-pm
links: [T106, T153, T112]
assigned_by: product-lead
updated: 2026-12-03
---
# T186: Close the database-viewer edit loop

**Why:** PS §6: an admin view or API, plus a bundled viewer, edits profiles, scores and courses, and the app reprocesses at once. Course changes (E15) cover courses; profiles and scores through the viewer aren't proven.

**Do:**
1. Bundle the viewer (Adminer, ARCHITECTURE §10) in compose, with no outbound calls.
2. An edit to a profile, a score and a course each goes through the reprocessing path, and the next turn reads the change.
3. One test per data kind.
4. **The next request reads the new data** in every open session (PRD `10b` P8, R-385). 5 s stays our internal target. Three cases, each its own test: an edit that moves the plan, an edit that changes nothing (the change card says so), and an edit made while a reply is in flight.
5. A brand-new course goes through the same loop ([T106](T106-port-the-course-skill-mapper-onto-the-base-pipeline.md), R-379).

**Done when:**
- Three tests pass on the base: a profile, a score and a course edited in the viewer change the next plan or reply.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

## Status note (3 Dec)
- Database-viewer edits to profiles, scores and courses reach the next request (change-stamp check), 6 tests. Merged e85a3fbb. Left: new and deleted rows, to T106.
