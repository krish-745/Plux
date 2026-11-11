---
id: T011
type: task
owner: product-lead
status: open
stream: 1
feeds: [all]
assigned_by: product-lead
links: [docs/product.md, ops/tasks/T002-context-engineer-prd.md]
updated: 2026-11-12
---
# Finish the PRD restructure: why-file, data tables, fixtures, vocabulary

Follows T002, which split the PRD into an index plus parts and gave every requirement an ID. The ideas left are listed in T002 under "Ideas, best first":

- **Idea 2.** Move reasoning and history into `docs/product/why.md`; requirement files keep only what must be true.
- **Idea 4.** Turn the tables that are really data into data files once their schemas exist, and have the doc link to them.
- **Idea 5.** Make the three named students fixtures with expected outcomes. Coordinate with stream 2: tech-pm's `evals/students/` (on `wbs/2.1-synthetic-profiles`) already holds N01-N03.
- **Idea 6.** Map vocabulary to code names, plus a lint for off-glossary words.
- **Idea 7.** Move the dated decisions in section 15 to `ops/decisions/` and the brain.

Split any idea that turns out to need more than a day into its own task.

**Done when** `docs/product/why.md` exists and no requirement file holds reasoning prose, each idea-4 table is a data file the doc links to (or a note says why it stays a table), the named students are fixtures that stream 2 has agreed to, a vocabulary lint runs from `scripts/`, section 15 has no dated decisions left, and `scripts/context-budget.sh` still passes.
