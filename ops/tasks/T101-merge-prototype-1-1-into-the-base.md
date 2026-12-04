---
id: T101
type: task
owner: tech-lead
status: doing
stream: 6
approver: tech-pm
plan: [B-1.1, B-1.6, B-1.7, B-1.8, B-1.9, B-1.11]
replaces: [T061]
assigned_by: product-lead
updated: 2026-12-03
---
# T101: Close the merge gate after Merge-1 (prototype 1.1 and Codex into the base)

**Why:** PLAN B-1.1 is merged: on 2 Dec the tech lead merged `codex/prd-v2-eval-stack` (which holds 2.5's work and most Codex branches) into the base (merge `4acbef08`, tip `a25d2c3f`; DECISIONS §6 Merge-1 to Merge-7; `docs/backend/merge-audit-codex-2026-12-02.md`). The gate is still open.

**Do:**
1. B-1.6: both test suites green on the merged base (`prototype/api/tests`, `experiments/prototype_1_3/tests`).
2. B-1.7: fake-mode evals with no key spend: behaviour, memory, routing, journey, the egress test, the Adobe eight ([T140](T140-adobe-eight-case-suite-on-the-base.md)); no `.sqlite` file appears.
3. B-1.8: hand-diff Codex's `onboarding.py` against the base's blocked reply and `nearest_headroom`; run the five Codex tests now importing `prototype_1_3`.
4. B-1.9: check that `seed_data` vectors at `text-embedding-3-large@768` cover new and changed rows, and list what's missing. No row without a vector unless the gap is listed and the tech lead approves it. Embed only with the tech lead's yes (key spend).
5. B-1.11: ARCHITECTURE §2 and §7 list the routes the merge added (also in [T149](T149-finalise-the-whole-architecture-memory-first.md)), and the frontend owner type-checks `prototype/web` once `node_modules` exist.
6. After the gate (Merge-2): delete the legacy `experiments/prototype_1` copy once nothing imports it.
7. B-1.2 (tech-pm) starts now, in parallel: it depends only on B-1.1, which is merged ([T109](T109-port-the-agent-and-eval-harnesses-onto-the-base.md)).

**Done when:**
- One receipt bound to the base SHA lists: both suites' outcomes with database tests run, not skipped; the fake-mode evals with no `.sqlite` file; a fresh Compose health check; the onboarding diff and the five Codex tests; the vector gaps with the tech lead's approval; the `prototype/web` type check.
- No import of `experiments.prototype_1` is left, and the copy is gone.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T061 (kept for history, marked superseded).

## Status note (3 Dec)
- Done: merge-gate receipt (Q2, 1d3527bc), test triage (Q5, 88460c35), web type check 0 errors, seed-vector audit (SOL-D5, d8e4f57a). Open: T210 vectors (tech-1), the full suites.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
