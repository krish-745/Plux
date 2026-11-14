# Knowledge-graph variants (stream 5)

Stream 4 owns the graph (`kg/` on `wbs/4.2-me-graph`, graphs in `kg/cs/`, schema in its `kg/SCHEMA.md`). This folder copies it locally and builds changed versions of it for stream 5's experiments (T010). Nothing here changes stream 4's graph. A variant worth keeping goes to stream 4's owner as a task.

```bash
experiments/kg/pull.sh                                    # copy kg/ into base/ (git-ignored), records the commit
python -m experiments.kg.build --list                     # variants and their default params
python -m experiments.kg.build noisy_tags --set rate=0.3 --seed 1 --program aids
python -m pytest -q experiments/kg/tests                  # validator and variant checks
```

A build writes `out/<program>/<variant>-<params>-s<seed>/graph.json` and a `manifest.json` with the base commit, params, seed, counts and any validation errors the variant added. Cite the manifest in an experiment report so anyone can rebuild the exact graph.

## Adding a variant

Drop `variants/<name>.py` with `DESCRIPTION`, `PARAMS` (defaults) and `apply(graph, rng, **params)`. Use only `rng` for randomness. The tests pick it up automatically: it must keep a small hand-made graph valid, add no errors to the real one, and give the same bytes for the same seed.

## Known defects in the base (f8fc44e)

`kglib.validate` finds problems in stream 4's graph itself, so builds compare against the base's own errors instead of requiring zero:

- CSE (7) and AIDS (35): some questions are tagged to skills that are missing from that programme's graph, so their weights sum to less than 1.
- AIDS: 14 nodes belong to CS4215, which is not in AIDS's `courses`.
