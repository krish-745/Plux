---
id: T260
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T259]
assigned_by: tech-3
updated: 2026-12-05
---
# T260: Today v2 shows live data, not only fetches it

**Why:** Today v2 loads `today`, `nudges`, `proposals`, `options` (first draft), but most of the screen still draws sample data.

**Do:**
1. Render `today.live.data.step` (title, why, minutes); today it comes from `stepOf(dials/scenario)`.
2. Waiting count and the Ask card: count and show all live proposals, not only `proposals[0]`; show the goal name for `change_goal` (from `GET /api/onboarding/options` goals), not the raw id.
3. Deck cards and week proof: agree a backend contract (none exists today), or keep sample and say so.
4. Exam dates: no route stores one (`/options/choose` takes `{choice: A|B, topic}`). Ask the tech lead for a route; buttons are local-only until then (GAP in `Rows.tsx`).

**Done when:** for S028 the step, proposals and counts on screen match the API; offline shows the sample.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Today v2 on eeb15e4e: live step, every live proposal with goal names, approve and decline awaited with a reason picker, nudges, live proof-day count. Still sample: deck, to-dos, packs, exams (tech lead's riff_pages routes now exist; wiring them is a follow-up).
