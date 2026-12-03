---
id: T106
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
replaces: [T063]
links: [T103, T186]
assigned_by: product-lead
updated: 2026-12-03
---
# T106: Port the course-skill mapper onto the base's course-change pipeline

**Why:** The base already runs the course-change pipeline (E15, `6959c0a9`). The mapper on `4.1-course-skill-mapping` targets the old path and conflicts in 6 places.

**Do:**
1. Propose the mapping diff from `c9df3096`, `eab085e8` and `5b4fff8e` against the base runtime. Don't merge the branch whole.
2. Check a graph move, preview and apply, reset and replay, and the goal-impact report against the T103 release.
3. **Brand-new courses are now P0** (product lead reopened Q-NEWCOURSE on 2 Dec; PRD `10b` P1, R-379). Adding a course processes only that course: tag it to skills, embed it, link it in the graph, and re-check only the affected plans. A course that fits no skill is stored as `unmapped` with a reason and a review state. Also cover remove, mark unavailable, and an edit during an in-flight reply. The tech lead owns the backend seam (E15 path).

**Done when:**
- Those checks pass on the base; the tech lead reviews the seam.
- Mid-session, a mapped new course is used by the next question in the same session, and a hash of untouched course rows is unchanged; an unmapped course shows "not linked to any skill yet" and why (JDG-18).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

## Status on 3 Dec

The mapper runs through the base's preview, apply, revert and replay pipeline. New courses can reuse existing skills and topics. The lab shows why a topic stayed unmapped and lets an admin mark it reviewed. Apply refreshes search vectors and rechecks the affected plans. The judge reset restores the seed and clears the course-change log. Replay is a separate action after a graph reload.

Removing or hiding a course preserves existing plans for students registered in it this semester. Other affected students are replanned. A reply already in progress finishes and carries `course_data_changed` in the API response.

The 59 course tests passed before the first base merge. After the gateway fix, the fresh comparison found the same 15 failures on the base and T106. The full API run on `7dff5928` had 1,089 passed, 16 failed, 4 skipped and 18 expected failures. The extra failure was `test_strong_beats_struggling`. The follow-up D1 runs on base `efb2f428` and T106 `36843cb2` each had six passes and reproduced the same simulation failure, with zero proven topics for both learners.

All 13 targeted checks passed after merging base `420052dc`. All nine course and reset checks passed on `329e4c6f` after adopting Reset-1 from base `efb2f428`. On `36843cb2`, one real provider call confirmed that the next answer in the same thread named the newly mapped `CSX90` as a semester-six course that teaches Big-O.

The tech lead still needs to review how the mapper uses E15 and confirm the in-flight reply and registration policies. T103's semester move is covered. Moving graph nodes beyond a semester change remains open.

## Database viewer boundary (T186)

The viewer handles edits to existing supported values. Use the course-change lab or API to add, remove or hide a
course, and the admin retirement control to take a question out of use. These paths validate the related records,
refresh readers and keep an audit trail. Raw row inserts and deletes bypass those operations.

**Replaces:** T063 (kept for history, marked superseded).

## Added by the tech lead (3 Dec): adding or deleting rows in the database viewer
T186 (merged into the base, `e85a3fbb`) makes **edits** made in the database viewer (Adminer, port 8080) reach the
next request: a student's profile, a score, a course name. It does **not** handle **new rows** (a brand-new course)
or **deleted rows** (a removed answer) made in the viewer. That part is yours to decide and, if needed, build here,
since this ticket already brings new courses through the course pipeline (PS §6, R-379).
- **Hint:** if you need to make calls on the admin side, ask tech-pm. They have worked a lot on the admin view in
  this repo.
- Where to look: `prototype/api/admin_edit.py` and T186's change-stamp check on the base (each request checks the
  edit queue); the report is on branch `wbs/6.11-viewer-edit-loop`.
