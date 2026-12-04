---
id: T134
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
replaces: [T065]
assigned_by: product-lead
updated: 2026-12-03
---
# T134: Move academic logic out of the frontend into the engine

**Built (3 Dec):** pushed on `wbs/5.18-t134-engine-academic-routes` 46feeef4. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** `/mvp`'s `adminLab.ts` computes feasibility, goal switch, readiness and coverage, fastK and levers in TypeScript. The frontend is a window; the engine decides (E1).

**Do:**
1. Give each function a route on the base backed by the engine, with a test.
2. The proof rule is D017's (F4); D019's fast-K isn't in this build. The screen shows the engine's rule, not its own.
3. Turn the review's frontend findings into backend tests: cross-persona goal import, the 50→100 readiness jump, count-only fastK, one-question proof, a false "first plan ready".
4. Codex writes the backend routes, contracts and tests only, never `frontend/`. Removing the TypeScript decisions from `/mvp` is [T162](T162-wire-mvp-to-the-backend.md) (product lead with Claude).

**Done when:**
- Each function has a route, a published contract and a test on the base, ready for T162 to switch to.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.13-engine-routes-for-mvp`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T065 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
