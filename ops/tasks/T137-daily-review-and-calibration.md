---
id: T137
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
replaces: [T067, T028]
assigned_by: product-lead
updated: 2026-12-03
---
# T137: Daily review, calibration and weak-to-checked capture

**Built (3 Dec):** pushed on `wbs/5.24-t137-daily-review` 85528e4f. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** The live review timing is the fixed ladder (D017). FSRS stays shadow until the real-review gate (04e §8).

**Do:**
1. Build the daily review and the weak-to-checked capture on the ladder (old T067).
2. Log every review so a fitted memory model is possible later (old T028).

**Done when:**
- The review queue comes from the ladder, every review is logged, and a replay reproduces it.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.15-daily-review`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T067, T028 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
