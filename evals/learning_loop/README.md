# Learner replay receipts

Run the pinned development cohort in fake mode with the prototype 1.3 planner,
the offline SQLite adapter, and the D019 experiment preset. The receipt records
the checkout's Git revision, the release manifest and its verified `bank_sha`, the
graph seed digest, and hashes for the external goals, cards and optional aliases.
It records the 132 visible fixture content hashes in sorted order and counts per
directory. Optional inputs use `absent` when missing.

```sh
LLM_FAKE=1 python -m evals.learning_loop replay \
  --release kg/releases/bank_v37.json \
  --release-sha a6dd65d6e75007143dcd93ee830b09caf227fb00a1a682d470f04a33a133fc20 \
  --seed 0 --policy candidate --out /tmp/learner-replay.json
LLM_FAKE=1 python -m evals --suite learner_replay
```

The primary rate is the share of saved first-week plans with at least one held
prerequisite mapped to zero distinct eligible quizzes. Eligibility requires a quiz
resource, a trusted key, no unresolved figure requirement, and objective grading.
The paired journeys hold learner, prerequisite, goal switch and policy fixed across
both bank arms. Candidate enables the focused prerequisite and fresh review pickers.
Stock uses the unmodified item pickers. Both simulate correct answers. The seed
controls case execution order, and the base constraint solver uses its own fixed seed.

The default `v37-membership` mode removes the released additions identified by the
v36 manifest from the reference arm. It retains v37 keys, trust and graph data in
both arms. Use `--mode determinism` to replay a single release against itself. Its
receipt records `same_release_determinism`.

For T103/T104, use `--mode comparison` with `--release-sha` and an independent
`--reference-release` plus `--reference-release-sha`. Providing `--reference-release`
also selects comparison mode by default. Pass `--seed-dir` and `--reference-seed`
when the manifests use different seed directories. The two manifests must have
distinct SHA-256 digests. Both banks must satisfy the checked-out release gate policy.

The suite checks the schema, metrics, release pin, seed, policy and explicit `PASS`
on each receipt before requiring byte equality. A zero-pool finding or a
perfect-answer journey that runs out of eligible questions remains visible in a
complete receipt. Input failures, intake and replay errors, and invalid saved plans
fail the suite. The replay measures reachability and does not establish learning.
