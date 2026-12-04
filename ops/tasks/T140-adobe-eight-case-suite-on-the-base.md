---
id: T140
type: task
owner: tech-pm
status: doing
stream: 2
plan: [B-2e.1]
replaces: [T059, T058]
links: [T130, T131, T132, T121]
assigned_by: product-lead
updated: 2026-12-04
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

**Note 2026-12-03 (tech-pm):** On `wbs/2.14-adobe8` after an independent Claude review: same result twice, 0 setup errors. Case 7 PASS. Cases 1, 2 and 3 are BLOCKED (live probes, not constants). Cases 4, 5, 6 and 8 FAIL. The harness forced the rejected d019 preset; it now uses the live preset (Merge-3). Needs: **tech lead**: three SQLite PRAGMA sites still run on Postgres under d019 (`engine.py:296,307`, `engine2/shadow.py:59`, `modeldoor/store.py:105,109`), and the score tests carry d019-only asserts (cases 5 and 6). **Levers owner**: the credits lever returns 503 unconditionally (`levers_router.py:186`), and there is no CGPA lever (cases 2 and 3). **Product lead**: S014 has no registered courses (case 8), the case 1 workload fixture, and the T130 offering fixture (case 4). **T121 owner**: credit, elective-slot and CGPA rows. **Tech-3**: pytest in the image or a test target, so the run needs no host mount.

**Note 2026-12-04 (tech-pm), status → doing:** `wbs/2.14-adobe8`: case 7 passes. Cases 1–3 need live probes and 4, 5, 6 and 8 fail. **Review asked of the product lead**, who runs the Codex lanes here: assign lanes for the failing cases.

**Note 2026-12-04 (tech-pm):** Pushed `wbs/2.14-adobe8` (e41e9601), base merged in. Cases 5, 6, 7 and 8 PASS, the same result twice, database running. Case 4: its test passes, but the case stays BLOCKED on T130's offering fixture. Cases 1, 2 and 3 stay BLOCKED on T121 rows and the missing CGPA lever. **Tech lead, please look:** case 8's goal-change endpoint now returns the 409 blocked answer (infeasible rules) and the 503 answer (planner timeout) instead of 422; that touches `engine.py` and `main.py`. Overlap check: one WARN (4 files under `prototype/` have no owning stream), no FAIL for this branch. Merge at the next window with the other eval branches (see the 4 Dec merge ask in `ops/handoffs/`).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Left: case 4 needs T130's offering fixture; cases 1-3 need T121 rows and the CGPA lever; case 8's 409/503 answer and three SQLite PRAGMA sites need the tech lead. Waits on: tech lead, tech-3 (nothing for tech-pm alone).
