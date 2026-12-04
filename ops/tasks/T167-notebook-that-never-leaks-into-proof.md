---
id: T167
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
replaces: [T075]
assigned_by: product-lead
updated: 2026-12-03
---
# T167: Notebook persistence that never leaks into proof

**Built (3 Dec):** pushed on `wbs/5.21-t167-notebook` fd7af8a5, `wbs/5.31-t167-keep-notebook` 002b29f9. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** Notes are the student's. They never count as evidence (old T075).

**Do:**
1. Notebook block and version routes, saved per student.
2. A test shows note content never reaches proof or the engine.

**Done when:**
- Routes and tests are on the base, and the Notebook reads them.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.19-notebook`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T075 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
