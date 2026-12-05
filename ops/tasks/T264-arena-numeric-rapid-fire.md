---
id: T264
type: task
owner: tech-3
status: review
stream: 7
approver: tech-lead
links: [T246]
assigned_by: tech-3
updated: 2026-12-05
---
# T264: Arena: numeric answers, rapid-fire, gate and quant

**Why:** Arena loads `GET /mock` and grades from `POST /mock/answers`, but drops numeric items (no typed input: 2 of 3 for S028) and has no rapid-fire, gate or quant controls. Its voice is scripted. A failed submit shows every live item as "Answer not shown" and scores 0.

**Do:**
1. Typed-answer input for numeric mock items.
2. Rapid-fire room on `/api/engine2/{sid}/rapid-fire/next|answer` (helpers exist in `mvp/arenaApi.ts`): show the live question, never post a pick on a sample question.
3. Gate and quant mock controls (`mock/gate`, `mock/quant`).
4. A clear message when submit fails (409 not ready, network).

**Done when:** a student can take a full live mock including numeric items, and one rapid-fire round, on the dev server.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).

**Note (5 Dec, tech-3):** Arena on eeb15e4e: typed numeric answers, rapid-fire, GATE and Quant rooms, past paper and practice desk on the tech lead's /arena routes, clear 409/network messages. Not proven live: GATE (off on stack) and Quant (no bank release).
