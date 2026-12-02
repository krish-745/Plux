---
id: T144
type: task
owner: product-lead
status: open
stream: 2
approver: tech-pm
links: [T136, T143]
assigned_by: product-lead
updated: 2026-12-02
---
# T144: Proof-quality and adaptation hill climbs

**Why:** Mastery and Adaptation are 15% each. False Proven must be 5% or less (M-27). Codex's half-weight-repeat pilot cut false proofs but also cut genuine ones (58→26), so it isn't adopted.

**Do:**
1. Run the registered comparison: three seeds and two cohorts, with fixed proof pools, abstentions and checks per proof, then the sealed held-out set.
2. Adaptation: every lever returns a typed result, and the nearer-exam lever gets compared on identical fixtures.
3. Results go into `ops/insights/`. They never change the live rule without a §6 row (F4).

**Done when:**
- The comparison bundle is on the base and the insight is written.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.16-proof-climb`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.
