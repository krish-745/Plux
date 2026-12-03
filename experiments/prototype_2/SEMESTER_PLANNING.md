# Semester course planning in Prototype 2

Prototype 2 turns the student's curriculum, academic record, preferences and skill map into a verified course schedule. It reads the curriculum and student facts from Postgres and uses the same OR-Tools CP-SAT solver and verifier as Prototype 1. The result covers the current semester through the planning horizon, so a repeat this semester can be reflected in later semesters.

## Run it

Set up the graph and database with [pg_setup.sh](pg_setup.sh), then open a Prototype 2 engine on that database. The current setup imports the common and CS graphs, including CSE and AI&DS. [README](README.md) has the full setup and connection example.

```python
from datetime import UTC, datetime

from experiments.prototype_2.engine import Engine
from experiments.prototype_2.onboarding import Onboarding

at = datetime.now(UTC)
onboarding = Onboarding(Engine(conn))  # conn is the Prototype 2 Postgres connection
onboarding.save_facts(
    "student-1", at,
    programme="cse",
    semester=5,
    goals=[("goal_software_engineer", True)],
    not_passed=["MAX02"],
    constraints={"semester_plan": {
        "cpi": 8.2,
        "failed_courses": {"MAX02": 4},
        "summer_recovery": {"4": {"MAX02": "repeat"}},
        "offered_semesters": {"MAX02": [6]},
    }},
)
plan = onboarding.semester_plan("student-1", at)
```

Programme values are graph IDs such as `cse` and `aids`. Course inputs use stable graph IDs such as `MAX02`. The response includes a mapping to catalogue course codes. `onboarding.semester_plan(..., placements={"CSX31": 6})` asks for a specific course in a specific term. Conflicting requests appear in `dropped_requests` with the corresponding constraint groups in `mus`.

## How the planner decides

1. Read the student's facts as of the requested time. Grade records at or above the ordinance pass line and explicit passed-course records count as completed. For earlier compulsory courses with no result or reported failure, use Prototype 2's existing onboarding assumption of a probable pass. The response lists those assumptions. Terms held up by a known first-year failure retain their outstanding core requirements. Elective completion requires a course record.
2. Read compulsory courses from `kg_courses` and DE, IDE and other published slots such as HSS from `kg_programme_slots`. Slot membership belongs to the student's programme. These slots have their own requirements, and there is no separate open-elective allowance. Each slot must have a consistent published semester across its options. Missing programme data or conflicting slot definitions produce an input error.
3. Generate course and term options. Required cores stay in their prescribed terms when feasible, with exceptions for repeats and courses deferred by a first-year block. Term-specific offering facts can rule out a course in a given term. Use an approved course from the correct elective group to fill each open slot. A completed option fills its slot, and one course is placed at most once.
4. Solve with CP-SAT. Each variable represents whether a course is placed in a given semester. Institute rules include the 28-credit and 32-contact-hour upper limits, the first-year completion rule, correct slot membership and term availability. The planner also applies extra-credit headroom, same-term exclusions that involve an elective option, rejected elective choices and placement requests. Required courses cannot be removed through the rejection list. Where a request conflicts with requirements, the solver can drop the request. Where requirements cannot all fit, it returns a valid partial schedule with the missing requirements and reasons.
5. Rank eligible options using the leading goal's skill map, weighting skills marked ready or locked. Skills shown as known or proven add no elective-ranking weight. Course-to-skill links are for personalisation. A learning prerequisite alone creates no registration restriction.
6. Run the independent plan verifier before returning the result. The response exposes timetable choices, assumptions, recovery conditions and actual scheduled load. The solver excludes approved overloads and approved minor additions from its credit and contact-hour cap calculations.

## Backlog and overload inputs

Fields below go under `constraints["semester_plan"]` in `save_facts`. Save a new snapshot of the constraints when facts change. Existing profiles without the namespace use defaults.

| Field | Meaning |
| --- | --- |
| `failed_courses` | Course ID to most recent failed regular semester. This remains useful after a pass for tracking courses deferred by a first-year failure. |
| `passed_courses` | Explicit course passes, including passes recorded without a numeric grade. |
| `first_failed_semesters` | Historical first failed terms. The result API preserves the first known failure when a regular repeat fails again. |
| `repeat_pass_terms` | Course ID to recovery term when a repeat pass has been recorded. The result API writes this together with the pass. |
| `summer_recovery` | Even semester ending before summer, then course ID to an announced option. The planner schedules `repeat`; `supplementary_exam` can be recorded but is outside the course-repeat route. |
| `offered_semesters` | Course ID to confirmed regular terms. An empty list means no confirmed offering. An absent entry uses the catalogue pattern for repeats. |
| `cpi`, `consecutive_low_cpi_semesters` | Transcript CPI on a 0–10 scale and earlier low-CPI semesters, used for standing and overload. |
| `approved_overloads` | Semester to the specific course approved as an extra. Approval and eligibility are shown separately. |
| `approved_minor_additions` | Semester to a mapping of approved catalogue course IDs to minor IDs. Use the same minor ID for all courses in that minor and retain past approvals for completed minor additions. Request courses through `placements`. The plan can use only one minor across semesters. Approved additions are exempt from the credit and contact-hour caps in that semester and appear in the displayed load. |
| `approved_minor_semester_exceptions` | Semester to course IDs explicitly approved by the department for that different semester. The mapped semester is the default timetable. An off-semester placement needs both the addition and exception approvals. |
| `admitted_minor_id` | The minor the student reports being admitted to. This loads its compulsory courses and choice groups automatically and permits standard placements without individual course approvals. A minor on the transcript also establishes admission. |
| `next_sem_credit_headroom` | Optional extra-credit headroom carried through the shared solver. |
| `mutex_course_pairs`, `rejected_courses` | Pairs of curriculum courses to keep apart and elective options the student declines. A pair can contain two elective options or one compulsory course and one elective option. The planner tries to keep the pair apart while filling the required slots. If the preference conflicts with programme requirements, the planner drops it and lists any courses that must still be taken together in `unmet_course_pair_preferences`. Pairs of two compulsory courses are ignored and listed in `ignored_course_pairs`. |
| `last_semester` | Inclusive planning horizon, default 8, up to 12 when supplied. |

The plan exposes `major_semesters`, `minor_semesters`, and separate credit and contact-hour subtotals. Combined load still describes the actual time and credits scheduled.

For Physics, `minor_choices` reports one choice per published option group. The planner ranks approved, offered options using the main goal’s skill weights and skips courses in `rejected_courses`. If a group has no workable option, the plan reports it as unfilled and explains that the requirement cannot be met with the current choices.

`minor_required_courses` reports which compulsory courses are completed, scheduled, or unfilled. A department-approved semester exception can move a curriculum course for an admitted student. Recorded minor passes satisfy minor requirements only.

Before the student confirms admission, `minor_recommendations` shows up to three matches for their leading goal. It ranks known skill coverage, flags courses with unmapped goal weights, and leaves admission to the student’s report.

The minor catalogue lives in `p2_minor`, `p2_minor_course`, and `p2_minor_requirement`. Approved minor placements and minor transcript credits read these tables. `p2_minor_course_goal_weight` has a row for every minor course and current goal. Initial weights reuse verified skill tags where available. An unmapped weight stays NULL. Missing minor contact hours remain unknown in the displayed load. Graph refreshes add new goal rows and refresh inherited weights while preserving curated weights.

Course titles, credits, and lecture, tutorial and practical hours come from the supplied revised curriculum. Each course records the PDF page and snapshot hash. Use the minor table’s credit and hour values for minor courses shared with a major.

`p2_minor_course_syllabus` records whether a description is verified or drafted from related material. Only verified syllabus evidence contributes goal weights.

Record a minor grade with `CourseGrade(..., minor_id="physics")` through the normal grade API. Existing grade records and grades entered without a minor ID belong to the major transcript. A course can appear on one transcript only. `Onboarding.transcripts(student, at)` returns the two records, with credits earned from recorded passes only. If a passed course has no catalogue credit value, its transcript reports an unknown earned-credit total.

The planner prefers an announced summer repeat within the shared three-repeat summer capacity. Otherwise it checks the **most recent failed regular semester plus two**. If there is no valid route, the backlog remains open. The legacy `not_passed` list can keep a course open, but the missed term must be supplied before the repeat can be scheduled.

A first-year failure can hold up third-year courses. If recovery is planned before those courses, the response marks them conditional on passing. Ordinary course backlogs do not create extra registration blocks. After a first-year pass, deferred compulsory courses remain in the plan or in its outstanding requirements.

```python
from datetime import timedelta

revised = onboarding.record_repeat_result(
    "student-1", at + timedelta(days=1),
    course="MAX02", term=4, route="summer", passed=True, next_semester=5,
)
```

The result API records a pass or failure and generates the next plan in the same transaction. A failed regular repeat updates the last failed semester. A failed summer repeat removes that summer option and leaves the original regular failure in place.

## Reading the result

| Field | What to look at |
| --- | --- |
| `status` | `OK` for a clean plan, `INCOMPLETE` for outstanding requirements, or `INFEASIBLE_RELAXED` when a request or programme placement constraint had to be relaxed. |
| `semesters`, `load`, `course_codes` | Scheduled course IDs, credits and weekly contact hours by regular semester, and catalogue codes. |
| `programme`, `slot_semesters` | Required cores, slot choices and their reasons, past missed slots, and requirements that could not be placed. |
| `programme.backlog_recovery` | Summer and regular routes, timetable versus catalogue evidence, and conditional courses while recovery is pending. |
| `excluded`, `mus`, `dropped_requests` | Reasons candidates were excluded and constraints involved in unsatisfied requests or placements. |
| `assumed_passes`, `self_paced`, `standing`, `overload` | Inferred previous passes, goal skills left uncovered by courses, academic standing, and overload status by term. |

This slice covers semester course scheduling. Minor admission and credit counting, elective backlog substitution, supplementary exams, and weekly study activity scheduling are separate flows. Without a departmental timetable, regular course placement follows the published curriculum and catalogue patterns.

## Verify

```sh
.venv/bin/python -m pytest -q experiments/prototype_1/tests
DATABASE_URL=postgresql://funda:funda@127.0.0.1:5434/funda \
  .venv/bin/python -m pytest -q experiments/prototype_2/tests/test_semester.py
```

The Prototype 2 integration tests run the public API with the loaded Postgres curriculum and CP-SAT. They cover programme-specific slots, fixed cores, a conflicting placement, personal caps, ordinary and first-year backlogs, a legacy record with missing repeat timing, and replanning after a pass or failure.
