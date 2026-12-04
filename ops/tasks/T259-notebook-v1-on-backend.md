---
id: T259
type: task
owner: tech-3
status: open
stream: 7
approver: tech-lead
links: [T167]
assigned_by: tech-3
updated: 2026-12-05
---
# T259: Notebook v1 on the backend

**Why:** The Notebook riff (`frontend/src/riffs/notebook/v1`) is sample-only. Its contract (`GET /api/students/{sid}/notebook`, T167) has no route on the unified backend, so it was left out of the first integration draft.

**Do:**
1. Get the T167 route onto the base, or agree its owner and date with the tech lead.
2. Wire the riff through `frontend/src/api/client.ts` (`liveOr`, sample as fallback), an `api.ts` adapter next to the screen.

**Done when:** `/riffs/notebook/v1` shows live notebook entries for S028, and sample entries with the backend down.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).
