# synth_e2e: one synthetic dataset for the whole app pipeline

An experiment (stream 5). It converts the real CSE graph and the 63 synthetic students into the app's own seed tables, so
`parse -> plan -> validate -> explain` can run end to end with no model.

```bash
python -m experiments.synth_e2e.build      # writes out/ (git-ignored)
python -m experiments.synth_e2e.smoke      # the check; the build is done when it prints RESULT: PASS
SEED_DIR=experiments/synth_e2e/out/seed python -m app.cli reset   # to load it into a database
```

`out/seed/` is what the app loads. `out/expected/` is the hidden half (allowed statuses, the sentence each student types,
free-text cases, known gaps) and the app must never read it. `out/manifest.json` pins the inputs and lists which columns are
real, derived or invented. The students' `hidden/` truth files are never opened.

Pinned inputs: graph `6047260` (stream 4, wbs/4.2-me-graph), students `695d104` (stream 2). Rebuild after pulling either.
