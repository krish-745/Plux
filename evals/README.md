# Evals (stream 2, owner tech-pm)

```
python -m evals                                  # everything; exit 1 only if a stream-2 check fails
ENGINE_PATH=<checkout with engine/> python -m evals   # also runs stream 5's engine where it can
```

Results print to the terminal and go to `evals/out/results.json` (gitignored) so trail findings can quote them. With Langfuse keys in `.env.local`, each run is also a trace on our Langfuse server, and the last line prints its link (`evals/langfuse/README.md`). Without them, nothing changes.

| Part | What | Feeds |
| --- | --- | --- |
| `students/` | 60 synthetic students + 3 named, with hidden answer keys. See its README | Everything |
| `sim/` | The student simulator (X00) and its validity checks | T010 experiments, M-07, M-09 |
| `students/semester.py` | Layer 4: the message each student types (with a hidden expected parse, plus 24 hand-written probes) and one simulated semester of events per student. See `students/README.md` | Parser evals (stream 5/6), evidence replay, M-09 |
| `parse_eval.py` | Scores a goal and rule parser against the layer-4 gold, per target in `students/catalogues.yaml`. Runs the app's keyword parser from `ENGINE_PATH` (no LLM, no keys) | tech-2, tech-lead (the LLM parser next) |
| `adapters/app_rows.py` | Students and their events as the app's `student`/`evidence` rows and the prototype's `EvidenceEvent`s; counts what each target can't see | tech-2, stream 7 |
| `events.yaml` | ADP-01..ADP-11 as eval cases: trigger, tier, expected changes, fixture | tech-2 (A4), M-09 |
| `measures.py` | The 13 measures of PRD section 13, each a number or an honest "not wired" | Trail findings |
| `adapters/engine.py` | Imports stream 5's engine from `ENGINE_PATH`; never copies it | M-07 now; M-03..M-06, M-09 later |
| `scorecard.py`, `plans/scorecard.yaml` | Picks a winner among an experiment's arms: gates, weights per PS line, seed-noise ties, veto, simplest-arm tie-break, ±10 weight sensitivity. **Proposed**, see `plans/4c-engine-master-plan.md` §14. `python -m evals.scorecard <results.json>` | T010 reports |
| `retrieval_port/` | Retrieval gold set: 86 on-topic and 60 off-topic questions, scored in code against the note search; bars and Langfuse tracing in its README. Suite `retrieval_port` | tech-1, tech-3 |
| `plux/` | Evals for the Plux v2 agent, written before the agent (T042): ten suites from `04c` and `04i`, behind `plux/port.py`, so they say NOT_BUILT until v2 wires it. Graph ids are read from `seed_data/kg`. `python -m evals.plux [--suite X] [--live]`; cases linted by `python -m evals.plux.check_cases` | tech-3, tech-lead |
| `agent/` | T089's scripted mechanisms suite (E2, E3, sycophancy, dependence, consistency). `python -m evals --suite mechanisms`; NOT_BUILT and SKIPPED rows are never green, a blocking failure exits 2 | tech-pm |
| `registry.py` | `python -m evals lab [--suite ID]` and `python -m evals mechanisms` share the fake-mode gates. Exit 0 means all selected required gates pass, 1 means non-green, and 2 means a blocking mechanism failed. Database gates are optional. Select `--suite metamorphic` to run the long suite with local Postgres | Eval lab |
| `bundle.py` | Each registry run writes `bundle.json`, `scorecard.md`, and `manifest.json` to `evals/out/bundle/<run_id>/`. `latest.json` points to the last published bundle. Both commands accept `--out DIR` | Admin eval lab |
| `ps_bundle/` | `python -m evals lab --suite ps_bundle` replays each draft case twice in fake mode and records both results and the PASS, FAIL and NOT_BUILT counts in the bundle. The gate stays non-green while any case is unbuilt or fails | T188 |
| `baseline/` | Frozen synthetic cases for the rule-aware sample planner and the engine-only diagnosis. `python -m evals.baseline.freeze --check` verifies fixture hashes. T143 supplies the 10b requirement | Eval comparison |
| `agent/noncreep_forget.py` | T141: E2 no-creep and E3 forget on the base's real memory code, 3 runs x 3 cases. `python -m evals.agent.noncreep_forget`; reply rows are NOT_BUILT until PLUX_AGENT is wired. Needs the compose db for e3 | tech-pm |
| `judge/`, `compare/` | T090's judge calibration (`python -m evals.judge`) and model-by-effort grid (`python -m evals.compare --fake`; live is refused without approval). `compare/prd_map.py` maps its six call types to PRD 6.4's seven; six PRD types are still uncovered | tech-pm |
| `tracing.py`, `langfuse/` | Optional Langfuse traces of every run (dev only). Tests in `tests/test_tracing.py` | Every stream, once each opts in |

## Adobe backend cases

Run `python -m evals.adobe` from the repository root with the prototype's development dependencies and disposable PostgreSQL instance. It follows the API's configured preset. Use `--preset d019` or `--preset d017` to replay a previous setting. The suite resets its database between replay arms and defaults to `funda_test_adobe`. Set `P1_TEST_DB_ADMIN` if PostgreSQL is outside the prototype's default Compose setup. For parallel runs use separate disposable `P1_TEST_DB` names starting with `funda_test_`.

The command forces fake model mode and prints a pass, fail or blocked result for each of the eight cases. `--json` writes the report to stdout with persisted state digests, change reasons and verifier findings. Pytest diagnostics go to stderr. Exit 1 means a check failed. Use `--require-all` to get exit 2 when acceptance is blocked by missing inputs or coverage.

## Loaded bank readiness

Run `python -m evals.bank_readiness` with `DATABASE_URL` pointing to a seeded prototype database. It reads one PostgreSQL snapshot and counts distinct machine-checked or higher, gradable quiz questions per Software and AI route in each covered programme. It uses the planner's quick-format definition and also reports a count across all gradable quiz formats so numeric coverage is visible. A route with no mapped targets reports null coverage. This checks the running catalogue alongside the broader release manifest in `kg/releases/`.

## Wrong-option feedback

Run `python -m evals.distractor_feedback bank/out/priority_remaining.jsonl` from the repository root. The command reads bank-format JSONL and writes a JSON diagnostic to stdout. For existing in-memory generator output, call `evals.distractor_feedback.audit(items)`.

The diagnostic compares wrong options within each four-choice MCQ, excluding the answer key. It trims and collapses whitespace while preserving case and punctuation. Absent, blank and non-text reasons count as missing. Findings give question IDs and option letters for each missing reason or group of identical nonempty reasons. The reused-choice count includes every member of a repeated group. Non-MCQs and MCQs without usable option positions or a valid key are counted separately. This checks text reuse only. Release gates and trust tiers do not use the report.

On 2026-12-02, all 300 `priority_remaining` questions at `d8a92a00` repeated one reason across all three wrong options, affecting all 900 wrong choices. Zero were missing or unauditable. The fixture in `evals/tests/fixtures/distractor_feedback.jsonl` checks distinct reasons, full reuse, partial reuse and missing feedback.

### CAP theorem feedback pilot

Run `python -m pytest -q evals/tests/test_distractor_feedback.py evals/tests/test_cap_distractor_feedback.py` from the repository root. The pilot audits the six authored cases from `priority_remaining.generate()` before and after applying [18 option-specific explanations](tests/fixtures/cap_distractor_feedback.json). The fixture keys each explanation by question ID and option text. The test takes the correct option from the generated answer letter and places feedback in the generated option order.

| Diagnostic measure | Before | After |
| --- | ---: | ---: |
| Audited questions | 6 | 6 |
| Wrong options | 18 | 18 |
| Questions with reused feedback across all three wrong options | 6 | 0 |
| Wrong options with reused feedback | 18 | 0 |
| Wrong options with missing feedback | 0 | 0 |

The diagnostic measures text reuse. The conceptual review checked each explanation against the [authored cases](../bank/families/priority_remaining/software_cases.py#L4), using CAP availability as completion of the requested operation at a non-failing replica and CAP consistency as atomic read/write semantics. A rejection acknowledges the request but leaves the write unperformed. [Gilbert and Lynch (2002), §§2.1–2.3](https://doi.org/10.1145/564585.564601) · [Public explanation, Gilbert and Lynch (2012), §2](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf)

| Reviewed question ID | Generated key | Reasoning checked |
| --- | --- | --- |
| `g_priority_remaining_cap_theorem_01` | B | A live replica rejects a write. The request loses availability, with no evidence of lost committed data or a linearizability violation. |
| `g_priority_remaining_cap_theorem_02` | A | A remote read can miss a completed write. Local persistence and eventual convergence after reconnection can still be possible. |
| `g_priority_remaining_cap_theorem_03` | A | A read or write needs two of three replicas. Only the connected pair can reach two. |
| `g_priority_remaining_cap_theorem_04` | B | The two sides can reach three and two replicas respectively. Each falls below the explicit four-acknowledgement threshold. |
| `g_priority_remaining_cap_theorem_05` | B | The write of `x=7` completes before the read begins. Given the stated history, returning `x=0` violates real-time order and register semantics. |
| `g_priority_remaining_cap_theorem_06` | D | With a local catalogue copy, stale reads can continue. The shared authoritative inventory requires coordination for competing claims, since reconciliation cannot undo two confirmations. |

## False-Proven replay

Set `DATABASE_URL` to a dedicated, disposable prototype PostgreSQL database named `funda_test_<suffix>`. Run `python -m evals.proof_quality > dev.jsonl` with the prototype dependencies. The replay follows the API's configured preset unless `--preset` is given and runs in fake mode. Its defaults cover all 132 development profiles, sim-1 and T020's difficulty-blind sim1b, three seeds and eight simulated weeks. `--students`, `--seeds` and `--weeks` allow a smoke run. For parallel runs use `--shard INDEX COUNT` with its own PostgreSQL database per shard. `python -m evals.proof_quality --report dev*.jsonl` reports the per-seed and pooled metrics, including 95% Wilson intervals for false Proven, and checks whether the full development protocol ran. Combine shards from the same preset only.

Arm c drives the live plan. Arm d applies Engine 2's shadow unit transition on the same persisted answers in the same order. The test counts only the first time a topic or unit becomes Proven. A proof is false below 0.80 simulated mastery immediately after its triggering answer. For grouped shadow units, the score uses the mean of all mapped members and reports proofs with missing member truth separately. Zero proofs produce a null rate. The replay uses gradable items from the plan issued at the start of each week and the live post-grade submission path. The evaluation reads only development profiles and keeps the held-out set sealed.

### Half-weight repeat-evidence replay

The eight-week seed-zero run used all 132 visible development profiles under both simulators (264 paired runs, zero blocked). D019 supplied the plans and recorded answers for both arms. The shadow applied half the Elo step to an eligible answer when the same learner had answered its canonical question ID earlier. The existing strong-evidence and review rules applied to both arms.

| Simulator | D019 false / all proofs | Half-weight false / all proofs | Genuine proofs (D019 → half-weight) | Eligible repeats downweighted |
| --- | ---: | ---: | ---: | ---: |
| sim1 | 77 / 135 (57.0%) | 18 / 44 (40.9%) | 58 → 26 | 21,573 |
| sim1b | 17 / 37 (45.9%) | 2 / 5 (40.0%) | 20 → 3 | 22,575 |

The shadow dropped 74 of the 94 false proofs and 49 of the 78 genuine proofs across the two simulator runs. Both shadow rates exceed M-27's 5% ceiling. Retain the current behavior while comparing separate, fresh proof pools and improving the bank. A shadow evaluation measures scoring on the current plans. A candidate that changes proof eligibility or item selection needs its own plan replay. Seed zero completes the paired pilot. The release protocol still requires 792 runs across three seeds, followed by held-out verification.

Reproduce using the disposable databases above. Prepare one independently seeded database per shard. From runtime base `d8a92a00` and bank v37, use the paired-replay eval with `--preset d019 --compare-repeat-weight --seeds 0 --weeks 8 --shard INDEX 8` for each of the eight shards. Collect separate JSONL files and run `python -m evals.proof_quality --report shard-*.jsonl`. Check `complete_seed_zero_paired_coverage` and keep the two simulator denominators visible.

## The simulator (sim-1)

- **Answers:** `P(correct) = 0.2 + 0.75 * Phi((mastery - difficulty) / 0.15)`, which gives a guessing floor of 0.2 and a slip rate of 0.05. A hint closes 30% of the gap to certain.
- **Forgetting:** decays exponentially toward a retained floor, using the half-life in `hidden/<id>.yaml`.
- **Misconceptions:** a trap item gets the same wrong answer 85% of the time until the misconception has been corrected 2 to 4 times. One correction is never enough.
- **Hints:** a student asks for one with probability `hint_propensity * (1 - mastery)`.
- **Confidence:** reported confidence is true mastery plus `claim_bias`.
- **Learning:** each attempt closes `learning_rate` of the remaining gap, or 40% of that on a miss. Closing half of a gap takes 9 to 34 attempts if every answer is right (median 17), and about 43 for the median student if every answer is wrong.
- **Clock:** a simulated clock in days. Nothing reads wall time.
- **Not the strategies under test.** The simulator uses probit answers, not Elo, logistic IRT or BKT, and exponential-to-floor forgetting, not FSRS. That way no T010 strategy wins by sharing the simulator's model. **It is frozen for T010 from 2026-11-17**, and any change after that is a new version.
- **Scale to the engine:** mastery and difficulty run 0 to 1. The engine's Elo value is `logit(x)`, so 0.5 maps to 0. See `to_elo` / `from_elo`.
- **Known limits of sim-1 (tech-2: say before 2026-11-17 if either matters for T010):**
  - No prerequisite links between cards. Learning one card never helps or hurts another.
  - No leaf-level truth. Each card has one hidden mastery, so graph-backed cards with many leaves can't be scored yet.
- **Item bank:** `sim/items.py`, 12 synthetic items per card, ids `syn:<card>:NN`. It stands in until streams 3 and 4 merge the real bank.

## Bars

Met twice, raise once (D008).

| Check | Bar | Set | Last measured |
| --- | --- | --- | --- |
| students | `students/check.py` passes | 2026-11-12 | PASS |
| calibration | Empirical vs model P(correct): largest bin gap ≤ 0.05 | 2026-11-12 | 0.021 |
| monotonic | Accuracy strictly rises with mastery and falls with difficulty | 2026-11-12 | PASS |
| decay | Every student loses mastery over 30 idle days; the floor holds | 2026-11-12 | mean drop 0.22 |
| practice | Mastery rises after 10 attempts, for every student | 2026-11-12 | mean gain 0.21 |
| hints | Hint rate at mastery < 0.3 is more than 1.5× the rate at > 0.7 | 2026-11-12 | 0.33 vs 0.03 |
| confidence_bias | Mean of \|observed bias − claim_bias\| ≤ 0.03 | 2026-11-12 | 0.015 |
| misconception | At least 20 cards; after 1 correction, ≥ 70% of trap answers are still wrong by misconception; after all corrections, none | 2026-11-12 | 57 cards, 0.85, 0 |
| recovery | corr(hidden mastery, share right on 10 items) ≥ 0.8 | 2026-11-12 | 0.82 (fragile: 0.02 above the bar) |
| determinism | Same seed gives identical attempts | 2026-11-12 | PASS |
| semester | `students/check_semester.py` passes: rebuild is byte-identical; gold rules valid (and accepted by `app/llm/schemas.py` with `ENGINE_PATH`); all 10 rule kinds and 5 clarify reasons covered; logs in time order; corr(accuracy, hidden mastery) ≥ 0.5; corr(practice volume, real free hours) ≥ 0.6; ADP-01..06, 08..10 fire on their fixtures | 2026-11-13 | PASS (0.52, fragile: 0.02 above the bar; 0.86; 151 accepted) |
| events.yaml | 11 cases in order; known bus events and tiers; every tier has a source; each fixture meets its `must` predicate | 2026-11-12 | PASS |

## First engine finding (M-07, 2026-11-12)

This runs the real `diagnose("gaps")` from `wbs/5.1-research@54f24cc` against 63 simulated students on the engine's **15 one-leaf cards** (`topics: []`), with the synthetic bank. Graph-backed cards are not measured yet, because the simulator has no leaf-level truth.
- It stops at a median of **4 questions** (maximum 4).
- When it stops, its belief is within 0.15 of the hidden mastery in **37%** of runs. Guessing 0.5 with no questions at all gets **16%**.

The cause is the stop rule. It calls a card "clear" once every leaf has been seen twice and at least 4 questions have been asked, and on a one-leaf card that always happens at 4. The definition of a **usable diagnosis** (belief within 0.15 of the truth) is **proposed** and needs the yes of tech-2 and the tech lead. These results are input for EXP A3. They are not a verdict on the engine.

## First parser finding (2026-11-13)

The app's keyword parser (`wbs/5.1-research@a880c0b`, `app/llm/parse.py`, no LLM) on the 87 layer-4 messages, against `app_harness`. It gets 42 of 87 exactly right. When it should ask, it asks 32 times out of 39. Rule precision is 1.0 and recall 0.43. Three causes, all for tech-2:
- **The catalogue's codes are invisible to it.** `CODE_RE` and the course-rule patterns want letters then 3 digits (`CS101`). The graph's codes are aliases, letters then 2 digits (`CSX12`, 4.1 `kg/SCHEMA.md`), so an unknown alias like `CSX99` passes the closed-world guard and no `avoid_course` or `require_course` rule is ever read.
- **Aliases match too loosely and too tightly.** "product designer" hits the `product` alias, so G-PM. "A software engineering job" misses `software engineer`.
- **Study hours become a class-hours cap** in 28 messages. On 2026-11-14 tech-pm decided that study hours are not class hours (see `students/README.md`).

## Open, for the leads

- **Next-step drift.** D009 section 4 orders `next_step` as review due > struggling prerequisite > the lead journey's next core card. The PRD's next-step rule (HOME-09, `docs/product/surfaces.md`) puts a sprint deadline first and adds a step for a card shared between journeys. The next-step eval waits until both PS leads say which rule stands.
- **Engine import.** Importing `engine` pulls in `app.validator` and SQLAlchemy, although `diagnose` and `next_step` are pure (D010). The adapter loads those modules on their own. Should they import without database libraries? That's for tech-2.
- **Proposed tiers in `events.yaml`** (`tier_source: proposed`). The TIER table doesn't list these actions, so these are tech-pm's reading, for the product lead: `update_cards` 1, `forecast_updated` 0, `propose_trim_to_core` 2 (the table stashes a sprint, not a card), `redraw_journeys` 1, `repropose_trunk` 2, `recheck_affected_plans` 0, `change_card_to_student` 1.
- **Weak fixtures.** ADP-07 and ADP-10 use N01, whose files have no recommended elective or exam date yet, so their `must` predicates are marked `weak`.
- **Owed for T005 and not built yet:** moving the gold sets out of `kb/src/kb/eval/` (coordinate with tech-3), and the CSE data-quality report.
