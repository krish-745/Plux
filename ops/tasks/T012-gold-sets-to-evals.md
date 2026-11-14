---
id: T012
type: task
owner: tech-pm
status: open
stream: 2
feeds: [3]
assigned_by: tech-pm
links: [T005, T009, D007]
updated: 2026-11-13
---
# T012: Move the knowledge-base gold sets into evals/

D007 gives every eval and gold set to stream 2, but the KB gold sets still sit in `kb/src/kb/eval/` on `wbs/3.1-kb-ingest`. Move them to `evals/kb/` and have `python -m evals` run them. Agree the move with tech-3 first: their branch owns the code that reads them, and 3.1 and 4.1 already overlap on `kb/`.

**Done when** `python -m evals` runs the KB gold sets from `evals/kb/`, `kb/src/kb/eval/` no longer holds them on the branch that merges, and tech-3 has said yes under this task.
