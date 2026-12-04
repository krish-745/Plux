---
id: T170
type: task
owner: product-lead
status: doing
stream: 1
approver: tech-lead
plan: [L.1]
replaces: [T073, T074]
assigned_by: product-lead
updated: 2026-12-03
---
# T170: Phase L: Board command runtime and lints

**Built (3 Dec):** pushed on `wbs/5.36-t170-board-runtime` 3ffff9ff. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; the tech lead on Board M2 proof identity, viewer-edit middleware on Board requests, and the scene caller budget.

**Why:** PLAN L.1 (`04b` A).

**Do:**
1. Backend Board command runtime and its lints, with code-drawn lessons, grading and a stock fallback (old T073). Codex lanes build it.
2. Adaptive Board interaction that never changes proof authority (old T074).
3. Lesson scene schema (old T008's second half).
4. The Board UI is built by the product lead with Claude.

**Done when:**
- The runtime's lints pass, a stock fallback renders with the model off, and proof is unchanged by Board actions.
- The stock set matches the decided count (10 in the PRD, 17 in `/mvp`; [T191](T191-feature-readiness-crosswalk.md)), each scene joins a base skill id, and answer keys never reach the browser bundle.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.16-board-runtime`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T073, T074 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
