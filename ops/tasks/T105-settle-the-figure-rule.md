---
id: T105
type: task
owner: tech-lead
status: open
stream: 4
approver: tech-1
links: [T103]
assigned_by: product-lead
updated: 2026-12-02
---
# T105: Settle the figure rule (R-039) and its regression set

**Why:** `e9a6d702` hides 1,093 figure questions and adds prototype failures. v34 (`eae1d07e`) accepts a written description and brings 632 back. T054 is held on this decision.

**Do:**
1. Decide whether a written figure description satisfies the figure gate.
2. Reconcile the regression list: the status note says 4 failures and T054's window note says 5.
3. Record the decision as a DECISIONS §6 row.

**Done when:**
- The §6 row exists, and the named regression tests pass on the base with the T103 release.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
