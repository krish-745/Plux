---
id: handoff-2026-11-12-tech-2
type: handoff
owner: tech-2
date: 2026-11-12
branch: wbs/5.1-research (pushed, head is this commit)
feeds: [2, 4, 6, 7]
---

# Handoff: adaptation pipeline prototype and graph variants (stream 5)

tech-2 merged main into the branch, saved two sets of research notes, and built a working adaptation pipeline as an experiment for T010. Nothing here is an agreed design; it supplies candidates and baselines.

## What changed

- **`experiments/prototype_1/`**: event → mastery update → triggers T1–T7 → micro and macro re-plan → independent verifier → plan diff → versioned plan → explanation, on a mock seed with the three students. 163 tests, including seeded random walks. Its `README.md` holds the design, the choices beyond the notes, the findings and what is not built.
- **`experiments/kg/`**: pulls stream 4's graph into a git-ignored folder and builds seeded variants of it (remove prerequisites, noise the question tags). Its `README.md` says how.
- **`docs/reading/adaptation.md`, `docs/reading/adaptation_implementation.md`**: tech-2's research notes, each with a header on where they differ from agreed decisions.

## Waiting on someone

| What | Who | Where |
| --- | --- | --- |
| D010 (cards and engine interfaces) and the T007 note are still only on this branch, not on main, so nobody has been asked for the yes yet | tech-2 to move them; then product lead and tech lead | `ops/decisions/D010-cards-and-engine-interfaces.md`, `ops/tasks/T007-algorithms-contracts.md` |
| Does sim-1 need prerequisite links between cards, or truth at the leaf level? tech-pm asked; sim-1 freezes 17 Nov. Not answered yet | tech-2 | `ops/tasks/T010-strategy-experiments.md` |
| Which T3 unlock rule is the default (`routine`, `proven`, `bridge_pass`)? `routine` is tech-2's proposal with numbers | tech-2, then tech lead | `experiments/prototype_1/README.md`, "T3" |
| Should every topic be gated on its prerequisites, not only completed-but-unproven ones? It changes what a week is | product lead and tech lead | same README, "T3" |
| Defects in the skill graph: questions tagged to skills missing from the programme's graph (7 in CSE, 35 in AIDS); 14 AIDS nodes from a course not in its course list. No task filed yet | tech-1 | `experiments/kg/README.md` |

## Findings for T010 (prototype observations, not results)

In `experiments/prototype_1/README.md`, "Findings". The three that matter most for A1, A4 and A6:
- RA4KT as specified picks the same prerequisites as the plain baseline unless the target is already close.
- The routine gate can open with a failed quiz as the latest result, and a student steady at the goal's own level never meets the proficiency gate.
- The notes' timing claims are 15 to 800 times too optimistic, though still fast enough.

## Half-done or not started

- T010 reports (R1, A1, A2, A3, A4, A6) are due 15 Nov 23:00 in `ops/insights/`. None is started. The prototype is not yet wired to stream 2's harness.
- No live LLM run; no frontier check; RA4KT not checked against its paper.
- Milestones, substitute courses and strengths-to-electives mapping are not planned by the prototype.
- This handoff is on the branch. The team keeps `ops/` on main; it has not been copied there.

## Do first next time

1. Copy D010, the T007 note and this handoff to main, so the leads can see them.
2. Answer tech-pm's sim-1 question (A3 needs prerequisite links; A1 needs leaf-level truth to test the roll-up).
3. File the graph defects as a task for tech-1.
4. Wire `experiments/prototype_1` to the harness on `wbs/2.2-harness` and start A1.

## What each stream gets

- **2 (truth):** candidate strategies with fixed seeds for A1, A4, A6 and R1, and a random-walk invariant test worth copying.
- **4 (graph):** a validator that found real defects, and a way to test graph changes without touching `kg/`.
- **6 (the Professor):** a plan diff that carries every change as structured facts, with the coverage statement and option wording kept in code.
- **7 (runtime):** admin edit, rule change, add course and reset, all taking effect on the next call.
