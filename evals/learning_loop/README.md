# Learner replay receipts

Run the pinned development cohort in fake mode with the prototype 1.3 planner and an
isolated SQLite store. The command hashes the release manifest, verifies its packaged
bank against the manifest's `bank_sha`, and records the graph seed and 132 visible
development fixture hashes. Receipts contain aggregates only.

```sh
LLM_FAKE=1 python -m evals.learning_loop replay \
  --release kg/releases/bank_v37.json --seed 0 --policy candidate --out /tmp/learner-replay.json
LLM_FAKE=1 python -m evals --suite learner_replay
```

The primary rate is the share of saved first-week plans with at least one held
prerequisite mapped to zero distinct eligible quizzes. Eligibility requires a quiz
resource, a trusted key, no unresolved figure requirement, and objective grading.
The paired journeys hold learner, prerequisite, goal switch and policy fixed across
both bank arms. Candidate enables the focused prerequisite and fresh review pickers.
Stock uses the unmodified item pickers. Both simulate correct answers. The seed
controls case execution order, and the base constraint solver uses its own fixed seed.

The default v37 reference removes the released additions identified by the v36
manifest. It retains v37 keys, trust and graph data in both arms. To compare two
complete releases, pass `--reference-release` and `--reference-seed`. Pass
`--seed-dir` for a different primary seed directory and `--release-sha` to check the
manifest file's hash. Selected releases must use the checked-out release gate policy.

The suite requires two byte-identical complete receipts. A zero-pool finding or a
perfect-answer journey that runs out of eligible questions remains visible in a
complete receipt. Input failures, intake and replay errors, and invalid saved plans
fail the suite. The replay measures reachability and does not establish learning.
