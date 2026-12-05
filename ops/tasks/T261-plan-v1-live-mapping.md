---
id: T261
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T260]
assigned_by: tech-3
updated: 2026-12-05
---
# T261: Plan v1 maps the live plan onto the screen

**Why:** Plan v1 loads `plan/week`, `plan/semester`, `plan/past`, `plan-log`, `model`, but week days, semester timeline, past weeks and Version cards still show sample data. Put-back and object are local-only on purpose: posting a sample version number would change a real plan version.

**Do:**
1. Build the Version cards from `GET /plan-log` (version, what, why, can_put_back, status); then turn on the gated `putBack`/`objectTo` in `plan/v1/api.ts`.
2. Map live blocks to week days, semester courses to the timeline, past weeks to history.
3. "You're at" uses `model.topics[0]`; use the current step (`/today` step or `plan/week` blocks[0]).
4. No routes for exam date, electives, CGPA: ask the tech lead; leave GAP until then.

**Done when:** for S028 every Plan view shows API data; put-back and object post only live versions and the change shows in the plan log.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Plan v1 on eeb15e4e: Version cards from live plan-log with gated put-back/object, live week, semester, past weeks, CGPA and record from /record, You're-at from today's step. Open: SPI field, degree total credits, exam/elective routes.
