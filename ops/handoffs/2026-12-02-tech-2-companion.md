---
type: handoff
from: product-lead
to: tech-2
date: 2026-12-02
---
# tech-2: companion and devil's advocate (from 2 Dec)

**What changed.** You don't own tickets any more. The product lead now runs stream 5's build work with Codex lanes (T107, T130–T139, T144). Your job is to be the outside check: try to break the maths, the learning loop and the data, and say what's wrong and what would work better. You work on your own schedule and your own questions.

## What to look at

Pick what you think matters most. These are the places the 2 Dec audit found weak:

- **Is the loop complete?** onboarding → first check → plan → Arena check → proof → review → replan, end to end on the base (`origin/wbs/6.4-unified-backend`). Where does a student get stuck, see an empty pool, or see proof they didn't earn? Codex's replay found 93 of 132 first-week plans hit a prerequisite with zero eligible questions.
- **The proof rule.** D017 is live (F4). Is false Proven really at 5% or below (M-27) on the live rule? I-506 measured 45.8% for the grade-prior arm. The half-weight-repeat pilot cut false proofs but also cut genuine ones (58→26). What would you do instead?
- **Levels** (O4, T045): 1,323 of 1,587 topics have fewer than two hard questions, so Advanced can't be checked for most topics.
- **The planner.** Solver UNKNOWN is read as infeasible (`app/planner/solve.py`). A grade of 0.7 or more counts as mastered (`app/student_state.py`). An unknown CGPA is treated as 0. Are the T131/T132/T133 fixes sound?
- **Data quality.** The v38 audit: 1,141 PYQs with no year, 44 unverified keys, 416 structural failures, 688 items missing context. Is the bank good enough for the checks the Arena runs?
- **The Adobe eight cases.** Do the fixtures in T140 really test what Adobe will try?

## How

- **Work on a lab branch:** `wbs/5.lab-<slug>`, from the base. Lab branches never merge. `scripts/base-check.sh` fails any other branch that contains an unmerged lab commit.
- **Write what you find** as an insight (`ops/insights/I-5xx-<slug>.md`, on main through the product lead), or as a proposed decision if you'd change a rule. Run `entire brain remember` with the one-line finding so everyone's recall sees it.
- **The orchestrator watches lab branches** and brings each finding to the product lead or the path owner, who turns it into a ticket or a change. You don't need to chase anyone.
- **Propose freely.** New algorithms, better checks, a different proof rule. Show the numbers and the cost.
- **Rules that still apply:** fake mode by default. Live model spend needs the tech lead's yes (N4). No student data or exam papers into any outside service.

## Where things are

- Base: `origin/wbs/6.4-unified-backend`; the register and plan are `docs/backend/DECISIONS.md` and `PLAN.md` there.
- Your earlier work and where it lands: engine2 → T107 (shadow, off by default), levers → T130, transcript rules → T133, T045/T046 receipts → T136. The branch map is `ops/branches.md`.
