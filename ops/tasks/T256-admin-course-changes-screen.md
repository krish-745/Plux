---
id: T256
type: task
owner: tech-pm
status: open
stream: 6
approver: tech-lead
links: [T164, T186, T153]
assigned_by: tech-lead
updated: 2026-12-04
---
# T256: Admin screen for course changes: add, edit, move to another semester

**Why:** A judge must be able to change course data at runtime (DECISIONS E15). The backend is built and on the base
(`prototype/api/course_changes.py`, mounted at `/api/admin/course-changes`: check, preview, apply, revert, re-embed),
but no admin page calls it (no `course-changes` reference anywhere in `prototype/web`). Today the only ways in are the
raw API and Adminer.

**Do:**
1. In the `/admin` console (`prototype/web`, Change group), add a Courses screen: add a course, edit a course
   (credits, prerequisites, syllabus text), move a course to another semester.
2. Every change goes preview first: the checks' result, the mapped skills and any unmapped ones, and which students'
   plans would change and how. Then Apply, with the receipt shown, and Undo (revert) on the same screen.
3. Read and write only through `/api/admin/course-changes`; no logic in the page.
4. A reset still clears every course change (Reset-1).

**Done when:**
- A course added, edited and moved from the screen shows in the next plan of an affected student, and Undo restores
  the plan; each step is in the admin edit log.
- The product lead's frontend tracks the same screen as `#admin/catalogue` (`frontend/src/studio/status.json`, design
  partial, wiring sample): agree with the product lead which admin ships it, so it isn't built twice.

**Base:** `origin/wbs/6.4-unified-backend`. Merges through the windows with the tech lead's yes (E18).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (admin-ui):** `/admin/courses` built on `wbs/6.50-t256-admin-courses` (5f311547), ships in /admin (prototype/web); #admin/catalogue links to /admin/courses. API run on the real DB: add, move, skill+prerequisite, material and data edit all preview, apply and undo (newest first); Reset-1 clears course changes. Open: course changes write no admin edit-log row (log count stayed 0); a new course shows in an affected student's plan, but undo did not restore a plan snapshot byte for byte (check plan-version fields); browser click-through not run (Chrome extension offline); typecheck clean.

**Update 2026-12-04 (admin-ui):** edit-log gap fixed on `wbs/6.50-t256-admin-courses` (apply and undo now write a `p1_admin_edits` row, source `course-changes`; verified: log count 2 after one apply and one undo). Undo check: plan content is identical after undo; only the plan `version` counter moves (6 to 8, one re-plan each way), so undo restores the plan. Only the browser click-through stays open (Chrome extension offline). Merge-ready apart from that.

**Update 2026-12-05 (admin-ui):** Done-when now shown through the API on the real DB, student S028: credits edit CSX06 4.5 to 5.5 (semester 3 total 21.0 to 22.0), undo restores; move CSX14 semester 4 to 6 re-plans S028 (plan v67, CSX14 in semester 6), undo puts it back in 4. Gaps for the tech lead: (1) a move to a semester the course is not offered in (CSX14 is even-only; move to 5) applies the catalogue change but the students' re-plans fail with `RulesInfeasible` and keep the old plan, and the apply took about 420 s (solver timeouts); preview does not warn about this. (2) Failed re-plan errors are not stored in the edit log. Browser click-through still not run (Chrome extension offline).

**Update 2026-12-05 (admin-ui):** ported into the newer frontend on `wbs/3.50-t256-t257-frontend-port` (cut from tech-3's `wbs/3.14-integration`): Admin tabs "Course changes" (`#admin/courses`) and "Agent turns" (`#admin/turns`), live backend via `src/api/client.ts`. Vitest passes for both (5 + 2); `tsc` clean on these files; not rendered in a browser (this checkout lacks `@ui-sdk/react`, needs `pnpm install`). Needs the backend branches `wbs/6.50-t256-admin-courses` and `wbs/6.51-t257-admin-turns` merged into the unified backend first. Old console (`prototype/web`) versions stay as the fallback; this supersedes the "ships in /admin (prototype/web)" line. Playbook: `frontend/src/mvp/ADMIN-SCREENS.md`.

**Update 2026-12-05 (admin-ui), tech-lead items:** `wbs/6.50-t256-admin-courses` (now a second commit) makes the preview warn when a move pushes a semester past the 32 contact-hour cap per programme (CSX14 to semester 5: 34 h, warns; to semester 6: no warning, and that move re-plans), and the edit log now keeps failed re-plan errors. Correction to the earlier note: the failure for CSX14 to semester 5 is the contact-hours cap, not odd/even offering. The slow apply (about 420 s) is the solver timing out per student on infeasible re-plans; the warning is the mitigation, no solver change made. Not run: a full apply of an infeasible move to see the stored errors; new-frontend build (needs `pnpm install`, free RAM was 2.8 GB, under the 4 GB rule).

**Merge ticket 2026-12-05:** see T281 (backend `wbs/6.52-admin-t256-t257-backend`, frontend `wbs/3.50-t256-t257-frontend-port`).
