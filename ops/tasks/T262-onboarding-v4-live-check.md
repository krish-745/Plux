---
id: T262
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T150]
assigned_by: tech-3
updated: 2026-12-05
---
# T262: Onboarding v4: live check, live lists, save timeouts

**Why:** Onboarding v4 now finishes to a real student (U0005 in the test run), but the check never shows live questions: the bank serves `numeric` items (`options: null`), and the screen only renders MCQ, so it falls back to the sample bank and `finish` skips the check.

**Do:**
1. Render numeric (and msq) check items, or ask the backend for MCQ-only onboarding items.
2. Goals, sharpen and programme lists from `GET /api/onboarding/options` (live names; Higher studies, Finance, Civil services, Chemical, M.Tech are missing today).
3. Send grades and CGPA (`background.grades`, `cgpa` exist on the backend).
4. Add a timeout to every awaited save (only options loads have `within()`), so a slow backend doesn't stall the flow.

**Done when:** a curl and a browser run both finish with live check answers graded by `/check/answer`; a hung backend falls back within a few seconds.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Onboarding done on v5 (tech lead's wired version) on eeb15e4e: msq answers, grades card, timeouts on every call, errors shown, failed saves and check skip resent before finish. Waived: consent decline (backend refuses), ask/guide (product call).
