# T194 dated to-do evaluation

Run from the eval checkout with the prototype API dependencies installed and the
EVALS Postgres available at `127.0.0.1:5443`. The command resolves the ENGINE ref
to a commit and runs its to-do refresh and skip handlers in fake mode against a
fresh disposable database. The simulated date defaults to 2026-12-03. Set
`--as-of YYYY-MM-DD` when reviewing a newer dated catalogue.

```bash
python -m evals.todos --engine-ref <ref> --out release.json
python -m evals.todos --engine-ref <ref> --mode demo --out demo.json
```

The sampler reads the 132 visible development profiles. It takes profiles whose
declared goal is supported and mapped to a planner goal, groups by planner goal,
and sorts each group by SHA-256 of the fixed seed `T194-v1` and synthetic ID.
It takes one from each group in goal-ID order, repeating until it has ten.
Selection runs before looking at the catalogue or suggestions. For each student,
the eval takes the first five distinct sources in producer order, skipping the
first visible proposal and refreshing to uncover more when needed. A shortfall
counts against the target. Demo receipts show actual delivery, but demo rows
earn no grounding, eligibility or freshness credit. The isolation probe uses a
separate marked demo row in the same database to exercise generation and
previously saved accept/completion state across the mode switch.

To test tech-3's reviewed rows before they're seeded by ENGINE, pass
`--catalog reviewed.json`, a nonempty array using the producer's
`p1_todo_sources` column names. The required fields are `id`, `kind`,
`label`, `action`, `source`, `skill_tags`, `minutes`, `eligibility`,
`valid_from`, `valid_to`, `last_checked`, `verified` and `demo` (the
schema's demo-only flag). `source_url` is optional. Use ISO dates and the
producer's year/programme/goal/CGPA eligibility values. A release row has
`verified: true` and `demo: false` after human verification. Validity is
inclusive, and a last check older than 120 days or after the simulated date fails.

Give `release.ratings.csv` to human reviewers without the JSON receipt.
The sheet presents only shuffled learner context and suggestion copy.
Reviewers enter an integer 1–5 for relevance to the plan. Save their filled
copy separately and rerun the same release command with `--ratings filled.csv`.
All 50 case IDs must be rated and their mean must be at least 4. Only an
overall release `PASS` exits zero.
