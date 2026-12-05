---
id: T265
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T256, T257]
assigned_by: tech-3
updated: 2026-12-05
---
# T265: Admin: live student rows and sample-only controls

**Why:** Admin lists live students (`GET /api/admin/students`) next to the two sample personas, and selecting one sets `funda.sid`. Live rows have one label line only, so readiness and change count show "—". Catalogue and time-machine controls are still sample.

**Do:**
1. Ask the tech lead for readiness and change count on `/api/admin/students`, or read them from existing routes.
2. Wire time-machine to `/api/admin/time` and catalogue to `/api/admin/course-changes` (T256), agreeing with the product lead which admin ships them.

**Done when:** every Admin control either calls a route or is marked sample on screen.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Admin on eeb15e4e: live readiness and change counts, live time machine, newest 30 model calls, every sample control labelled. Open (tech lead): /api/admin/status 500 (KeyError C028, main.py admin_status), lab.py newest-first patch in the ADMIN report.
