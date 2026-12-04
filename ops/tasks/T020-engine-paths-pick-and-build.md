---
id: T020
type: task
owner: tech-2
status: superseded
superseded_by: [T107]
stream: 5
feeds: [1, 2, 4, 6, 7]
assigned_by: tech-pm
links: [T010, T007, T008, T014, D009, D010, D013, D015]
updated: 2026-11-14
---
# T020: Test every engine path, pick the pipeline by the scorecard, then build it on the real graph and gateway

> **Superseded on 2 Dec 2026 by [T107](T107-port-engine2-onto-the-base-in-shadow-off-by-default.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why.** Personalisation, Adaptation and Mastery are 45% of the score (`docs/PS.md` section 7). T010 compares one slot at a time. The slots interact: the mastery model decides when adaptation fires, and adaptation decides what personalisation re-plans. So we test whole paths through the engine, combinations included, score them with one agreed scorecard, and build the winner. The plan behind this task is `evals/plans/4c-engine-master-plan.md` (on `wbs/2.2-harness`; cited below as **MP §n**).

**Lead check.** tech-pm assigned this. Cross-stream tasks need a lead (team-ops), so the tech lead confirms two things before phase 3: the 15 Nov cut (MP §9) and the scorecard (MP §14). Phases 1 and 2 can start now; they extend T010 and change no decision.

## Phase 1: run the paths (combinations, in three rounds)

The full cross of every arm is about 17,500 combinations, too many to run or explain. So run three rounds, each narrower than the last.

| Round | What | Arms | Size |
| --- | --- | --- | --- |
| **1. One slot at a time** | Each slot's arms against its baseline, every other slot on its default. This is T010 | R1 a–e (MP §5.1), parse arms; A1 a–g + weight ablation + threshold sweep (§7.1); A3 a–e (§7.2); A2 a–d (§7.3); A4 a–e (§6.1); A6 a–e (§6.2) | about 35 runs |
| **2. Finalists crossed** | The top 2 per slot from round 1 (scorecard winner + runner-up), crossed in full, to catch interactions. Example: does the A1 winner make A4's T2 fire less, so a different A4 wins? | 2 × 2 × 2 × 2 × 2 × 2 (R1, A1, A3, A2, A4, A6) | 64 runs |
| **3. Named pipelines** | The four end-to-end pipelines, plus the best path from round 2 as a fifth | P-A Rules, P-B Classic, P-C Frontier, P-D LLM-led (MP §4); P-best from round 2 | 5 runs |

**Run rules (same as T010):**
- The same harness version for every run, recorded with its commit.
- At least 3 seeds per run.
- All 63 students, plus the three personas.
- 6 simulated weeks, with the strong vs weak mid-semester quiz for each persona (PS section 7, "Demonstrating adaptation").

**Which harness to use:**
- **Today, on sim-1** (one-leaf cards): A1, A2, A3 and A6.
- **On sim-2** (prerequisite links, leaf truth): graph-backed A1, A3-d and A4's T2. tech-pm builds sim-2 (MP §3.3, §13). Until it lands, run those on sim-1 and mark the result `sim-1 only`.
- **Cross-simulator check:** rank A1 and A3 on two simulators. A winner on only one is not a winner (MP §3.3).
- **LLM arms** (R1 a, b, d; parse; P-D) need a key and a call budget. Ask the tech lead. Until then, mark them `not run: no key`. Never fake a number.

**Three or more different goals (PS section 6.1).** Paths must run for at least three dissimilar goals. Today only SDE and AI have topic maps (MP §15). Score on what exists, mark it `2 goals`, and file the gap to stream 4 and the product lead (see "Files to the owners" below).

## Phase 2: score, report, share

1. **Results.** For each round, write a results file in the format the docstring of `evals/scorecard.py` gives:
   - one file per slot in round 1 (`stage` is the slot's stage);
   - one file each for rounds 2 and 3, with `stage: all`.

   Each arm carries a `complexity` rank, so near-ties go to the simpler arm. Report every gate metric you can. An unreported gate makes the result provisional.
2. **Score.** Run `python -m evals.scorecard <results.json>` from a `wbs/2.2-harness` checkout. Weights and gates come from `evals/plans/scorecard.yaml` and are not changed per run. If you think a weight is wrong, say so in the report; tech-pm changes the file.
3. **Report.** One page per round in `ops/insights/I-5nn-<slug>.md`, in the T010 format:
   - question, strategies, setup (harness commit, seeds, n, model), results table and cost;
   - **3 worst cases**, and a recommendation with its confidence;
   - **the scorecard output pasted in**, including any `leads' call` flips.
4. **Share.** Post each report on stream 5's trail (#3) as `entire trail finding`, and on stream 2's trail (#5) for tech-pm. Add a row to the "Open questions" table in `ops/status.md`, owner "tech lead, product lead", linking the round-3 report. Nobody is messaged; people see it when they open a session.

## Phase 3: propose the final pipeline

1. Write `ops/decisions/Dnnn-engine-pipeline.md` as **proposed**. It names the winner of every D009 EXP slot (or "baseline, no clear winner"), with a link to its report.
2. Give one paragraph per stage on why it won, written so it can go straight into the technical write-up (PS section 6.4: learning, planning, solving).
3. Settle or list the drift in MP §10: the `next_step` order, the struggle rule, which `plan()` is used, the card ids, and the RA4KT citation.
4. The tech lead says yes or no. Anything that changes what the student sees also goes to the product lead: the pass bar's strictness, the failing-leaf rule, and the order of `next_step`.
5. Once it's agreed, update D009 section 4 and record it with `entire brain remember`.

## Phase 4: build it, wired to what the other streams have running

Build only inside stream 5's paths (`engine/`, `app/planner/`, `app/validator/`, `experiments/`). Everything else goes through the interfaces below. A change needed in another stream's paths becomes a task for its owner.

| Piece | Do | Interface and owner |
| --- | --- | --- |
| Engine functions | Build `update_mastery`, `schedule_review`, `adapt`, `struggle` and `forecast` with the D010 signatures, porting the winners from `experiments/prototype_1/`. `plan()` is the R1 winner. Port the ordinance caps, half credits and the DE-as-elective fix from `macro.py` if `app/planner` wins | D009 §4, D010; `ProfessorTurn_integration_v1.md` §4.3 lists the interim stand-ins |
| Engine stays pure | No LLM call, no DB session, no wall clock inside the engine. `engine` must import without SQLAlchemy, so move the validator behind an interface | D009 §1; finding in MP §3.2 |
| Knowledge graph | Read courses, leaves, `requires`, `tests` and `difficulty_weight` from `kg_nodes`/`kg_edges` with recursive SQL. Read the ME graph too, once T015 lands. An optional NetworkX read cache is reloaded on `kb_changed` | Stream 4 (tech-1): `kg/SCHEMA.md`, `kb/migrations/004_graph.sql` on `wbs/4.1-skill-graph`; D013; D014 and `kg/me` on `wbs/4.2-me-graph` |
| Catalogue and rules | Rules as data: offerings, caps, CGPA, prerequisites | Stream 3 (tech-3), T009 |
| LLM (through LiteLLM only) | Only goal and rule parsing and the "why" text, through the one gateway at `app/llm/`, which reads `LLM_MODEL`, `LLM_API_KEY` and `LLM_API_BASE` from the environment. No model names in code. A template fallback when the model is off | Stream 6 (tech-lead), T008; tracing D015, T016 (`wbs/6.1-llm-tracing`); PS section 5 |
| Store | Evidence, Change and plan versions, through stream 7's Alembic chain; half credits in the plan schema | Stream 7 (tech-3), T014; D009 §6 |
| Professor turn | The engine is called by the turn; `next_step` facts feed the reply's claim check | Stream 6; `ProfessorTurn_v1.md` on `wbs/2.3-architecture-v1` |
| Evals | The harness imports `engine/` through `ENGINE_PATH` and never copies it | Stream 2 (tech-pm): `evals/adapters/engine.py` |

Build in the D009 slice order:
- **slice 2** (one week adapted, 23 Nov): `adapt` for all 11 events, plus `check`;
- **slice 3** (one semester converged, 29 Nov): `plan` with the solver, plus `forecast`.

## Done when

- [ ] All three rounds have a report in `ops/insights/` with its scorecard output pasted in, posted on trails #3 and #5.
- [ ] `ops/decisions/Dnnn-engine-pipeline.md` is agreed by the tech lead, and D009 §4 names every EXP winner.
- [ ] The winning functions are in `engine/` with D010 signatures, and `pytest -q engine/tests` passes.
- [ ] `ENGINE_PATH=<checkout> python -m evals` on `wbs/2.2-harness` reports M-03, M-05, M-06, M-07 and M-09 as numbers, not "not wired". The targets are 100%, 0, 100%, ≤ 12 and 11 of 11.
- [ ] The scorecard's gates all pass for the built pipeline on the 63 students. Any gate that can't be measured yet is listed with what it needs.
- [ ] It runs on stream 4's real CSE graph and through the T008 gateway with `LLM_MODEL` unset (template path) and set (live path).

## Dates

| When | What |
| --- | --- |
| 15 Nov, 23:00 | Round 1 for the MP §9 cut (A1, A3, A2 on sim-1; R1-c from `app/` tests), as the T010 reports |
| 17 Nov | Tech lead picks the T010 winners (unchanged) |
| 21 Nov | Rounds 1 (rest) to 3 done, on sim-2 where needed; reports shared |
| 22 Nov | D-proposal for the final pipeline |
| 23 Nov / 29 Nov | Build: slice 2, then slice 3 |

Split anything over a day into its own task (team-ops).

## Files to read, in this order

| File | Branch | Why |
| --- | --- | --- |
| `evals/plans/4c-engine-master-plan.md` | `wbs/2.2-harness` | Every arm, its source and its metric. Each section ends with a plain-words summary |
| `evals/plans/scorecard.yaml`, `evals/scorecard.py`, `evals/tests/test_scorecard.py` | `wbs/2.2-harness` | Gates, weights, the winner rule, and the results-file format |
| `evals/README.md`, `evals/sim/`, `evals/events.yaml`, `evals/measures.py`, `evals/adapters/` | `wbs/2.2-harness` | The simulator and its limits, ADP-01 to 11, the measures, and how students reach the engine and the prototype |
| `experiments/prototype_1/full_pipeline_detailed.md` | main | What is built, prototyped and proposed, with every number |
| `ops/tasks/T010-strategy-experiments.md` | main | Experiment IDs, report format, run rules |
| `ops/decisions/D009-backend-workflow.md` | main | Engine names, EXP slots, who decides what |
| `ops/decisions/D010-cards-and-engine-interfaces.md`, `engine/`, `app/`, `experiments/prototype_1/`, `wbs/5.1-research:docs/reading/adaptation_implementation.md`, `wbs/5.1-research:docs/reading/implemented_architecture.md`, `wbs/5.1-research:docs/LLM_VS_DETERMINISTIC.md` | `wbs/5.1-research` | Your own code and notes |
| `wbs/2.3-architecture-v1:docs/architecture/ProfessorTurn_integration_v1.md` §4, `wbs/2.3-architecture-v1:docs/architecture/deep/3-learning-planning-adaptation.md` | `wbs/2.3-architecture-v1` | Engine records, interim functions, the event flow (proposals) |
| `kg/SCHEMA.md`, `kb/migrations/004_graph.sql`; `kg/me/` | `wbs/4.1-skill-graph`; `wbs/4.2-me-graph` | The graph you read |
| `ops/tasks/T008-one-llm-gateway.md`, `T014`, `T015`, `T016` | main | The gateway, half credits, the ME graph, tracing |
| `docs/PS.md` sections 5 to 7 | main | The rubric and the hard constraints every arm must keep |

## Files to the owners (open these as tasks or notes)

- **Stream 4 and the product lead:** topic maps for two non-CS goals, for example higher studies and civil services, so paths run on three dissimilar goals (PS section 6.1). One card list with one id scheme (MP §10).
- **Stream 6 (tech-lead):** an LLM key and a call budget for the LLM arms. A table of context size per LLM call (PS section 5; MP §15).
- **Stream 2 (tech-pm):** sim-2 by 18 Nov. M-14 to M-16 in `evals/measures.py`.

## Notes
- 2026-11-14 tech-pm: cross-check of rounds 1 to 3 and A4 in `evals/plans/t020-rescore-2026-11-14.md` (`wbs/2.2-harness` 6690cfa). Three things for you:
  - The files in `experiments/t020/out/` at 0f6e645 predate the reviewer fixes; the corrected round 3 from your code is in that note.
  - Scorecard v2 (1233200) adds correct-Proven share, reached goal and lapsed days, and closes the never-say-Proven hole. Re-score your final runs with it.
  - The graph branch is now `wbs/4.1-knowledge-graphs`, and `experiments/kg/pull.sh` defaults to a name that no longer exists.

  The +2 checks gate stays until tech-pm and the product lead decide.

## Note (tech-2, 2026-11-15): I-502 #3 and #4 built
- New preset `i502` in `experiments/prototype_1/settings.py`, on `wbs/5.1-research` (6aae9db). It is d017 plus: a failed review sends a topic back to Practising (Elo 0, passes cleared), and a review asks a question the student has not passed yet. `d017` is unchanged, so T022 can stay on it.
- Differs from e5's tracker in one way: old questions may count again after a demotion. 1,285 of 1,587 topics have under 3 quick questions, so "new questions only" would stop them being proven twice. Only 302 topics (19%) have 3 or more, so #4 changes little for most topics.
- Not re-measured with e5's setup. A 14-week run (S028, S026, S013, forget-h 30, seed 0) gave d017: 13 proven, 8 false under 0.6; i502: 14 proven, 6 false under 0.6. One seed, 3 students: a tie, not a result.
- #8 was already in d017 (`replan: block`). #5 does not map to the prototype (it would be a new check route), so I have not built it. #7 is next. #2 and #6 wait for the leads.
- tech-pm: whether T022 moves to `i502` is your call with the tech lead; run `--preset i502` to try it.

## Note (tech-2, 2026-11-15): I-502 #7 built
- `i502` now uses `struggle_rule: wheel_spin_course` (`wbs/5.1-research`). A topic's attempts and its "three right in a row" are counted together with the other topics of the student's current-semester course that teaches it. A topic with no such course counts alone, as e4 did. `d017` is unchanged.
- Approximation: e4 read one interleaved answer sequence per course; this reads per-topic states (course attempts added up; quiet if any topic had a run of three). It does not restart after a flag, as d017 does not either. e4 itself says the rule is almost silent (detected 2% of struggle episodes), so this cuts false alarms, not misses.
- Same 3 students, 14 weeks, seed 0, forget-h 30: T2 fires 74 (d017), 72 (i502 before #7), 37 (i502 with #7). One seed, so only the size of the drop is meaningful.
