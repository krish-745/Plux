---
id: T005
type: task
owner: tech-pm
status: doing
stream: 2
feeds: [3, 4, 5, 6, 7]
assigned_by: product-lead
links: [D007]
updated: 2026-11-12
---
# T005: Stand up the eval harness and the knowledge-base quality gate

Own every eval and gold set (D007). Move the gold sets out of `kb/src/kb/eval/` into `evals/` (coordinate with tech-3). Write the event list from `docs/product.md` 8.5 as `evals/events.yaml`. Start the 60 synthetic students with hidden aptitudes. Publish a first data-quality report for CSE (coverage, sources, dates). Post eval results on each stream's trail as findings.

**Done when** `evals/` runs from one command, the event list exists, and the first quality report is in `ops/insights/`.

## Note from product-lead (2026-11-12)

Student count: keep 60 generated plus the 3 named (as built, and as `docs/product/scope.md` SCP-11 says). No change to `generate.py`. Answers the open question in `ops/handoffs/2026-11-12-tech-pm-synthetic-profiles.md`.

## Progress (tech-pm, 2026-11-12)

- Done on `wbs/2.2-harness` (stacks on `wbs/2.1-synthetic-profiles`, so 2.1 shouldn't merge alone): `python -m evals` runs everything from one command; `evals/events.yaml` covers ADP-01..11; 60 + 3 synthetic students with hidden keys.
- First finding: M-07, `diagnose("gaps")` stops at 4 questions, usable 37% vs a 16% baseline (see `evals/README.md`). Not yet posted on trail #3, because the active Entire login has no project access.
- Open: move the gold sets out of `kb/src/kb/eval/` (with tech-3); the CSE data-quality report.
