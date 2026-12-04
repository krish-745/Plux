---
id: T109
type: task
owner: tech-pm
status: doing
stream: 2
plan: [B-1.2]
replaces: [T089, T090, T012]
links: [T143]
assigned_by: product-lead
updated: 2026-12-04
---
# T109: Port the agent and eval harnesses onto the base

**Why:** PLAN B-1.2. Merge-1 brought Codex's evals (cohort, invariants, metamorphic, bank readiness, proof quality) onto the base, and `evals/suites.py` holds both sides. Three packages are still outside: the Plux kit (`3.5-plux-evals`, 2 commits), T089's suite (21) and T090's judge/compare (28). One copy of each belongs on the base.

**Do:**
1. Fold the Plux kit once. Its collection fails on a missing `kg/seed/kg.seed.gz`; point it at the `seed_data/kg` loader. Tech-3 checks the case files.
2. Port T089's suite (`1edb26c1`) and adapter by path. Keep its non-green statuses: NOT_BUILT and SKIPPED never count as passing.
3. Port T090's judge and compare (`9754747e`) separately. Map its six call types to PRD §6.4's seven before claiming the grid is covered.
4. Compare tech-3's cohort donor (`9c1beab`: `evals/students`, `evals/cohort`, named in PLAN B-1.2 and not on the base) with the fixtures Merge-1 brought, and port only the missing paths. Nothing may import `experiments.prototype_1` (Merge-2).
5. Treat `2.2-cohort-150`, `2.2-harness` and `2.1-synthetic-profiles` as fixture data, not another runner.
6. Fake mode only. Live eval runs are not approved (N4).

**Done when:**
- `python -m evals` runs on the base.
- The Plux kit's code tier collects.
- T089's suite reports its NOT_BUILT rows as non-green.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.10-evals-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T089, T090, T012 (kept for history, marked superseded).

**Note 2026-12-04 (tech-pm), status → doing:** Built on `wbs/2.10-evals-on-base`, kept up to date with the base. **Review asked of the tech lead:** merge it at the next window.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** `wbs/2.10-evals-on-base` is already in the base (0 ahead); `python -m evals` runs on the base. **Not done:** the Plux kit's code tier still does not collect on the base: `evals/plux/spec.py` has no `RUNS` (3.5 had `RUNS = 3`) and `evals/plux/build.py` imports `graph_receipt`, which `graph.py` lacks. `python -m evals` ends with FAIL, cause not found; T089's NOT_BUILT rows not checked, so do not close this ticket. Plux kit parked by tech-pm's call; tech-3 to fix with the case files.

**Fixed 2026-12-05 (tech-pm orchestrator):** the FAIL cause: `evals/students/generate.py` wipes `hidden/*.yaml` and recreates it, which deleted the hand-kept T185 gold `hidden/distress_chat.yaml` (then "regenerating changed the output"), and three loaders treated that file as a student key (`KeyError: 'distress_chat'`). Fix on `wbs/2.10-evals-students-keep-gold-o` (6b41825d): the generator keeps it, the loaders skip it. `python -m evals` now ends PASS. Still open: the Plux kit collection (RUNS, graph_receipt) and T089's NOT_BUILT rows.

**Plux kit finding 2026-12-05 (tech-pm orchestrator):** the code tier cannot collect by adding one or two names. `evals/plux/` on the base mixes two lineages: `test_plux.py`, `run.py` and `spec.py` (3.5 kit: needs `RUNS`, `Adapter` in `port.py`) with `build.py`, `graph_cases.py` and `graph.py` (T197 lineage, as on `wbs/2.19-plux-eval-sets`: needs `graph_receipt`, `partition_requires`). Each fix exposes the next missing name (tried `RUNS`, `graph_receipt`, then `graph.py` from 2.19: next error `Adapter` from `port.py`). **Option for tech-3 / tech lead:** (a) keep the T197 lineage and drop or rewrite `test_plux.py` (recommended: it is the newer, hardened one), or (b) restore 3.5's whole `evals/plux/`. I did not pick. Nothing pushed for this part.
