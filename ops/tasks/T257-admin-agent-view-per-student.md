---
id: T257
type: task
owner: tech-pm
status: open
stream: 6
approver: tech-lead
links: [T201, T164]
assigned_by: tech-lead
updated: 2026-12-04
---
# T257: Admin view of what the agent did, turn by turn, for one student

**Why:** The student page in `/admin` shows the conversation and lets you edit memory, but not what the Plux agent did
on each turn. Judges and we need to see it. The Board demo's "Under the hood" panel (`demo/board-1page`,
`prototype/api/demo_board.py` trace, `prototype/demo/board.html`) already builds this from the model call log.

**Do:**
1. On `/admin/students/{sid}`, a Turns tab: per turn, the tools the agent called with their arguments and results,
   the notes it used (note, page), memory read or written, the claim-check result, model calls with time and cost.
2. Read from the model call log (`llm.llm_calls`, which keeps system, messages and answer per call) and the agent's
   turn record; no new model calls. Reuse the demo's trace code where it fits.
3. Never show keys or environment values.

**Done when:**
- For a seeded student, one agent turn shows every tool call and model call, with full prompts behind a click, and
  the numbers match `llm.llm_calls`.

**Base:** `origin/wbs/6.4-unified-backend`. Merges through the windows with the tech lead's yes (E18).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (admin-ui):** Turns tab and `GET /api/admin/students/{sid}/turns` built on `wbs/6.51-t257-admin-turns` (d237cc79); `p1_tool_calls.result` column added. Verified against a fixture turn in the real DB: totals (calls, ms, tokens, cost) equal `llm.llm_calls` sums, tool call and full prompt load. Not verified: live agent turns (no key; LLM_FAKE logs fake calls but with no turn_id on this path), browser view (Chrome extension offline); typecheck clean.

**Update 2026-12-05 (admin-ui):** ported into the newer frontend on `wbs/3.50-t256-t257-frontend-port` (cut from tech-3's `wbs/3.14-integration`): Admin tabs "Course changes" (`#admin/courses`) and "Agent turns" (`#admin/turns`), live backend via `src/api/client.ts`. Vitest passes for both (5 + 2); `tsc` clean on these files; not rendered in a browser (this checkout lacks `@ui-sdk/react`, needs `pnpm install`). Needs the backend branches `wbs/6.50-t256-admin-courses` and `wbs/6.51-t257-admin-turns` merged into the unified backend first. Old console (`prototype/web`) versions stay as the fallback; this supersedes the "ships in /admin (prototype/web)" line. Playbook: `frontend/src/mvp/ADMIN-SCREENS.md`.

**Handoff 2026-12-05 (admin-ui), needs someone with a model key (product lead, or whoever holds the provider key):** the one open Done-when item is "one real agent turn shows every tool call and model call, and the numbers match `llm.llm_calls`". Built and fixture-verified, never run on a live turn. To close it: start the unified backend with the key set and `PLUX_CUTOVER=1`; send one chat turn for a seeded student (e.g. S028) with a `client_turn_id`; open `#admin/turns` (new frontend, branch `wbs/3.50-t256-t257-frontend-port`) or `/admin/students/S028` Turns tab (old console, `wbs/6.51-t257-admin-turns`); compare each model call's time, tokens and cost, and the totals line, with `SELECT * FROM llm.llm_calls WHERE turn_id = '<id>'`; confirm tool calls match `p1_tool_calls`. Known unknown: with `LLM_FAKE=1` the model-call rows are logged with no `turn_id`, so the turn's call list stays empty; check that a real call carries `turn_id`. Reassign this ticket's owner field to whoever takes it.

**Merge ticket 2026-12-05:** see T281 (backend `wbs/6.52-admin-t256-t257-backend`, frontend `wbs/3.50-t256-t257-frontend-port`).
