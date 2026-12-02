# Handoff: the one-day PRD v2 build plan (tech-pm, 2026-12-01)

**Clock (set 15:50 by tech-pm):** step zero pushed at about 15:45 (`wbs/2.5-prototype-1-1` d58d21c6, with the cohort, `experiments/prototype_2/`, tech-1's seed merge and the contract file). Merge windows: **W1 18:30, W2 21:00, W3 23:30** (IST). Push your lane branch 15 minutes before a window to be in it.

Draft for review. Not agreed until the leads say yes. One day of parallel work for four people: tech-1, tech-2, tech-3, tech-pm. Each person's tracks are in their own handoff, and each new tech task is a file in `ops/tasks/` (T050 to T055).

## What "done today" means

PRD v2 sizes its mechanism rows alone at about 25 engineer-days (`05c` §5c.7), and the 48 P0 rows have no estimates. Four people cannot finish all of v2 in one day. So there are three lines, and the leads decide the cut line; nobody cuts a feature on their own.

- **Green:** the P0 rows marked G in the table below. 31 of 48. These must pass their check by the last merge window, on a merged base that runs `docker compose up` from a clean clone with the egress test passing.
- **Ladder:** the P0 rows marked L, then each person's stretch list. Work down it until the day ends. Whatever is not merged by the last window is cut.
- **Not today:** the P0 rows marked N. Four rows, and they are the biggest cut (see below).

### The 48 P0 rows (`05` §5.2 to §5.5)

| Rows | Mark | Owner today | Note |
| --- | --- | --- | --- |
| R-001 clean-clone start, R-002 egress test, R-003 tested model in `.env.example`, R-004 LiteLLM pinned by hash | G | tech-pm | R-003 needs Q-MODEL default below |
| R-005 seed as plain files and reset | G | tech-1 (seed), tech-pm (reset check) | |
| R-006 150 students with hidden keys, R-008 style never changes the plan | G | tech-pm | cohort is on `wbs/2.2-cohort-150` |
| R-007 admin edits re-plan, R-036 admin clock | G | tech-pm verifies; tech-2 for the study-time lever | both exist in the admin on the base |
| R-010 side questions, R-011 not possible, R-012 timeout and 429 fallback | G | tech-3 | |
| R-040 persona block, R-041 abuse and disclosure, R-042 streaming | G | tech-3 | |
| R-013 same input same output on 150 | G | tech-2 and tech-pm | |
| R-020 rapid fire, R-022 fit band | G | tech-2 | |
| R-024 levels, R-025 fast-K proof, R-030 event schema v2, R-031 confidence tap | G | tech-2 | |
| R-023 not checkable yet, R-026 trust status, R-027 coverage, R-039 needs-figure flag, R-047 bank quality per release | G | tech-1 | |
| R-034 hints free on goal cards | G | tech-1 | T048 |
| R-050 lever suite, R-051 held-out sealed | G | tech-pm | |
| R-009 README scope, R-014 plain-word change cards | L | product lead | UI and words |
| R-046 model and effort picker, R-038 proactive to-dos (minimum) | L | tech-3 | to-dos need seed rows (R-125) |
| R-021 teach-a-junior opener (register: streams 1 and 5), R-028 timed mock places itself, R-029 re-diagnosis, R-048 cheap restart, R-032 Daily Deck, R-033 calibration stat, R-035 streak freezes | L | tech-2 | |
| R-053 judge presets (now eight: Adobe's use cases, T059) | G | tech-pm | moved up from the ladder: Adobe's list is what the evaluator runs |
| R-052 baselines and oracle share, R-054 README and video | L | tech-pm | R-054 is the last window |
| R-037 trail with the cup, R-043 Board runtime, R-044 focus tags drive the pointer, R-045 generated lessons | N | nobody | the Board and trail have no code on any branch and need the product lead plus Q-FRONT |

**The honest cut list for the product lead (their call, not ours):** R-037, R-043, R-044 and R-045 are not in anyone's day. They are the Board and the trail, which the PRD calls headline features. To keep them, a lead must add a person to them today (the design prototype's Board, holo pack and trail are on `wbs/1.3-holo-card`), or accept that the demo shows the MVP 1.1 screens instead. Beyond the table, the first things to drop from the ladder are voice, then the S3 memory rows, then the talk and roleplay lanes.

## What we found while auditing (fix these first)

1. **Task IDs.** T043 to T048 are already on main (tech-2: T043 to T046; tech-1: T047, T048). T042 exists twice: the product lead's plan-by-semester task on main, and tech-3's Plux evals on `wbs/3.5-plux-evals`. Proposal: tech-3's becomes T049 on their own branch (their file, their change). New tasks are T050 to T055.
2. **Two agent specs.** `docs/prd_v2/04i-endterm-agent-memory-context.md` (branch `wbs/6.3-prd-v2-agent-memory`, tech lead) says it wins over `04c` where they differ. It is not on main yet. tech-3 builds from 04c plus 04i and asks the tech lead before relying on a 04c line that 04i contradicts. That branch also edits `ops/streams.yaml` (one conflict with the change below; take both).
3. **Three starting points for the Professor:** the `professor/` package on `wbs/6.1-integration` (39 files; 04h §1 says v2 lives there), `prototype/api/professor.py` on the base, and the diverged copies on `3.1`, `3.5` and `6.5`. The 6.1 package ships its own server, its own `pyproject` and its own `student_profiles` table (programmes cse and aids only). Porting it whole would give us two backends and two students tables. **Deciding rule for tech-3, in the first 30 minutes:** lift the modules we need (agent, context, memory, checker, the LLM door) as a library into a lane folder under `prototype/api/plux/`, use the base's one students table, and leave the 6.1 server and student migration behind. If that costs more than an hour, extend `prototype/api/professor.py` instead, and fix 04h §1 in the same commit.
4. **Branches that sit on top of `3.1` come in by path, never whole.** The trial merge into the base today gave 77 conflicts for `6.5` and 75 for `3.5`, the same as `3.1`. tech-3 brings their harness over with `git checkout origin/wbs/3.5-plux-evals -- evals/plux/`. `6.5` (tech lead's course-change pipeline) lands by path or by the tech lead.
5. **`4.1` has moved today** (931 generated questions, families, gate, live ingest). The trial merge of `4.1` into the base is now 59 conflicts, not 22: 43 in `seed_data/kg/`, 8 in `seed_data/vectors/`, and 4 in `kb/`. tech-1 keeps working on `wbs/4.1-knowledge-graphs` and does the reconciliation in the first hour (see tech-1's handoff).
6. **Hints are in progress, not in the seed yet.** `wbs/4.1-hints` (tech-1, today) is generating them in batches with Haiku (batches 000 to 002 of 094 done). The six `kg_questions.json` seed files carry no hint field yet. The whiteboard says one hint per question, the team says two, and T048 specifies three rungs (R-034). tech-1 confirms the count and says when the batches land in the seed. Default until then: T048's three rungs.
7. **Duplicate decision ID.** `overlap-check` also reports a second D007 (`D007-revert-d006-ocr-route`) on `3.1`, `3.5` and `6.5`. It only matters if `ops/decisions/` comes over by path; renumber it first.
8. **PRD v2 dates are all in the past.** Do not read slice dates as a plan.

## One base, one daily rhythm

- **Base:** `wbs/2.5-prototype-1-1`, the only branch that runs end to end. Step zero is tech-pm's, in this order: commit and push its uncommitted work after looking at each file, then merge `wbs/2.2-cohort-150` (1 conflict, `evals/__main__.py`) and `wbs/5.1-research` (3 conflicts). The base has neither the 132-student cohort nor `experiments/prototype_2/` today, and tech-2's first runs need both. Nobody starts from the base until step zero is pushed. Branches `wbs/<stream>.<package>-<slug>`, one worktree per track. Exception: tech-1 stays on `wbs/4.1-knowledge-graphs` and its sub-branches (`prototype/` does not exist on that branch). Link each branch with `entire trail link` when it is pushed: tech-1 trail #2, tech-2 trail #3, tech-3 trail #6, tech-pm trail #5.
- **Lane folders** inside `prototype/api/`, so lanes never edit the same file: `plux/` (tech-3), `ground/` (tech-1, a thin router added after 4.1 lands on the base at W1; the retrieval code itself stays in `kb/src/kb/`), `engine2/` (tech-2). Persona file `persona/plux.md` (tech-3). Each lane adds one `include_router` line to the shared app file; tech-pm resolves any conflict there. `ops/streams.yaml` has no entry for these paths today, so this ops commit adds them (`prototype/api/plux/*` and `persona/*` and `evals/plux/*` to stream 6, `prototype/api/ground/*` to stream 4, `prototype/api/engine2/*` to stream 5). `prototype/web/*` is left unmapped for today: tech-pm owns the base frontend edits and the wiring check. Until that merges, `scripts/overlap-check.sh` does not see these paths, so do not treat it as protection for them.
- **Contract freeze, first hour (tech-pm):** `docs/architecture/v2-contracts-2026-12-01.md`, created today by T054. It lists endpoints only, built from the calls the frontend makes (`prototype/web/lib/api.ts`, `use-api.ts`); tool schemas and tables stay in `04h-contracts.md`, the one source of truth. Until it lands, work on things that don't need it: the seed reconciliation, G-EDGE/G-TAG, the T045 and T046 runs, the claim-validator set, the egress test.
- **Merge windows W1, W2, W3.** tech-pm sets the clock times in the first hour and writes them here: W1 18:30, W2 21:00, W3 23:30 (IST). Each window: pull every pushed lane, merge in the order below, run `scripts/overlap-check.sh`, the lane tests, and one smoke run of the app. From W2: the egress test. At W3: a clean-clone `docker compose up` (amd64 and arm64 both built, 04g §5), the image size against 5 GB, `scripts/anonymity-check.sh`. If a window fails, revert that merge, tell the owner, keep the base green.
- **Merge order each window:** data and docs first (tech-1), then engine (tech-2), then the agent (tech-3), then admin and evals (tech-pm).
- **PRD shortcomings fix** is expected in about 2 to 3 hours. Re-pull main when it lands.

## Defaults for the open questions (so nobody waits on a lead)

Each is "default, a lead can overturn", from `10-decisions-and-questions.md` §10.3.

| Question | Default today | Whose call to overturn |
| --- | --- | --- |
| Q-FRONT: which frontend is judged | MVP 1.1's `prototype/web` and API as the base; the design prototype's Board, holo pack, avatar and trail are ported in later | product lead and tech lead |
| Q-ENGINE: v2 on prototype 2's engine | Yes, in shadow. It switches on only if tech-2's T046 table meets the e12 bar (false Proven at most 5%) | tech lead |
| Q-UNIT: prove on practice units | Yes, as an interim; micro-skills stay visible | tech lead, tech-1 |
| Q-MODEL: exact model ids | GPT 5.x with at least 200K context; confirm `openai/gpt-5.6-luna` with the start-up probe; the id lives in `.env`, never in code | tech lead |
| Q-HINT: points for hints | Hints free on goal cards; points only on optional cards | product lead |
| Q-FAMILY: item families path | `bank/families/` is stream 4's | tech-1 |

## What only the leads can decide today

Who takes T033 (minor and rule tables): it blocks two of Adobe's eight cases (credits and elective slots, CGPA threshold). The cut list above, whether T033 (minor and rule tables, owner tech-3) moves to tech-1 now that tech-3 is on the agent (T044 waits on it), and the Advanced-level conflict in T045. tech-pm asks them once, in one message, and nobody waits.

## Pre-mortem: it is the end of the day and this failed. Why?

| Likely cause | Cheapest fix |
| --- | --- |
| tech-pm is the bottleneck (four merges, contracts, evals, Docker) | Green for tech-pm is short (see their handoff); everything else is ladder; use Haiku for reading and test runs |
| Two lanes changed the same file | Lane folders, plus `overlap-check` once the new `streams.yaml` lines are merged |
| tech-3 lost the morning choosing a Professor | The decision rule above, in 30 minutes |
| The seed reconciliation ate the first window | tech-1 does it in the first hour, with 59 known conflicts all in data files |
| The base broke and nobody noticed | One smoke run every window, revert on red |
| Docker left to the end and failed | W2 builds the images; W3 only rechecks |
| Real-model eval spend with no budget | Fake mode by default; `--live` only with the tech lead's yes |

## What I trust least

The effort guesses. Only some rows have day sizes, and the agent track is the biggest. If tech-3's skeleton (R-256, R-269) is not running by W1, the green line moves and the cut list above gets longer. I also counted P0 rows from the PRD register, not from a status check, so some "G" rows may already be done on a branch.
