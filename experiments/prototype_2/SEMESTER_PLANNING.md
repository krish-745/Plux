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

1. Read the student's facts as of the requested time. Grade records at or above the ordinance pass line and explicit passed-course records count as completed. For earlier compulsory courses after first year with no result or reported failure, the draft can assume a probable pass when there is no clearance hold for that term. First-year passes require recorded results. The response lists those assumptions. Terms held up by a known first-year failure retain their outstanding core requirements. Elective completion requires a course record.
2. Read compulsory courses from `kg_courses` and DE, IDE and other published slots such as HSS from `kg_programme_slots`. Slot membership belongs to the student's programme. These slots have their own requirements, and there is no separate open-elective allowance. Each slot must have a consistent published semester across its options. Missing programme data or conflicting slot definitions produce an input error.
3. Generate course and term options. Required cores stay in their prescribed terms when feasible, with exceptions for repeats and courses deferred by a first-year block. Term-specific offering facts can rule out a course in a given term. Use an approved course from the correct elective group to fill each open slot. A completed option fills its slot, and one course is placed at most once.
4. Solve with CP-SAT. Each variable represents whether a course is placed in a given semester. Institute rules include the 28-credit and 32-contact-hour upper limits, the first-year completion rule, correct slot membership and term availability. The planner also applies the current-semester registration lock, approved additions, same-term exclusions that involve an elective option, rejected elective choices and placement requests. Required courses cannot be removed through the rejection list. Where a request conflicts with requirements, the solver can drop the request. Where requirements cannot all fit, it returns a valid partial schedule with the missing requirements and reasons.
5. Rank eligible options using the leading goal's L3 skill map. Each skill contributes its goal weight times `1 - (mean mastery + cautious mastery) / 2`. Cautious mastery comes from the skill model and accounts for uncertainty and recall. Skills the student knows with confidence contribute less. Course-to-skill links support ranking. A learning prerequisite alone creates no registration restriction.
6. Run the independent plan verifier before returning the result. The response exposes timetable choices, assumptions, recovery conditions and actual scheduled load. The solver excludes approved overloads and approved minor additions from its credit and contact-hour cap calculations.

IDE choices must belong to the student's curriculum slot and pass any published course-level permission. The local `ide_permissions.json` snapshot projects the verified `open_elective` rows and unambiguous `matched` aliases from unified backend's `seed/rules/rule.jsonl` and `seed/rules/course_code_map.csv` at the commit recorded in the file. When permission is missing, the planner holds the course until approval for the specific semester is recorded. `ide_permission_questions` lists missing permissions for requested courses or unfilled slots. A registration record or an approved online internship mapping already establishes permission for its term. The permission table does not add courses to slots.

The planner reads Project I and Project II from the programme's compulsory courses in PostgreSQL. Project II can follow a recorded Project I pass or a Project I repeat planned in an earlier semester. A projected repeat leaves Project II conditional on the pass. If the pair cannot be identified from the course titles, a verified pair can be supplied in `project_stages`.

Compulsory courses and required IDE, DE, and HSS slots take priority over optional additions and student preferences. The planner picks one eligible course per required slot. If the rules make a complete schedule infeasible, the planner reports each outstanding requirement and the rules that prevented it from fitting. Any partial schedule is a draft with those requirements still due. If the search limit prevents verification, the planner reports that limit.

## Backlog and overload inputs

Fields below go under `constraints["semester_plan"]` in `save_facts`. Save a new snapshot of the constraints when facts change. Existing profiles without the namespace use defaults.

| Field | Meaning |
| --- | --- |
| `failed_courses` | Course ID to most recent failed regular semester. This remains useful after a pass for tracking courses deferred by a first-year failure. |
| `passed_courses` | Explicit course passes, including passes recorded without a numeric grade. |
| `registered_courses` | Semester to the full list of registered course IDs. The current semester's list is locked. |
| `unregistered_semesters` | Semesters the student explicitly says they have yet to register for. Include the current semester to let the solver revise it. When registration is unconfirmed, the current draft follows curriculum and academic facts and is protected from changes based on goals or preferences. |
| `approved_withdrawals` | Approved periods with inclusive `start_semester`, `end_semester`, and `approved_by` from the institute. The planner leaves those elapsed terms empty and shifts the remaining curriculum by the total pause. A second withdrawal needs its own recorded approval. |
| `first_failed_semesters` | Historical first failed terms. The result API preserves the first known failure when a regular repeat fails again. |
| `repeat_pass_terms` | Course ID to recovery term when a repeat pass has been recorded. The result API writes this together with the pass. |
| `summer_recovery` | Even semester ending before summer, then course ID to an approved `repeat` or `supplementary_exam`. Both draw from the same three-course limit. A booked supplementary exam leaves a regular repeat as a fallback until the result is recorded. |
| `offered_semesters` | Course ID to confirmed regular terms. An empty list means no confirmed offering. An absent entry uses the catalogue pattern where it applies. A first-year repeat uses its course-specific approval as the offering. |
| `ide_permission_confirmations` | Semester to course IDs with `true` if the student confirms department approval and `false` if they want to leave the course out. This answers a missing-permission question for that course and term. Published restrictions still apply. |
| `approved_backlog_offerings` | Semester to courses approved for that student's regular repeat. The approval also excludes the repeat from that term's total credit and contact-hour caps. Existing records using `approved_backlog_cap_exemptions` still work. |
| `approved_dd_improvements` | Courses approved for DD improvement. A recorded DD and a known CPI below 5.00 are required. Missing information prompts a question before a plan is produced. An eligible repeat follows later course offerings, is exempt from both semester caps, and appears in the displayed load. |
| `cpi`, `consecutive_low_cpi_semesters` | Transcript CPI on a 0–10 scale and earlier low-CPI semesters, used for standing and overload. |
| `approved_overloads` | Semester to the specific course approved as an extra. Approval and eligibility are shown separately. |
| `approved_sem7_internship`, `sem7_internship_online_electives` | Approval for the semester 7 internship and a mapping of approved catalogue course IDs to eligible programme IDE slots. Each mapping supplies clearance for the substitution. Select at most two online IDEs with a combined total below 8 credits. |
| `econ_specialization_track` | Optional BS Economics track. Pick Data Analytics, Economic Theories, or Finance & Risk Management. Four distinct courses in semesters 7–8 must come from that track. With no track selected, the four can come from the combined Economics pool. Track courses are counted separately from fixed HSS and IDE slots. |
| `approved_minor_additions` | Semester to a mapping of approved catalogue course IDs to minor IDs. Each course must belong to that minor in `p2_minor_requirement`. Retain past approvals for completed minor additions. Request courses through `placements`. The plan can use only one minor across semesters. Approved additions are exempt from the credit and contact-hour caps in that semester and appear in the displayed load. |
| `approved_minor_semester_exceptions` | Semester to course IDs explicitly approved by the department for that different semester. The mapped semester is the default timetable. An off-semester placement needs both the addition and exception approvals. |
| `admitted_minor_id` | The minor the student reports being admitted to. This loads its compulsory courses and choice groups automatically and permits standard placements without individual course approvals. A minor on the transcript also establishes admission. |
| `minor_academic_focus` | The student’s answer to the first-year minor eligibility study offer. `Onboarding.set_minor_academic_focus(student, at, enabled=...)` saves the answer and rebuilds the week. |
| `mutex_course_pairs`, `rejected_courses` | Pairs of curriculum courses to keep apart and elective options the student declines. A pair can contain two elective options or one compulsory course and one elective option. The planner tries to keep the pair apart while filling the required slots. If the preference conflicts with programme requirements, the planner drops it and lists any courses that must still be taken together in `unmet_course_pair_preferences`. Pairs of two compulsory courses are ignored and listed in `ignored_course_pairs`. |
| `last_semester` | Optional final elapsed semester to request in the plan. The normal horizon is 8. The planner limits the request to the recorded approval. |
| `academic_records.degree_extension_approved_through` | Record the last elapsed semester the institute approved, from 9 through 12. Withdrawals count toward this limit. The plan reports when an extension still needs confirmation. |

The plan exposes `major_semesters`, `minor_semesters`, and separate credit and contact-hour subtotals. Combined load still describes the actual time and credits scheduled.

For Physics, `minor_choices` reports one choice per published option group. The planner ranks approved, offered options using the main goal’s skill weights and skips courses in `rejected_courses`. If a group has no workable option, the plan reports it as unfilled and explains that the requirement cannot be met with the current choices.

`minor_required_courses` reports which compulsory courses are completed, scheduled, or unfilled. A department-approved semester exception can move a curriculum course for an admitted student. Recorded minor passes satisfy minor requirements only.

Before the student confirms admission, `minor_recommendations` shows up to three matches for their leading goal. It ranks known skill coverage, flags courses with unmapped goal weights, and leaves admission to the student’s report.

`minor_eligibility` explains the 7.5 CPI minimum, including when CPI is unknown or the student already has a confirmed minor. First-year students below the cutoff can opt in to more study time for their courses while they work toward eligibility. The weekly planner then targets at least 65% of discretionary study time for academics when the available course days allow it.

The minor catalogue lives in `p2_minor`, `p2_minor_course`, and `p2_minor_requirement`. Approved minor placements and minor transcript credits read these tables. `p2_minor_course_goal_weight` has a row for every minor course and current goal. Initial weights reuse verified skill tags where available. An unmapped weight stays NULL. Missing minor contact hours remain unknown in the displayed load. Graph refreshes add new goal rows and refresh inherited weights while preserving curated weights.

Course titles, credits, and lecture, tutorial and practical hours come from the supplied revised curriculum. Each course records the PDF page and snapshot hash. Use the minor table’s credit and hour values for minor courses shared with a major.

`p2_minor_course_syllabus` records whether a description is verified or drafted from related material. Only verified syllabus evidence contributes goal weights.

Record a minor grade with `CourseGrade(..., minor_id="physics")` through the normal grade API. Existing grade records and grades entered without a minor ID belong to the major transcript. A course can appear on one transcript only. `Onboarding.transcripts(student, at)` returns separate records, with credits earned from recorded passes only. If a passed course has no catalogue credit value, its transcript reports an unknown earned-credit total.

Each transcript preserves grade attempts and uses the best grade per course for `recorded_cpi`. Each term's SPI uses its own grades, including the new grade for a repeat. Supply `CourseGrade(..., semester=...)` to attribute a grade to a term. Summer results are reported separately. The repeat result API accepts an optional normalized `grade` from 0 to 1 and records it in the repeat term. The transcript indices cover the available graded records. The planner still accepts official CPI and SPI as profile inputs for advising.

For a first-year backlog, record the student's course-specific permission in `summer_recovery` for summer or `approved_backlog_offerings` for a regular semester. That permission also confirms the offering. The planner can use a later approved summer or regular semester after the failure. Summer recovery shares a three-item limit with supplementary exams. The backlog stays open if no approved route fits. A legacy `not_passed` entry still needs the failure term before the planner can schedule recovery.

A first-year failure can hold up third-year courses. If recovery is planned before those courses, the response marks them conditional on passing. Ordinary course backlogs do not create extra registration blocks. After a first-year pass, deferred compulsory courses remain in the plan or in its outstanding requirements.

Missing first-year results and unresolved first-year attendance debarments hold third-year courses until a pass or an approved first-year exception is recorded. The planner can still schedule recovery. The `first_year_clearance` response names outstanding courses, asks for results or approval through the Faculty Advisor and HoD, and flags affected registrations for review.

Attendance-debarred courses with a theory component follow the same recovery rules as failed theory courses. An approved supplementary exam counts toward the summer limit and requires an unused attempt. Practical-only courses use their regular re-registration route.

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
| `programme.backlog_recovery` | Summer repeats, approved supplementary exam bookings, regular routes, and conditional courses while recovery is pending. |
| `excluded`, `mus`, `dropped_requests` | Reasons candidates were excluded and constraints involved in unsatisfied requests or placements. |
| `assumed_passes`, `self_paced`, `standing`, `overload` | Inferred previous passes, goal skills left uncovered by courses, academic standing, and overload status by term. |

This slice covers semester course scheduling. Minor admission and credit counting, elective backlog substitution, supplementary exam results, and weekly study activity scheduling are separate flows. Without a departmental timetable, regular course placement follows the published curriculum and catalogue patterns.

## Verify

```sh
.venv/bin/python -m pytest -q experiments/prototype_1/tests
DATABASE_URL=postgresql://funda:funda@127.0.0.1:5434/funda \
  .venv/bin/python -m pytest -q experiments/prototype_2/tests/test_semester.py
```

The Prototype 2 integration tests run the public API with the loaded Postgres curriculum and CP-SAT. They cover programme-specific slots, fixed cores, a conflicting placement, personal caps, ordinary and first-year backlogs, a legacy record with missing repeat timing, and replanning after a pass or failure.
