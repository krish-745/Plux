# experiments/retention

Stand-alone simulator experiments on revision and retention curves (E1 to E5). Not part of the prototype loop: no imports from `engine/` or `experiments/prototype_1`; reuses only `experiments/t020/schedulers.py` (read-only). Read `REPORT.md` first; tables are in `out/results.md`.

`memory.py` hidden-memory model, schedulers, tuner. `cohort_exps.py` E1, E2, E4, E5. `planner_exps.py` E3. `summarize.py` tables.

`e6_personal.py` tests the engine's own FSRS-6 fit, per-student scale and topic features (run with `.venv/bin/python`). The engine code itself is in `engine/` (see `engine/RETENTION_PIPELINE.md`).
