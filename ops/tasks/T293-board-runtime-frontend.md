---
id: T293
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T258]
---
# T293: The Board has no backend in the app

**Why:** Every lesson on the Board is a hardcoded stock scene (`frontend/src/scenes/stock.ts`). The backend `/api/board/*` (10 stock lessons, server-graded) sits behind `FUNDA_BOARD_RUNTIME` (off), with no model proposer passed to `mount_board(app)` and no frontend client. No branch has a Next.js client for it. Today now opens the Board for the live topic (`#board/<topic>`), but the Board can't resolve a KG topic id to a lesson. PRD v2: 03-experience §3.6 (BRD-10 to BRD-25), 04b Part A.

**Gaps:** turn the runtime on; pass an LLM proposer (gated on settings.models); one id map between KG skill ids and scene cards; write grades from `board_ask` to evidence (today they're local feedback); then a frontend client (tech-3 can build it once the routes are on v2-final).

**Done when:** a Today "Start" opens a Board session from `/api/board/sessions` for that skill, and an answer there shows up as evidence.
