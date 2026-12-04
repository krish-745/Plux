# Unified learning loop

This standalone research prototype combines Integration's prerequisite and D017 proof rules with Prototype 2's adaptive IRT question choice and FSRS skill memory. The interface takes a skill graph, a trusted question bank, and graded answer events. It owns the study loop from course entry through later review. It uses in-memory state and leaves both existing engines, the question bank, and the app wiring untouched.

## How it works

1. **Enter a course.** `enter` stores course and topic self-reports. An advanced self-report can start the diagnostic at a higher difficulty. It gives no proof credit. An explicitly completed prerequisite can trigger an Integration prerequisite check.
2. **Choose a skill and a question.** `recommend` puts due checks first, respects Integration's prerequisite holds, and gives unstarted foundations a turn before dependent skills. It accepts the remaining seconds and the IDs offered or reviewed in the current session. Practice, prerequisite checks and follow-ups use unseen questions only. `needs_fresh_practice` identifies eligible, unproven skills whose bank cannot supply another new question. The caller can use that to offer instruction or flag a bank gap. Scheduled reviews prefer fresh questions and can use a less recent item if the skill's bank is exhausted. For practice it aims at a 75% estimated success chance. For review it aims at 85%. Among questions within five percentage points of the closest match it prefers the quicker one. [Time and exposure in adaptive testing, Journal of Educational Measurement, 2026](https://doi.org/10.1111/jedm.70045)
3. **Record the outcome.** `record` stores one opportunity and its timed submissions, hints, reveal, and close reason. Replaying the same opportunity returns the original observation. Prototype 2 gives smaller ability updates to assisted answers and retries, with a further discount for choice-question retries. Revealed answers give zero credit. Clean first attempts update D017, which owns the badge. D017 requires distinct passes and a high enough Elo score. An unaided repeat can still update Elo, but the same item cannot add another distinct pass.
4. **Review and replan.** The fixed ladder supplies dates until a skill has two independently observed FSRS updates on different UTC days. FSRS then supplies subsequent review dates. An assisted success can schedule an earlier independent follow-up. It cannot extend the longer review date. A later recommendation uses the newly recorded evidence and review dates.

The service calling the loop supplies the grader, trusted bank IDs, study windows, notebook exclusions, and the record of completed skills. The simulation uses the reviewed fixture's keyed practice items. The prototype does not include term registration, lesson generation, or persistence across process restarts.

## Run it

From the repository root using the project's Python environment on Linux:

```bash
.venv/bin/python -m pytest -q experiments/unified_loop/test_pipeline.py
.venv/bin/python -m experiments.unified_loop.simulate --limit 6 --workers 4 --out /tmp/unified-smoke.json
.venv/bin/python -m experiments.unified_loop.simulate --workers 12 --out experiments/unified_loop/results_fresh_practice.json
```

The runner reads the frozen 4× learner release, uses the same study windows and reserved assessments in all arms, and gets time estimates from the development traces. It extracts the original Integration comparison's pinned Git revision into a temporary directory. No branch checkout is required. The two unified variants share the same loop and differ in whether FSRS supplies review dates. The original arms keep their own pickers and review rules. Hybrid predictions never see the reserved answers or simulator skill truth during study.

`results_fresh_practice.json` reports held-out scores, time, difficulty and format mix, exact-ID repeats, first-proof counts, and paired assessment differences with 95% intervals resampled by learner. A first proof is counted as false when the simulator's estimated unaided success chance on a reference skill question was below 80% immediately before the award. The false-proof percentage is among awarded first proofs.

## Scoped skills and worked examples

```bash
.venv/bin/python -m experiments.unified_loop.simulate --scope-lessons --workers 12 --out experiments/unified_loop/results_scope_lessons.json
```

This runs IRT + FSRS, Integration + fixed ladder, and the unified loop on the [scope-and-lessons release](../prototype_2/simulated_learner_suite_4x/README.md#skill-scope-and-worked-examples). It preserves the earlier observed session schedule, held-out presentation times and development timing estimates. The loader requires the learner rosters, profiles, course entries, availability and assessment assignments to match both releases.

The harness offers the same worked-example policy to each engine's simulated learner. After first-attempt misses on two different questions on a skill, it can spend session time on a worked example and offer a fresh, unaided question from a different family. Each learner case can get one such lesson per skill and one per study session. The engines grade the follow-up through their usual answer path. Study time includes the lesson, and the question count includes its follow-up. The lesson itself counts as instruction. Retries are tracked separately from question presentations.

The report includes the number of genuine badges, false badges, and questions to genuine proof for each scope size. The average for any scope is conditional on the skills where the engine actually awarded a genuine badge. Interpret it alongside the badge count.

| Engine | Final | Delayed | Study minutes per case | Questions to genuine proof | Genuine first proofs | False first proofs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IRT + FSRS | 63.40% | 61.96% | 1,237 | 38.3 | 2,867 | 2,935 of 5,802 |
| Integration + fixed ladder | 62.78% | 60.39% | 894 | 33.2 | 7,403 | 6,196 of 13,599 |
| Unified + FSRS | 57.12% | 57.72% | 694 | 17.8 | 4 | 5 of 9 |

These are scores per assigned question across 384 evaluation cases and 320 learners. In the one-outcome L3 skills, the average question count to a genuine first proof was 36.1 for IRT, 32.4 for Integration, and 18.0 for the unified loop. Only two of the unified loop's genuine proofs came from that group. The timeline uses the same available windows across engines, with different actual study times. The new learner model and instruction policy changed together, so their separate contributions were not measured. [Full results](results_scope_lessons.json)

## Corrected durable recall comparison

```bash
.venv/bin/python -m experiments.unified_loop.simulate --durable-recall --workers 12 --out experiments/unified_loop/results_durable_recall.json
```

This uses the [corrected simulator release](../prototype_2/simulated_learner_suite_4x/README.md#corrected-durable-recall) with the same three engines, attendance timeline, and shared lesson policy. It records the first point where the simulator estimates at least 80% success on a fresh medium numeric item without help. It samples that probability immediately before and after practice. For newly learned skills, it counts question shows to the first sampled crossing. For genuine badges, it also tracks the gap from the first crossing to the award. Lessons count toward study time and the follow-up counts as a question. Retried submissions are recorded separately.

The corrected reference changes which badge awards qualify as genuine. Differences from the earlier report therefore reflect both changed learner responses and the corrected reference, with engine settings held fixed. In a simulator-free check, feeding Integration's D017 proof tracker clean full-credit answers from its neutral start crossed its 0.85 bar on the 16th distinct answer with the pinned calibration. [Corrected results](results_durable_recall.json)

Across 384 evaluation cases and 320 learners, each engine gave practice on 6,118 learner-skill pairs in the smallest L3 group. The median to reach mastery includes only pairs that crossed 80% after practice began. Badge counts report only genuine first badges. Question counts include repeated presentations and count retries separately.

| Engine | Median questions to reach mastery | Mean questions to earn genuine Proven | Genuine badges | Median extra questions to genuine Proven |
| --- | ---: | ---: | ---: | ---: |
| IRT + FSRS | 6 | 25.2 | 4,473 | 18 |
| Integration + fixed ladder | 6 | 25.5 | 5,041 | 17 |
| Unified + FSRS | 5 | 17.4 | 89 | 15 |

## Fresh practice results on 320 simulated learners

The same 384 cases used 17.8 question shows per active L3 skill, down from 39.9. Practice and assisted follow-ups recorded zero exact-ID repeats, and scheduled reviews recorded two. Average study time per case fell from 1,281 to 692 minutes, and final held-out accuracy fell from 64.62% to 56.72% of assigned questions. The simulator supplies no remedial lesson when a skill runs out of fresh questions.

The proof rule awarded six first badges, four genuine and two false. The genuine ones averaged 17.25 question shows. This is too small a badge sample to estimate a reliable false-proof rate. The existing units also verify that an all-correct learner can prove a skill within its 18-item bank and still receive a fresh review question.

A separate trial used the confidence-based proof rule from lab revision `6dedac678` at the planned 90% confidence and 0.75 lower bound. With the same fresh-question policy it averaged 11.7 question shows to genuine first proof but awarded 272 false badges out of 642. The unified loop retains D017.

The simulator models starting knowledge, learner-specific rates, prerequisites, question difficulty, feedback and forgetting. It has no input for the breadth of an L3 micro-skill or its expected teaching time. The run can show the effect of exhausting the bank. It cannot establish how many questions a real learner needs to master an individual L3 skill.

## Original comparison before limiting practice to fresh questions

The evaluation replayed 384 cases across eight courses and 160 L3 skills. Exam scores count correct answers out of all assigned questions.

| Approach | Final | Delayed | False Proven | Genuine proofs | Study minutes per case | Questions per active L3 | Exact repeats per active L3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unified with FSRS | 64.62% | 62.30% | 28.01% | 1,820 | 1,281 | 39.9 | 22.1 |
| Unified with ladder | 64.26% | 62.39% | 29.61% | 1,662 | 1,290 | 40.1 | 22.3 |
| Prototype 2 IRT + FSRS | 62.66% | 61.22% | 50.57% | 2,653 | 1,241 | 32.3 | 14.7 |
| Integration + ladder | 60.90% | 60.80% | 48.18% | 7,009 | 893 | 35.5 | 26.6 |

The unified loop scored higher on the final and delayed assessments than either original arm. It issued fewer false badges and fewer genuine badges. It took about 54 question presentations per genuine first proof, compared with 39 for Prototype 2 and 34 for Integration. Everyone received the same available windows. Actual study time varied, so the scores do not establish which approach teaches more per minute.

Changing only the unified scheduler to the fixed ladder gave a final score within 0.36 percentage points and a delayed score within 0.09 percentage points. Both paired intervals included zero. The main comparison therefore does not establish an assessment advantage for FSRS itself. The unified loop's false-proof rate is still above the team's 5% target.

## Cold-start calibration experiment

```bash
.venv/bin/python -m experiments.unified_loop.simulate_cold_start --workers 12 --out experiments/unified_loop/results_cold_start.json
```

The runner keeps the corrected durable-recall release, reserved assessments, study windows, Integration proof rule, and FSRS scheduling policy fixed. The five arms use the same 384 evaluation cases from 320 learners. `--limit` runs a smoke comparison on fewer evaluation cases.

- **Unified** uses the current authored difficulty ranks and the full practice pool.
- **Authored, restricted** uses the same ranks with the reserved provisional items withheld. This controls for pool size when comparing with the balanced pilot.
- **Balanced pilot** learns difficulty on the common-item blocks and withholds the provisional items.
- **Provisional practice** adds the items that passed the promotion gate. It occasionally offers an eligible unpromoted item in a practice slot, at most once per study session. Its response goes into the ledger without updating ability, proof, or FSRS. The evaluation bank stays frozen.
- **Fixed diagnostic** uses the provisional-practice policy and starts each skill with up to two pilot items nearest the center of its difficulty scale.

The pilot uses first, unaided responses from 120 development learners. Each learner can take one block per skill. The calibration starts at a neutral difficulty, fits each skill separately, keeps slope and guessing fixed, and uses overlapping assignments. An item qualifies on training data at 12 or more answers and posterior variance of 0.50 or less. Promotion of a provisional item also requires four or more responses from a separate group of 40 development learners and Brier score no worse than the neutral prediction. Evaluation learners never feed either fit. Pilot probes run outside the evaluation study budgets and use copies of the simulator state.

The primary scores are correct answers per assigned final and delayed question, with paired confidence intervals clustered by learner. The study response windows describe predictions on each policy's own selected items. The simulator derives item demand partly from authored difficulty, so the measured gains do not establish calibration quality on real students or real test items. Actual study minutes can differ when an arm runs out of eligible questions.

### Held-out results

| Arm | Final correct per assigned | Delayed correct per assigned | Study minutes per case | Genuine first proofs | False first proofs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unified | 67.92% | 67.01% | 598.0 | 173 | 7 of 180 |
| Authored, restricted | 67.07% | 65.24% | 487.4 | 0 | 0 awarded |
| Balanced pilot | 65.90% | 65.63% | 479.3 | 0 | 0 awarded |
| Provisional practice | 67.71% | 66.81% | 556.0 | 47 | 1 of 48 |
| Fixed diagnostic | 67.80% | 66.60% | 568.7 | 34 | 2 of 36 |

The provisional-practice differences against Unified were −0.21 percentage points final (95% paired interval −1.18 to +0.79) and −0.19 delayed (−1.20 to +0.80). The fixed diagnostic showed no clear assessment gain over provisional practice. The restricted arms each had 14 ordinary questions per skill and awarded zero proofs under the common rule. The full-pool baseline awarded 173 genuine proofs and its assessment, proof, and effort totals reproduce the original durable-recall comparison.

On 5,798 common provisional validation responses, the development-fit Brier score was 0.192 for empirical difficulty, 0.202 for authored ranks, and 0.238 for neutral difficulty. The validation cohort was also used to gate promotion. Of 640 reserved questions, 319 qualified for routine selection. The held-out provisional-practice arm collected 3,070 more independent responses during play and kept those out of the frozen calibration snapshot. [Full run with paired intervals](results_cold_start.json)

## Cold-start diagnostic models

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_diagnostic \
  --workers 12 --out experiments/unified_loop/results_diagnostic_models.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_diagnostic_loop \
  --workers 12 --diagnostic-results experiments/unified_loop/results_diagnostic_models.json \
  --out experiments/unified_loop/results_diagnostic_loop.json
```

The diagnostic run compares 14 models on 2,304 skill panels from 384 evaluation cases and 320 learners. It uses independent simulated unaided checks, three common reserved targets per panel, and checkpoints after 0, 1, 2, 4, 8, and 12 presented questions. The six scenarios are fixed item order, adaptive selection, an MCQ opening, shuffled authored difficulties, neutral difficulties, and empirical difficulties where the previous pilot qualified an item. The shuffled case scrambles the model's item values while preserving simulator outcomes. PFA and LKT are fitted on development responses only. Their short-sequence recency features do not implement the long-window DAS3H model.

The 41-point grid updates probability mass with the item-specific 3PL likelihood, uses a discretized Gaussian transition for within-diagnostic process noise, and ranks by expected reduction in posterior variance. The Grid-to-IRT arm transfers the posterior mean and variance after four scored answers. Elo, BKT and LKT handoffs direct only the opening selection while ordinary IRT processes each answer once. The short tests include a paired ablation of the current prerequisite prior where independent prerequisite responses are available. The suite does not provide course grades for a grade-prior test.

The separate proof stress test replays fresh unaided checks with the actual CARD-09 evidence bar. It compares bar alone with the same 0.85 score threshold for steady Elo, a tested Fast-K schedule from 1.00 toward 0.20, and its guess-aware variant. It uses initial simulated mastery as the reference, with learning frozen during the probes. The Elo schedule is an experimental comparator. Unified's end-to-end replay keeps its pinned Integration proof rule and FSRS schedule.

The full-loop run compares the same existing Unified policy with five experimental openers on the full practice pool. The opener is limited to four accepted independent checks per skill and stops after the first UTC study day for that skill. Grid projects its moments into the core belief after each accepted check. The wide-IRT, LKT, guess-aware Elo, and BKT openers change selection while the original IRT updater keeps receiving the observed answer stream. Reviews and worked examples keep their normal entry points. Both runners accept `--limit` for a smoke comparison.

Published background on [expected posterior variance for adaptive testing](https://www.cambridge.org/core/journals/psychometrika/article/abs/bayesian-item-selection-criteria-for-adaptive-testing/14D47F76D584D619E628BA5B0DAAE463) and [the exposure trade-off in anchor-free Elo calibration](https://doi.org/10.3389/fpsyg.2026.1849155) motivated the selection scenarios. The simulator uses authored difficulty in its response generator. The shuffled and neutral scenarios test robustness to the model's available ratings. They do not establish effects on real students or questions.

### Diagnostic and full-loop results

Four-question adaptive Brier scores on 5,450 common reserved responses were 0.2097 for current Laplace, 0.2067 for the 41-point grid, 0.2039 for wider Laplace, 0.2024 for Fast-K Elo to IRT, 0.1898 for LKT to IRT, and 0.1843 for PFA and LKT alone. Lower is better. The grid also beat current Laplace on the MCQ opening, 0.2083 versus 0.2098. When the model's difficulty ranks were shuffled, Laplace rose to 0.3227 and LKT to IRT rose to 0.2791. With no ranks supplied, they scored 0.2493 and 0.2330. Difficulty calibration and the initial ability update solve different parts of cold start. The prerequisite prior improved four-question Brier from 0.2008 to 0.1948 on its 609-response subset. [Diagnostic results](results_diagnostic_models.json)

| Full-loop opening | Final correct per assigned | Delayed correct per assigned | Study minutes per case | Genuine first proofs | False first proofs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current Unified | 67.92% | 67.01% | 598.0 | 173 | 7 |
| 41-point grid to IRT | 67.98% | 67.50% | 605.2 | 147 | 3 |
| Wider Laplace picker | 68.63% | 66.92% | 599.9 | 170 | 10 |
| LKT picker to IRT | 68.30% | 67.63% | 593.4 | 206 | 4 |
| Guess-aware Fast-K picker to IRT | 68.30% | 67.20% | 600.6 | 153 | 6 |
| BKT picker to IRT | 68.07% | 66.99% | 584.3 | 202 | 9 |

LKT to IRT showed the highest delayed score and genuine-proof count. Its final score difference against Unified was +0.38 points (95% paired interval −0.53 to +1.28) and its delayed difference was +0.62 points (−0.44 to +1.60). All paired final and delayed intervals against Unified included zero. The full-loop results support LKT as the next opening policy to validate while retaining current Unified as the default. The grid remains a useful shadow model for checking the Gaussian approximation. [Full-loop results](results_diagnostic_loop.json)

### Four-engine head-to-head

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_diagnostic_loop \
  --head-to-head --workers 12 --diagnostic-results experiments/unified_loop/results_diagnostic_models.json \
  --out experiments/unified_loop/results_four_engine_comparison.json
```

This run compares Prototype 2 IRT + FSRS, Integration + fixed ladder, current Unified, and the LKT opening on the full held-out durable-recall cohort. It reuses each engine's existing proof and review policy. The 160 development learners remain outside evaluation, including the responses used to fit LKT. The engines share study windows and reserved assessment assignments, while actual minutes and question exposure can vary. The report includes paired learner-clustered score intervals for LKT against each of the other three engines.

| Engine | Final correct per assigned | Delayed correct per assigned | Study minutes per case | Genuine first proofs | False first proofs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prototype 2 IRT + FSRS | 74.57% | 70.97% | 998.0 | 11,937 | 1,782 of 13,719 (12.99%) |
| Integration + fixed ladder | 73.03% | 69.70% | 704.0 | 13,511 | 2,135 of 15,646 (13.65%) |
| Current Unified | 67.92% | 67.01% | 598.0 | 173 | 7 of 180 (3.89%) |
| LKT opening to IRT | 68.30% | 67.63% | 593.4 | 206 | 4 of 210 (1.90%) |

Each arm completed 384 held-out cases from 320 learners and reproduced its previous assessment, proof, and effort totals. The two legacy engines led LKT on both assessments and missed the 5% first-proof error target. LKT improved the observed genuine first-proof count over current Unified. At the final checkpoint, it held a valid badge on 117 of 5,463 simulated mastered skills, so proof coverage remains low. Its paired score differences against Unified included zero. [Run receipt and intervals](results_four_engine_comparison.json)

## Independent calibration and handoff release

```bash
.venv/bin/python -m experiments.prototype_2.simulated_learner_suite_4x.handoff_data --workers 12
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.evaluate_handoff \
  --out experiments/unified_loop/results_independent_handoff.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_calibrated_loop \
  --handoff-results experiments/unified_loop/results_independent_handoff.json \
  --out experiments/unified_loop/results_independent_calibrated_loop.json
```

The original 4× response simulator used authored difficulty to set item demand. The new release retains the original synthetic learner profiles, skill prerequisites, formats, misconceptions, learning dynamics and forgetting. The generator draws hidden item demand from seeded family and item effects independently of the authored rating. It uses the simulator's ordinary unaided response and feedback dynamics. The generator imports neither an evaluated engine nor its fitted parameters. It freezes and hashes learner-visible observations before the scorer runs. Raw hidden demands and learner state are absent from the exported data.

The frozen evaluation has 2,304 skill traces from 384 cases and 320 learners. Each trace offers a preassigned sequence of independent practice questions across three study days. Separate copies of the learner state generate warm and unseen-item probes at counts 0, 1, 2, 3, 4, 5, 6, 8, 10 and 12, and seven days after the last practice. Probe answers never enter the practice history. The scorer fits the bank on 120 separate development learners and evaluates item calibration on the other 40 development learners before reporting performance on the 320 evaluation learners. Warm means the item had a sufficiently precise empirical estimate. Cold item IDs were excluded from calibration. A declared warm item that failed the calibration gate is reported separately.

The frozen comparison uses identical answer histories to isolate forecast performance immediately after the fourth-answer handoff and through later updates. Its IRT component calls the existing Prototype 2 state and FSRS update. The adaptive replay separately tests question selection with the original study windows and reserved assessments. It passes a private copy of the simulated bank to the response generator and public metadata, frozen difficulty estimates and graded observations to the engines. Both plain IRT and LKT-to-IRT receive either empirical difficulty or neutral item seeds. The LKT fitter is trained on development histories only. The authored-rank baseline also appears in the frozen diagnostic report. These are stress tests of simulated behavior. They do not validate real item difficulty, question wording, or student learning.

### Independent release results

Hidden and authored item demand had Pearson correlation 0.039. Across the four hidden-demand bands, unaided calibration accuracy fell from 59.1% to 41.8%, 26.3%, and 17.7%. Of 2,304 held-out skill traces, 2,295 reached 12 scored practice attempts. On 30,940 separate development calibration-audit answers, Brier score was 0.3002 with authored ranks, 0.2244 with neutral seeds, and 0.2200 with empirical difficulty. The warm snapshot qualified 2,513 practice items and 1,632 holdout items.

| Scored practice attempts before the fresh warm probe | Neutral IRT Brier | Calibrated IRT Brier | Calibrated LKT Brier |
| --- | ---: | ---: | ---: |
| 4, handoff | 0.2270 | 0.2192 | 0.2199 |
| 5 | 0.2238 | 0.2189 | 0.2174 |
| 6 | 0.2245 | 0.2178 | 0.2155 |
| 8 | 0.2185 | 0.2151 | 0.2094 |
| 12 | 0.2133 | 0.2083 | 0.2005 |
| Seven days later | 0.2166 | 0.2102 | 0.2084 |

The hard handoff scored similarly to LKT on the fourth-answer warm probe, with a mean absolute probability change of 6.7 percentage points. IRT improved over later checkpoints and stayed behind the LKT forecaster on warm probes after the fourth answer. [Frozen evaluation and calibration snapshot](results_independent_handoff.json)

| Adaptive arm | Final correct per assigned | Delayed correct per assigned | Genuine / false first proofs |
| --- | ---: | ---: | ---: |
| Neutral IRT | 72.05% | 67.95% | 271 / 11 |
| Neutral LKT to IRT | 72.32% | 67.88% | 242 / 5 |
| Calibrated IRT | 72.03% | 67.24% | 334 / 12 |
| Calibrated LKT to IRT | 72.32% | 67.38% | 347 / 10 |

All adaptive comparisons had paired score intervals spanning zero. The calibrated LKT opening gained 0.29 points final and 0.14 delayed over calibrated IRT alone. Only 390 case–skill openings reached the four-answer cap in the calibrated hybrid rollout, in which the first study day can end earlier. The frozen evaluation forces coverage beyond that point independently of the selector. [Adaptive replay and paired intervals](results_independent_calibrated_loop.json)

## Staged calibration and evidence-gated handoff

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.unified_loop.simulate_calibrated_loop \
  --readiness-handoff --workers 12 --handoff-results experiments/unified_loop/results_independent_handoff.json \
  --out experiments/unified_loop/results_readiness_handoff_comparison.json
```

The staged arms use neutral difficulties at the start. They publish the independent development-fit calibration snapshot at the first study action on or after day seven of each case. The release day is an experimental assumption. No held-out learner contributes to the snapshot. IRT re-estimates each affected skill from its recorded answers under the new item version and preserves the original proof and review receipts.

Both readiness policies start with LKT predictions, using coefficients fitted on development learners. A skill can hand off when the snapshot is available, the learner has four distinct clean answers on empirically calibrated questions, and at least three fresh calibrated questions are available for the current slot. The precision variant also requires a current IRT variance of 0.40 or less. The evidence-count variant uses the first three conditions. After promotion, IRT handles calibrated questions and LKT remains the fallback for questions without measured difficulty. Staged IRT and staged LKT-only use the same publication schedule without a model handoff. The earlier neutral and day-one calibrated arms provide the additional fixed-policy controls.

The evidence-count policy switched on 16,920 of 17,608 attempted case–skill pairs across 380 of the 384 held-out cases. The mean switch occurred after 4.92 clean calibrated answers and 13.59 case days. The additional precision cutoff blocked all switches, and that arm reproduced staged LKT-only exactly.

| Policy | Final score | Delayed score | Genuine / false first proofs |
| --- | ---: | ---: | ---: |
| Neutral IRT | 72.05% | 67.95% | 271 / 11 |
| Day-one calibrated IRT | 72.03% | 67.24% | 334 / 12 |
| Day-one calibrated fixed LKT to IRT | 72.32% | 67.38% | 347 / 10 |
| Staged IRT | 72.30% | 66.69% | 311 / 8 |
| Staged LKT-only | 72.36% | 67.47% | 286 / 13 |
| Evidence-gated LKT to IRT | 72.18% | 66.65% | 300 / 7 |

The evidence-gated policy's final and delayed differences versus staged LKT-only were −0.18 and −0.81 percentage points. Their paired 95% intervals were −1.24 to +0.91 and −2.22 to +0.60. On the same first clean question after switching, IRT's Brier score was 0.182 and the shadow LKT score was 0.171. For the next three clean questions, the scores were 0.196 and 0.167. The handoff ran throughout the suite and gave no clear assessment improvement. [Full results](results_readiness_handoff_comparison.json)
