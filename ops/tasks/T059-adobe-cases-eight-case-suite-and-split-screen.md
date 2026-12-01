---
id: T059
type: task
owner: tech-pm
status: open
stream: 2
feeds: [5, 4, 6, 1]
assigned_by: tech-pm
links: [R-013, R-050, R-051, R-053, JDG-04, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11, T055]
updated: 2026-12-01
---
# T059: One suite of eight Adobe cases, and the split screen

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** the evaluator runs these live. We need them to run on demand and be repeatable.

**Do:**
1. One suite under `evals/`: each of the eight cases starts from one snapshot of one student, applies one edit, and diffs the plans. It checks the five invariants in the table (valid, changed only where it should, reason names the edit, same input same plan, no model computes it).
2. Extend the R-050 lever suite and take R-053 judge presets from six to eight. R-053 moves from the ladder to green in the plan.
3. The split screen for cases 5 and 6 from one snapshot, strong beside weak. The admin "twins" view (weak and strong copies of one student) is the starting point.
4. Eight presets in the admin that a judge can run in under a minute each, with the reason shown. Add a label that live presets change the real record, and an undo.
5. Cases that wait on data (2 and 3 until T033) report `blocked` with the reason, so the suite is honest.
6. Fake mode by default. No live model spend without the tech lead's yes.

**Done when:**
- The suite runs all eight cases and prints pass, fail or blocked for each.
- The same snapshot and edit give the same result twice.
- The split screen shows both plans from one snapshot with the diff and the change card.
- The eight presets run in the admin, from a snapshot, without a manual reset.
