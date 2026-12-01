# Handoff to tech-1: your tracks for the one-day build (tech-pm, 2026-12-01)

Read `2026-12-01-tech-pm-one-day-plan.md` first (the base, merge windows, defaults and green line). Your stream is 4 (graph, retrieval, question bank). Your paths: `kg/*`, `seed_data/*`, `bank/*`, `kb/src/kb/retrieval.py`, `kb/src/kb/load.py`. You keep working on `wbs/4.1-knowledge-graphs` (it moved today: 931 generated questions, families, the gate, live ingest) and cut sub-branches from it, one worktree per track. Do not re-branch from the base. `prototype/` does not exist on that branch, so keep the retrieval code in `kb/src/kb/` where stream 4 already owns it. A thin router goes in `prototype/api/ground/` only after 4.1 lands on the base at W1 (tech-pm merges it). Trail #2.

## Track A: retrieval for the agent (task T051). Start here, it unblocks tech-3.
- `ground()` per `04d` §2: runs before the model with a 1.2 s budget; the embedding times out at 1 s and the word-only fallback still returns inside the budget (R-260, R-262, R-235).
- `find_nodes(..., lists=True)` returns the word and vector rank lists beside the fused one (04h §6 ask 1).
- `retrieval_events` table per 04h §5 (never the query text, a hash only).
- Expose it as the endpoints in the contract file (due in the first hour from tech-pm). Until then publish the Python signature in `docs/architecture/` and tell tech-pm. The code lives in `kb/src/kb/`; the router waits for W1.
- **Check:** word-only fallback returns in under 1.2 s with the embedding model off (test); recall at 768 dimensions measured again (the 92.9 and 88.1 bars in `04d` §9 were measured at 256 and are not valid here); the 50-row gold set runs and the result is posted as a trail finding.

## Track B: trust the bank (R-026, R-039, R-266, R-267, R-278)
- `trust` and `needs_figure` and `raw_difficulty` and `bank_version` columns, `bank_releases`, per 04h §5, as idempotent migrations.
- Run the G-EDGE (45 of 50 sampled `requires` edges sensible) and G-TAG (18 of 20) samples. Write the result into `ops/insights/`. Edges stay `proposed` until they pass.
- Reproducible release: rerun gives byte-identical output (your test already exists; keep it green).
- tech-pm adds planted-fault tests to the gates fixture. You do not need to.
- **Check:** the readiness table prints, per goal, how many topics have 3 or more machine-checked questions.

## Track C: items and hints (T047, T048)
- T047 continues from your `bank/families/` work: 20 pinned seeds pass, `solve` and `check` agree on 1,000 seeds, the network test fails closed.
- T048: **first confirm where the hints live.** The six `kg_questions.json` files on `wbs/4.1-knowledge-graphs` have no hint field. The whiteboard says one per question, the team says two, T048 says three rungs (R-034). Your `wbs/4.1-hints` batches (000 to 002 of 094 done this morning) are the work in progress: say in one line at the bottom of T048 which count they produce and when they land in the seed. Default until then: three rungs per T048, stored with the question and the bank version, leaks caught 10 of 10 on a planted-fault set.

## Track D: goal graphs and content (T034 B items, deep goals)
- Quant, Designer, Founder and the GATE route first (R-363, R-365, R-366, R-368), then the 35 anchored skills (R-354).
- T033 (minor and rule tables) is owned by tech-3, who is on the agent today. If the leads move it to you, it goes before this track: T044 (tech-2) waits on it.

## Order and merge
1. First hour: reconcile `wbs/4.1-knowledge-graphs` with the base. Today's trial merge of 4.1 into the base gave 59 conflicts: 43 in `seed_data/kg/`, 8 in `seed_data/vectors/`, 2 in `kb/tests/`, 2 in `kb/src/`, plus a few more. Both sides rewrote the seed as plain JSON at 768 dimensions. Take your side, regenerate, run the `kb` and prototype tests, and push the result so tech-pm merges it at W1. Then Track A.
2. Tracks B, C, D run in parallel after A's signature is out. Use a Haiku subagent for reading and sampling work.
3. Push at each merge window (W1, W2, W3; tech-pm writes the clock times in the plan). Anything not pushed by W3 is cut.

## Green line (P0 rows marked G for you in the plan): R-005 seed as plain files and reset, R-023 not checkable yet, R-026 trust status, R-027 coverage, R-039 needs-figure flag, R-047 bank quality per release, R-034 hints free on goal cards. Plus: the Track A check, the Track B check, the seed reconciled and merged.
## Ladder after green: T047 families, T048 hints (R-034 needs at least the three rungs on the demo goals' topics), then deep-goal content in the order above.

## Also today: Adobe's eight use cases (T057)
Adobe's evaluation list needs data from you for cases 2, 3, 4 and 7, and bank trust for 5 and 6. Read `2026-12-01-tech-pm-adobe-eight-use-cases.md` and task T057. T033 blocks cases 2 and 3 and has no active owner; the leads decide who takes it.

## Paste this into your session

```
I am tech-1. Run the team-ops start. Then read ops/handoffs/2026-12-01-tech-pm-one-day-plan.md and ops/handoffs/2026-12-01-tech-pm-to-tech-1-one-day.md on origin/main, and tasks T047, T048, T051 in ops/tasks/. Work in stream 4 paths only, plus the lane folder prototype/api/ground/. Keep working on wbs/4.1-knowledge-graphs and cut sub-branches from it, one worktree per track, run entire trail link to trail 2 when pushed. Do the seed reconciliation with the base first (59 known conflicts, all data files), then Track A. Send reading and sampling to Haiku subagents. Run /advisor opus at the start and before you call a track done. Write the check before the code. Never paste keys, student data or names; no Co-Authored-By lines. Push to the merge windows named in the plan.
```
