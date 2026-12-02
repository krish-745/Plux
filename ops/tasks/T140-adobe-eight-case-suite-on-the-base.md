---
id: T140
type: task
owner: tech-pm
status: open
stream: 2
plan: [B-2e.1]
replaces: [T059, T058]
links: [T130, T131, T132, T121]
assigned_by: product-lead
updated: 2026-12-02
---
# T140: The Adobe eight-case suite on the base

**Why:** PLAN B-2e.1 and B-1.7. The evaluator runs these cases live. Merge-1 put `evals/adobe.py` and the case tests on the base, but the suite hasn't run there yet (merge audit §5).

**Do:**
1. Run, fix and keep a receipt: one suite under `evals/` (the merged `evals/adobe.py`). Each case starts from one snapshot of one student, applies one edit, saves it, reads it back, and checks the five invariants.
2. The product lead's Codex lanes fix fixtures that fail. Earlier evidence: `rehearsal/adobe8` `af470b94` (10 tests: A1 3/3; A3 and A8 failures reproduced), `195714df` (levers).
3. Cases 5 and 6 share a snapshot. Case 7 checks A→B→A with an unchanged evidence digest. Case 8 has missing-data and timeout controls.
4. Cases 2 and 3 report blocked until T121's rows exist.
5. Fake mode by default.

**Done when:**
- Prints pass, fail or blocked per case, the same result twice in a row, on the base with the database running.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.14-adobe8`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T059, T058 (kept for history, marked superseded).
