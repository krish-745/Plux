---
id: T303
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
assigned_by: tech-2
updated: 2026-12-06
links: [T302, ops/insights/2026-12-06-v2-final-question-coverage.md]
---
# T303: Check every unchecked question in the v2 bank

**Why:** On `v2-final` (553592ef), 6,166 of 17,147 questions (36.0%) are unchecked: no row in `kg_answer_grading` with `checked_by` set. Mastery proof leans on these keys. In me, econ and common only 21–27% of questions are checked, and 7 core courses have questions but none checked. The full numbers are in `ops/insights/2026-12-06-v2-final-question-coverage.md`.

**Unchecked now (all questions, all graphs):**

| Type | Unchecked | Of those, no answer key at all |
| --- | --- | --- |
| Past paper (`pyq`) | 3,268 | 1,467 |
| Derived from one note | 1,635 | 0 |
| Assignment | 756 | 483 |
| Tutorial | 507 | 346 |

By graph: common 2,463, cs 1,746, me 1,082, econ 875. Design, founder and upsc have none. 5,875 of the 6,166 sit under core courses.

**What:** Every unchecked question ends up checked or retired. The method is yours: choose it per type, and write down what you chose and why.
- Questions with no key need one before they can be checked.
- A question counts as checked only when `kg_answer_grading` has a row with `checked_by` set by an independent check, not by the thing that wrote the key.
- A question that fails, or can't be answered as written (missing figure, say), is retired from skill proof, not left in.
- Suggested order, not required: core courses first (start with the 7 core courses that have zero checked questions), then DE, then IDE and the rest.

**Done when:** all 6,166 are checked or retired, and a note here gives the checked share by graph and programme (same definitions as the insight file) and the retired list with reasons. If you stop short, the note says how many are left and why.
