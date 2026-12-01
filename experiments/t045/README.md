# T045 level sweep and T046 proof comparison

All results come from simulated students. Each student and seed runs e12's V7 planner once. The T045 settings and T046 arms b, c, and d observe the same answers. Arm d uses prototype 2's `Core.step`, which calls `mastery.next_status`, with the default configuration and stock FSRS-6 weights.

Set `HARNESS_PATH` to the read-only cohort checkout containing `evals/t020_plus.py` and `E12_STUDENTS_ROOT` to that checkout's `evals/students` directory. The runner reads the e12 graph from commit `1d32a5d` by default. `E12_GRAPH_REF` can select another graph commit.

```sh
python -m pytest experiments/t045/tests experiments/t020/test_e12_proof.py -q
python -m experiments.t045.sweep coverage --out experiments/t045/out/coverage
python -m experiments.t045.sweep smoke --out experiments/t045/out/smoke
python -m experiments.t020.e12_proof run --students-root "$E12_STUDENTS_ROOT" --out experiments/t045/out/full
```

`coverage` uses the question graph without running the simulator. `smoke` uses the first sorted dev ID from each source and seed 0. The full run uses the exact 132-ID dev manifest and seeds 0, 1, and 2. `manifest.json` holds the sorted IDs and `results.json` records its SHA-256, frozen metric definitions, settings, run status, and per-seed and pooled aggregates. The runner clears provider credentials and fails on provider imports or network calls. The e12 graph gives data analytics the AI journey, matching the cohort. Goals without a graph map have empty targets, with academic checks still available.

Difficulty bands use scores from the question-source hash. The three settings are 4–7 / 8–11 / 12–16, 4–6 / 7–10 / 11–16, and 4–8 / 9–12 / 13–16. Quizzes with at least ten scheduled minutes stand in for pressure passes. The simulator has no rubric ratings, enforced time limits, or mixed assessment labels. The experiment uses a 14-day Advanced window and the same hard-band definitions for both variants. These results can compare the proxy rules and show bank coverage. Real rubric cut-offs and performance under pressure still need direct evidence.

The coverage command found the following counts of topics with fewer than two askable quiz questions, out of 1,587 graph topics. A topic can appear in more than one column.

| Bands | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| Current | 1,351 | 1,341 | 1,323 |
| Wider hard band | 1,414 | 1,344 | 1,279 |
| Narrower hard band | 1,311 | 1,344 | 1,363 |
