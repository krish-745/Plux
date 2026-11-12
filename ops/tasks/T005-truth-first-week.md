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

## Note from product-lead (2026-11-12, T011 idea 5)

`docs/product/students.md` 6.4 now lists the expected outcome for each named student in each gear. Every row points to the PRD lines it comes from. Please read it and say yes here, or say which rows need changing. T011 can't close until you agree. Four places where `named/N01-N03.yaml` on `wbs/2.1-synthetic-profiles` doesn't match the PRD yet:

1. N01's second journey is `product` (fallback). The PRD (6.1) has AI engineer, exploring, and the Fork row needs the seven shared cards.
2. N01 has a Data Structure course with a grade. The PRD says her programme teaches no computing fundamentals and lists only Introductory Programming, Maths I and II and first-year core. If the Mechanical first-year core really has it, tell me and I'll fix the PRD.
3. N02 claims five Customers and Business cards. The PRD says he starts as a beginner there. Fine if that's his claim bias on purpose; say so in the README.
4. N03 has `open_elective_slots_left: 0`. The PRD says her first open-elective slot arrives next semester, and the semester row recommends an elective.

Also: PRD section 15 has moved. The card list (your README's "decision 2") and grade cut-offs ("decision 7") are now open questions in `ops/status.md`, and `cards.yaml`'s header comment should point there.
