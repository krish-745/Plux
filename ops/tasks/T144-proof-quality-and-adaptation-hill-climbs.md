---
id: T144
type: task
owner: product-lead
status: doing
stream: 2
approver: tech-pm
links: [T136, T143]
assigned_by: product-lead
updated: 2026-12-03
---
# T144: Proof-quality and adaptation hill climbs

**Built (3 Dec):** pushed on `wbs/5.45-t144-adaptation` 8faf9411, `wbs/5.34-proof3-eligible-evidence` ad8b5f4a. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; the full T144 rerun (FP-8 verdict) and the tech lead's call on reason-code compatibility and the nearer-exam boundary.

**Why:** Mastery and Adaptation are 15% each. False Proven must be 5% or less (M-27). Codex's half-weight-repeat pilot cut false proofs but also cut genuine ones (58→26), so it isn't adopted.

**Do:**
1. Run the registered comparison: three seeds and two cohorts, with fixed proof pools, abstentions and checks per proof, then the sealed held-out set.
2. Adaptation: every lever returns a typed result, and the nearer-exam lever gets compared on identical fixtures.
3. Results go into `ops/insights/`. They never change the live rule without a §6 row (F4).

**Done when:**
- The comparison bundle is on the base and the insight is written.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.16-proof-climb`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
