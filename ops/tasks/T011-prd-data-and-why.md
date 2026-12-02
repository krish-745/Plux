---
id: T011
type: task
owner: product-lead
status: superseded
superseded_by: [T182]
stream: 1
feeds: [all]
assigned_by: product-lead
links: [docs/product.md, ops/tasks/T002-context-engineer-prd.md]
updated: 2026-11-12
---
# Finish the PRD restructure: why-file, data tables, fixtures, vocabulary

> **Superseded on 2 Dec 2026 by [T182](T182-prd-v2-catches-up-with-the-tech-leads-register.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Follows T002, which split the PRD into an index plus parts and gave every requirement an ID. The ideas left are listed in T002 under "Ideas, best first":

- **Idea 2.** Move reasoning and history into `docs/product/why.md`; requirement files keep only what must be true.
- **Idea 4.** Turn the tables that are really data into data files once their schemas exist, and have the doc link to them.
- **Idea 5.** Make the three named students fixtures with expected outcomes. Coordinate with stream 2: tech-pm's `evals/students/` (on `wbs/2.1-synthetic-profiles`) already holds N01-N03.
- **Idea 6.** Map vocabulary to code names, plus a lint for off-glossary words.
- **Idea 7.** Move the dated decisions in section 15 to `ops/decisions/` and the brain.

Split any idea that turns out to need more than a day into its own task.

**Done when** `docs/product/why.md` exists and no requirement file holds reasoning prose, each idea-4 table is a data file the doc links to (or a note says why it stays a table), the named students are fixtures that stream 2 has agreed to, a vocabulary lint runs from `scripts/`, section 15 has no dated decisions left, and `scripts/context-budget.sh` still passes.

## Progress (product-lead, 2026-11-12)

- **Idea 2.** Done. Twelve passages moved to why.md Appendix C (prd:20). Kept for the product lead to call: the 4.4 gap table, "Why she is hard" in 6, the 8.6 onboarding intro, CARD-12's PS note, the Designer note in Appendix A, and the NOT-01/02 reasons in the index.
- **Idea 4.** No table becomes a file yet, because nothing on main reads one. Why each stays a table:
  - Appendix A cards: stream 2 (`evals/students/cards.yaml`) and stream 5 (`engine/data/cards.sample.json`, D010) already copy it. A third copy here would drift. Once the card list is ratified, one of those becomes the source and the PRD links to it.
  - 8.5 events (ADP): tech-pm builds `evals/events.yaml` in T005.
  - 8.1 proof states and 8.2 points: stream 5's engine owns the numbers (D010 roll-up rule).
  - 8.7 calendar phases: the calendar is seed data (stream 3).
  - 13 measures: stream 2's evals.
  - 10.1 scope numbers, 11 demo beats, 12 rubric weights: stream 1's, but nothing reads them. Convert the demo beats when a demo or time-machine script needs them.
  - The product lead's call (2026-11-12): keep all three as tables for now. That closes idea 4.
- **Idea 5.** `docs/product/students.md` 6.4 written (no new IDs). Waiting on tech-pm's yes in T005.
- **Idea 6.** See `scripts/vocab-check.sh`.
- **Idea 7.** Done. D012, and rows 2-8 moved to `ops/status.md`.
