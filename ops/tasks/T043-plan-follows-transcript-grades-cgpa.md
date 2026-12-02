---
id: T043
type: task
owner: tech-2
status: doing
stream: 5
feeds: [2, 1, 7]
assigned_by: tech-pm
links: [T037, T033, T044, JDG-04, JDG-17]
updated: 2026-12-01
---
# T043: The plan changes with the student's transcript: course grades, CGPA, time and weights

**Why:** a student gives us a transcript. Today PRD v2 uses grades in two small places only: a CGPA floor the plan must respect (`08` T3) and a grade that moves a skill's starting estimate (`04e` §2, `config.py`). It says nothing about a low grade in one course changing the time, order or weight of that course or its dependants in the semester plan. The PRD marks the 3-semester replan as not built (`02` §2.6, T037 step 2). This task closes that gap.

**Do:**
1. Write down, in a short note for tech-pm, what each transcript field feeds: per-course grade, SPI, CGPA, backlogs and repeats. Keep each rule small enough to explain to a judge.
2. Build the rules in the planner:
   - a low grade in a prerequisite raises that skill's time and priority in the next semester, or adds a refresh step before the dependent course;
   - a high grade lowers the time and does not remove the check (a grade is a hint, never proof, PRN-01);
   - the CGPA floor and credit headroom change what is offered, for example no overload and fewer electives when CGPA is near the floor;
   - weekly hours and course weights are re-split across the semester's courses by these signals.
3. Replan when a new transcript or a semester boundary arrives, and show a change card that names the grade that caused it (JDG-04 style).
4. Keep the 30 held-out profiles untouched (T037).

**Done when** (tech-pm signs the bars; the owner names the eval file):
- Twin pairs: the same student with one prerequisite grade lowered gets more time or a refresh step on it; with the grade raised, less. Everything else in the plan is unchanged.
- A student near the CGPA floor gets no overload and a lighter elective load than the same student well above it.
- A replan at a semester boundary, from a changed transcript, produces a new plan version with a reason that names the grade.
- No rule reads a grade as proof: a grade never moves a card to Proven.

**Not in scope:** minors and seat allocation (T044), the 3-semester simulator itself (T037 step 2; this task uses its output when it lands).

**Note (tech-2, 2026-12-01):** rules, study-time lever and twin checks on `wbs/5.5-t043-grade-rules` (11 planner tests). Open, outside stream 5: `app/graph/store.py: mastered_skills` treats a grade of 0.7 or more as mastered, and `app/planner/problem.py:197` then prunes the course as tested out. That breaks this task's bar "a grade never moves a card to Proven". Needs the tech lead (app/graph owner). Twins use the seed student stu-a, not the cohort.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin, [T014](T014-half-credits-in-plan-schema.md) half-credit and [T033](T033-minors-rules-online-credit.md)/[T044](T044-minors-cpi-eligibility-and-seats.md) where authoritative rules apply

**Transcript-aware planning and CPI runway**

**Rows:** R-142. **Owner:** tech-2; tech lead approves academic math, tech-pm verifies.
- Goal/boundary: a low prerequisite grade may increase prep, not undo credit; target CPI shows required SPI or unreachable; rules and arithmetic in code. Reuse student profile update, T014 half-credit check and T043 twins.
- Paths/base: `app/planner/*`, `app/validator/*` or actual prototype-1 engine agreed in T054, no status/UI edits. T033 verified rules and T044 applicability; T072 consumes runway.
- Check S: same transcript except each grade/CPI boundary, remaining credits and hours; verify lower grade adds relevant prep and higher doesn't add remediation. Check half-credit exact reconstruction, repeated/failed course no duplicate credit, missing CPI distinct from zero, impossible target does not announce a valid route. Use a hand-computed tiny term example and independently verify output.
- Handoff: Personalisation. Typed runway and grade/credit provenance for T056/T072. Fallback: controlled arithmetic replay without official rule claims.

- 2026-12-02 (learning-loop eval): The 31 visible ordinance fixtures are available on `wbs/2.2-cohort-150` at `9286167f`, including nine AI & Data Science learners. The prototype adapter for v1 drops non-passing grades, fixes the last term to 8, and omits current registration. The transcript eval lane tracks what the planner can represent, including repeated attempts, failed and pending grades, and registration. Reuse the fixtures and compare with the existing T043 twin tests.
