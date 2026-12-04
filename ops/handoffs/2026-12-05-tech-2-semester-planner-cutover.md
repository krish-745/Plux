---
type: handoff
from: tech-2
to: [tech-lead]
date: 2026-12-05
links: []
---

# Replace the unified semester planner with Prototype 2

Tech lead, use the semester planner from `wbs/5.1-research` at `d6bc00bf75dfe4fd8837bdf81b35d67adf600f66` as the single semester-planning implementation on `wbs/6.4-unified-backend`. The unified branch was inspected at `9055672d`. The source commit contains the latest rule changes. The planner also depends on code and seed data already present on the research branch, so use the pinned checkout as the reference for the full port.

## Replace the active planning paths

1. In the unified FastAPI path, trace `GET /api/students/{sid}/plan/semester` through `prototype/api/main.py` and `prototype/api/engine.py`. The current engine builds a `Buddy` from `experiments/prototype_1_3/orchestrator.py`, whose `_solve` calls the old macro solver. Route plan creation and recalculation through one adapter around `experiments/prototype_2/semester.py` and its solver and verifier in `experiments/prototype_1/{macro,backlog,graph,verify,ordinance,rules,schemas}.py`.
2. Route the other live semester-planning calls through the same adapter. Check onboarding, placements, transcript and grade edits, regeneration, and plan history/apply/undo. Trace `app/service.py` and its `app/planner` calls separately. Preserve the FastAPI contracts and plan history, and make the calendar and weekly views consume the accepted semester plan. Keep the unified T207 institute calendar, including cohort dates, personal exam dates and admin overrides, wired through `prototype/api/calendar_routes.py` and `prototype/api/calendar_student.py`. Keep existing practice, mastery, and review callers working.
3. Retire the old semester solver, rule and verifier wiring once all active callers have moved. Check imports before deleting shared modules. A timed-out or blocked solve must return its status and reasons. Show those reasons to the student and keep any previously accepted plan until a valid replacement can be applied.

## Move the PostgreSQL inputs

- Match unified transcript and catalogue course codes to the stable IDs in `kg_courses`. Load compulsory courses, elective slots and slot options from `kg_programme_slots` and its course mappings. Bring over `ide_permissions.py` and `ide_permissions.json` for the published cross-department checks. Course availability in a slot, eligibility and course-specific approval must all survive the adapter.
- Port the planner inputs, migrations and seed functions from `experiments/prototype_2/{schema.sql,store.py,minor_catalogue.py}` and the minor catalogue data used by that seed. The unified snapshot lacks `p2_minor_course_goal_weight`. Seed it along with `p2_minor`, `p2_minor_course` and `p2_minor_requirement`. Verify an eligible option in a minor choice group can rank differently when the student's goal changes, and keep curated weights on reseed.
- Migrate `p2_course_grade` to retain each attempt by `(student_id, course_id, completed_at)`. Preserve existing records and backfill earlier attempts where source data is available. Test the repeat calculation with best attempt for CPI and latest attempt for SPI. Carry official CPI and registration, attendance, offering and approval facts through the adapter.

## Verify before retiring the old solver

- Mandatory courses and every required DE, IDE and HS slot stay in the plan. Invalid course requests are rejected with an explanation. If a requirement cannot be placed, the response names the course or slot and the blocking rule. Economics stream counts stay separate from elective-slot choices.
- Current-term registration is protected unless the student explicitly confirms it is still open. Verify that an unresolved first-year failure or attendance debarment holds third-year courses and that the approved clearance path works. Verify Project I completion gates Project II.
- Only one minor can contribute courses, and its credits stay separate from the major. Verify the 32-contact-hour and applicable credit caps, including the approved minor, overload, backlog and DD improvement exceptions. Approved online IDE substitutions in the semester-7 internship path allow at most two courses and require a combined total below eight credits.
- DD improvement requires a recorded DD, confirmed CPI below 5.00, and approval. Missing facts should prompt a question. Approved DD repeats are exempt from both load caps and still follow recorded offering terms. The alternate-term approval override is implemented for failed backlogs. For an approved DD repeat in a different term, the adapter must also persist the confirmed term in `offered_semesters`.
- Run the source PostgreSQL regression suite, then repeat the acceptance cases through unified FastAPI. The source suite uses the local knowledge graph and isolated test schemas. Check timetable and catalogue coverage for each programme unified serves. Use `Ordinances_Rules.md` and `experiments/prototype_2/SEMESTER_PLANNING.md` as the rule and response references.

The source regression suite passed all 170 tests against local PostgreSQL. Unified FastAPI acceptance is part of the cutover.

```bash
# Load the development graph first with experiments/prototype_2/pg_setup.sh
# and set DATABASE_URL for that local PostgreSQL instance.
python -m pytest -q \
  experiments/prototype_2/tests/{test_semester,test_calendar_plan,test_weekly,test_study_split_e2e}.py \
  experiments/prototype_1/tests/{test_backlog,test_ordinance,test_sprint3,test_sprint4}.py
```

For manual inspection, run `uvicorn experiments.prototype_2.semester_sandbox:app` with the local PostgreSQL database configured. The sandbox rolls back its scenario data after each run.
