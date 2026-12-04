---
id: T143
type: task
owner: tech-pm
status: doing
stream: 2
plan: [B-3.6]
replaces: [T055, T013]
links: [T109, T164]
assigned_by: product-lead
updated: 2026-12-04
---
# T143: One eval registry and one result bundle on the base

**Why:** PRD §6.9 wants one mechanism map (`python -m evals mechanisms`). Three registries compete today, and one aggregate says PASS while a lever is NOT_IMPLEMENTED.

**Do:**
1. One registry; `python -m evals lab` and `mechanisms` call it.
2. Fail closed: FAIL, NOT_BUILT, NOT_IMPLEMENTED, SKIPPED and missing labels on a required gate all make the aggregate non-green.
3. Every run writes a JSON bundle, a short scorecard and a manifest: base SHA, suite IDs, fixture hashes, call type and model, cost, numerator and denominator.
4. The held-out set stays sealed (hash only). The leads reconcile the register's 120 dev / 30 held-out with the built 132 / 30 before any number counts.
5. The admin eval lab reads this bundle ([T164](T164-admin-and-eval-lab-reads-the-bundle.md)).
6. Held-out run and final numbers at harden time (PLAN B-3.6).

**Done when:**
- One command writes the bundle on the base, and a planted NOT_IMPLEMENTED turns it red.

**Added 2 Dec (product lead, PRD `10b`):** add the rule-aware baseline (catalogue retrieval, the rules and a plain heuristic ranker, no model) as a fourth column beside ours, plain model and no model, with fixtures frozen before tuning, and a per-tier outcome table: expected against observed, valid/invalid/partial counts, diagnostic burden, judge-task success, latency and cost (R-389, R-052).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.15-eval-registry`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T055, T013 (kept for history, marked superseded).

**Note 2026-12-03 (tech-pm):** Built on `wbs/2.15-eval-registry` (one registry, a fail-closed bundle, 22 tests). Needs **both leads**: the register says 120 dev / 30 held-out, but 132 / 30 is built. Pick one before any T143 number counts.

**Note 2026-12-04 (tech-pm), status → doing:** Built on `wbs/2.15-eval-registry` (22 tests). **Decision asked of both leads:** 120 or 132 dev items. tech-pm then merges it.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Left: one choice, 120 or 132 dev items. Waits on: both leads; tech-pm merges right after.
