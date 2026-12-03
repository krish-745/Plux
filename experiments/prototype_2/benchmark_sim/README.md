# Fictional learner cohort

This fixture covers 144 fictional learners, the 40 skills in the [lab question bank](../benchmark_bank/README.md), and 168 days. It has 108 development learners and 36 evaluation learners. Both sets cover three kinds of starting knowledge, two learning speeds, and two forgetting speeds. Learners can have strong and weak skills in the same course, misjudge their own level, miss study days, and take a week off. Cohort v2 uses fresh learner IDs, a fresh generation seed, and three fresh response seeds.

[learners.jsonl](learners.jsonl) contains the ratings and available study minutes an engine can see. [learner_truth.jsonl](learner_truth.jsonl) contains hidden starting knowledge and behaviour parameters for the evaluator. The [manifest](manifest.json) pins both files, the bank, the response generator, the simulation worlds, and the random seeds.

The generator uses the question's skill, difficulty band, format, and answer key. It combines these with the fictional learner's starting knowledge and the time since they last practised. One world adds a small amount of learning after each practice attempt. The other adds longer-lasting gains every third attempt and has a different decay curve. Both use the same feedback rule for every learner. The assumptions are authored for this lab. A comparison can measure performance under those assumptions, and real-student performance remains unmeasured.

## Running a comparison later

The evaluator should create a separate `Cohort.new_run(learner_id, seed, world)` for each arm and pair the arms on learner, seed, and world. Give each engine the same public profile and practice pool. Keep the learner's hidden parameters, keys, and probes evaluator-side. `practice(question_id, day)` generates a response after the engine selects an item and updates simulated learning after feedback. The comparison runner should enforce the same daily time budget in both arms.

Responses are generated on demand so either engine can choose its own path. The randomness for an answer is keyed by learner, item, day, and the learner's previous encounters with that item. A different item selection does not consume another item's random draw. The evaluator can use `probe(question_id, day)` for a fresh, held-out check. Probes neither teach the student nor change subsequent practice responses.

## Verify

```sh
python -m experiments.prototype_2.benchmark_sim.build --check
python -m unittest experiments.prototype_2.benchmark_sim.test_responses
```

## Run the mastery and review comparison

The comparison uses the Prototype 2 update code and its information-based question picker. The integration arm imports the pinned base's V7 belief update, evidence normalizer, D017 proof and ladder, and question rotation. Both use a lab dispatcher over the same 40 skills. It puts due reviews first, caps reviews at eight per week in both arms, and gives the remaining time to skills with the fewest attempts. This run covers mastery and reviews. App onboarding routes, semester planning, and prerequisite gating are outside the comparison.

The 108 development learners are split into 72 for the FSRS batch and 36 for the IRT proof-rule sweep. The batch fits shared weights and uses the existing adoption guard with a student-level split within those 72. The proof sweep uses the simulator's expected accuracy on the practice pool without repeat credit. It prefers configurations that meet the false-Proven target and give the most genuine first proofs within 15 attempts. If none meet the target, it selects the lowest false-award rate among configurations that give genuine proofs. The final evaluation uses all 36 reserved profiles, three seeds, both response worlds, and 18 held-out questions per skill. `False Proven` counts first proof awards made when expected accuracy on those fresh items was below 80%. The final observed fresh score is measured on day 167 before that day's practice. Paired intervals resample learners with all of their seeds and worlds together.

The expanded runs are saved in [results_expanded.json](results_expanded.json) and [results_expanded_matched.json](results_expanded_matched.json). The older reports are retained under `results.json` and `results_matched.json` with their original fixture hashes.

From the repository root, archive the integration code and run it with the lab fixtures. This runs in memory without changing either engine's settings on disk.

```sh
base=08969f49d32f60b8c07be256ee8e89c52f8b3d94
snapshot=$(mktemp -d)
git archive "$base" experiments/prototype_1_3 app/planner/transcript_config.py | tar -x -C "$snapshot"
git rev-parse "$base" > "$snapshot/commit.txt"
python -m experiments.prototype_2.benchmark_sim.run --integration-root "$snapshot" --out /tmp/lab-results.json
```

## Match the number of attempts

The original comparison gives both arms the same time budget. To check how much question volume matters, run the locked settings again with equal attempts per learner and day. Each arm chooses its own item. The dispatcher advances both arms together and stops that day's session for both as soon as either cannot make another offer within its time budget. Time actually spent and question formats can differ.

```sh
python -m experiments.prototype_2.benchmark_sim.matched \
  --integration-root "$snapshot" --frozen /tmp/lab-results.json --out /tmp/lab-results-matched.json
```

The report counts first proofs reached by 5, 10, 15, 20, 25, and 30 attempts on a skill. Each cutoff uses every learner, seed, world, and skill as its denominator. A skill that never receives a first proof contributes zero genuine and zero false awards. The original average attempts per genuine first proof is conditional on which skills received one and includes repeated questions.

## Compare authored and fitted question difficulty

```sh
.venv/bin/python -m experiments.prototype_2.benchmark_sim.calibrate_release \
  --out /tmp/funda-difficulty-calibration.json
```

This experiment fits the existing Prototype 2 difficulty updater on clean first encounters from the independent release's development learners. It freezes the fitted practice difficulties before evaluation and uses the same FSRS weights, picker logic, and mastery settings in both arms. The report scores predictions on identical evaluation traces and compares the two adaptive runs at the same study windows and at the same number of questions shown. Held-out items keep their bank ratings. The fit stays in memory for this experiment.

On the independent release, fitted difficulties slightly improved held-out prediction log loss (0.629 to 0.626) and increased the false-Proven rate in both adaptive comparisons. The item estimates, paired intervals, and proof counts are in the [calibration results](results_difficulty_calibration.json).

## Compare Proven confidence and shared item parameters

```sh
.venv/bin/python -m experiments.prototype_2.benchmark_sim.tune_irt_release \
  --out /tmp/funda-irt-parameter-sweep.json
```

The [parameter sweep](results_irt_parameter_sweep.json) compares 75%, 90%, and 95% one-sided confidence and fits discrimination and guessing odds by format on the original release's development learners. It uses the original bank difficulty, FSRS weights, 80% mastery cutoff, and two independent passes. Its exact-count comparisons pair each candidate with a fresh run of the original policy under the same question budget. The format overrides are optional and the benchmark writes results to a file.
