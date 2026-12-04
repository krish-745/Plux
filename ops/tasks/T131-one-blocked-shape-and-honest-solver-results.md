---
id: T131
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
plan: [B-2c.3]
replaces: [T072]
assigned_by: product-lead
updated: 2026-12-03
---
# T131: One blocked shape for every impossible request, and honest solver results

**Built (3 Dec):** pushed on `wbs/5.11-t131-blocked-shape` 596cc880. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PLAN B-2c.3, O2. The rehearsal on the base showed two failures: an after-horizon request saves an empty plan with no typed blocker, and solver UNKNOWN is reported as infeasible.

**Do:**
1. Use one `blocked` shape (04h §2) for hours, credits, electives, CGPA floor and goals. Name the rule, offer the nearest valid option, change nothing.
2. Case 8 is `blocked` with the rule and the nearest option (O2's default).
3. Make `is_feasible` tri-state (`app/planner/solve.py`, `conflicts.py`), so QuickXPlain never treats a timeout as infeasible. Keep missing data and timeout as distinct typed outcomes.
4. Failing tests to start from: `rehearsal/adobe8` `af470b94` on the product lead's machine.

**Done when:**
- A test per kind passes on the base: rule named, nearest offered, nothing changed.
- Impossible, missing data and solver-unknown are tested separately; each saves zero changes, and a nearest option is offered only when the validator independently accepts it.
- The A8 after-horizon and solver-UNKNOWN tests pass.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.11-blocked-shape`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T072 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
