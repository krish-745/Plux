# Academics, career goals, and the 2026 calendar

The PostgreSQL-backed Prototype 2 [semester planner](semester.py) returns an `academic_year` alongside the verified degree plan. The [weekly planner](weekly.py) returns the days, activity blocks, and applied split for one study week. The [calendar fixture](academic_calendar_2026.json), [ordinance summary](../../Ordinances_Rules.md), and [product calendar requirements](../../docs/product/systems.md#87-the-institute-calendar) define the inputs and boundaries.

## What the student gets

Funda first checks which courses the student can take. During the semester it makes one study plan from the time the student actually has. Required coursework and exams go first. The planner uses the remaining time for reviews, help with weak course topics, career-goal work, and activities that serve both. If the student changes their goal or study time, or a quiz shows they need more help, the next plan says what changed and why.

The student can set a CPI floor, choose how strongly to protect it, and provide actual exam dates, summer registrations and project dates. The same calendar can yield different plans for two students with different commitments.

## 1. Read the calendar day by day

Use the time zone in the fixture, `Asia/Kolkata`. Convert the planning timestamp before computing the local Monday and the date of each event. Treat date ranges as inclusive. A weekly plan can contain more than one kind of day. Its headline can describe the most urgent event, while the allocation uses the days remaining in their actual phases.

| Calendar context | What the planner does |
| --- | --- |
| Registration and add/drop | Show the correct dates for the student's cohort. Draft or update the semester plan from recorded registrations and preferences. Change the registered roster on a confirmed registration or approved edit. |
| Regular instruction | Use the teaching dates and any timetable swaps for the student's cohort. Spring instruction starts Jan 6. Autumn continuing students start Jul 28 and 2026 entrants start Aug 4. |
| Ten days before an exam | Start revision exactly ten calendar days before the applicable exam or session. Use an actual course date when available. A generic term window can signal likely revision time without inventing a course exam date. |
| Exam or assessment | Protect the dates of applicable exams and confirmed make-ups or projects. Freeze streak pressure on actual exam days where that product surface supports it. Invite the student to enter marks afterward. |
| Mid-semester break | Pause regular class scheduling on the listed break days. Keep deadlines, due checks, and recovery work visible. Give more of the remaining time to the goal when it fits. |
| Long UG vacation | Pause new regular coursework. Use the remaining time for the student's goal and due reviews that protect the goal or upcoming prerequisites. Keep confirmed exams, projects and summer recovery work where they apply. |
| Summer instruction | Apply the Monday-to-Saturday timetable to students taking a summer repeat. A supplementary-only student gets preparation and the confirmed exam without inheriting the full summer class timetable. |
| Results and semester end | Offer a grade-entry reminder and refresh recorded standing and backlogs when results arrive. Draft the following term at the checkpoint. Record course grades and promotions from verified updates. |
| Unknown dates | Use the standard weekly planning behavior and mark institutional dates as unknown. Keep real commitments supplied by the student. For a week crossing the fixture boundary, classify only dates supported by the fixture. |

### How overlaps work

1. A confirmed exam, make-up or project is a dated commitment for that student. It stays visible in a break or a holiday. A general mandatory assignment consumes study time and stays labelled as coursework. Only actual exams start an exam sprint.
2. A generic institutional exam window applies to the relevant enrolled term. For term-wide exam windows, the fixture notes that Spring ESE excludes May 1 and Autumn ESE excludes Nov 24. Represent those two dates as explicit exclusions in the resolver input or a verified calendar migration. Keep both dates in their wider exam-week context. A confirmed exam supplied by the student or admin takes precedence over the institutional default.
3. Regular term, summer instruction and vacation depend on the student's cohort and commitments. A 2026 entrant is selected by recorded intake or an explicit cohort setting. If intake is unknown, show ambiguous dates as unknown or ask for it. Semester number alone can misclassify repeaters and transfers.
4. Holidays and timetable swaps describe what happens on an individual day. For example, Nov 19 and 20 follow the Monday timetable for continuing students. A confirmed closure takes priority over a timetable swap. A tentative holiday can be shown with its status. A holiday, swap or break changes class metadata and never adds study hours to the student's declared budget.

The [resolver](calendar_plan.py) applies policy to the source dates. Spring's monthly teaching-day subtotal is 67 and the declared total is 70 with three make-up Saturdays mentioned. The reported totals are available as source metadata. The Autumn note about Aug 26 versus Aug 27 is a flagged source discrepancy. The resolver uses the explicit Aug 26 holiday entry and retains the tentative flag. The source calendar PDFs still need independent verification.

### Dates to exercise in replay

| Date or week | Expected behavior |
| --- | --- |
| Feb 11 / Feb 21 | Spring mid-semester revision begins ten days before Feb 21. The exam window runs through Mar 1. |
| Mar 2–6 | Spring mid-semester break. Holi on Mar 4 remains a separate day event. |
| Apr 29–May 7 | Spring end-semester window. May 1 is a holiday excluded from the generic sitting dates. |
| Jun 1 / Jun 14 | A student with no recovery is on UG vacation. A repeat student gets summer teaching and exam prep. A supplementary-only student gets their own prep and dates. Jun 14 is a Sunday exam date for the summer term. |
| Jul 27–Aug 9 | The continuing and 2026-entry tracks have separate registration, induction, and teaching dates. |
| Sep 28–Oct 5 | September exam and break days can share a week. An eligible student sees the Oct 4–5 make-up. The Oct 2 holiday remains visible. |
| Nov 19–30 | Keep both timetable swaps and the start of Autumn end-semester exams on Nov 21. The exam date takes priority for Nov 21. Show Nov 24 as a holiday within the exam period. |
| Dec 1–6 | Winter vacation starts Dec 1. Confirmed projects and make-ups retain their own dates. |
| Dec 7–13 fixture | Dec 7 is the week start. The fixture exam is on **Dec 11**, so it gets priority even during vacation. Its ten-day revision window is Dec 1–10, inside the available study budget. |
| Jan 4–5, 2027 | Show the Jan 4 registration. The fee window extends to Jan 5 as event metadata. Jan 5 is outside the fixture's declared coverage for class phases. |

## 2. Choose the semester's courses

Use [semester.py](semester.py), the [course solver](../prototype_1/macro.py), and the existing verifier. The verified rules for prerequisites, credit and contact-hour ceilings, offering terms, backlogs, minors, and approved exceptions still decide which placements are legal.

| Advising mode | When it applies | Effect on a draft |
| --- | --- | --- |
| Recovery | Known CPI below 5.0, an open first-year backlog, or two or more other confirmed backlogs | Prioritize recoverable courses. Use a proposed preference for 20 credits and 24 contact hours if that fits the required plan. |
| Protected growth | Below the student's chosen CPI floor, or one other confirmed backlog | Prefer a draft near 24 credits and 28 contact hours and preserve goal-aligned elective options within the degree rules. |
| Accelerator | Known CPI of at least 8.0 from semester 5, with no recovery need and the stated floor met if one exists | Recommend goal-aligned options. Explain the approved route for requesting one extra course if eligible. |
| Standard balanced | Other students, including students who haven't reported a CPI | Start from the existing verified planning behavior and the student's stated preferences. |

The proposed lighter loads are optimization preferences. The common first-year loads are 23.5 and 22.5 credits, so a 20-credit preference must allow a legal schedule with required courses over 20. Use positive slack penalties only in the solver objective. The verifier uses the existing counted-load rules, including applicable approved exceptions to the regular 28-credit and 32-contact-hour ceilings. Require recorded approval before scheduling an overload. Existing standing rules apply. If a required course cannot fit, surface the specific reason and recovery route.

Use recorded CPI and SPI when supplied and label missing values unknown. Keep transcript facts, planning assumptions and future passes distinct. If actual credit progress is incomplete, omit forecasts that depend on it. Any goal CPI suggestions require confirmation before they act as the student's floor. The job, placement and graduate admissions claims in the original draft have no supporting data here, so they supply no automatic cutoffs.

## 3. Build one study budget

1. **Count the time available.** Start with the student's outside-class study budget, subtract time already spent in that local week and apply the session limit. Use dated availability when provided. With only a weekly total, use relative day weights to suggest the split. Show an ordered weekly plan until real availability supports booking actual slots.
2. **Fit required work first.** Schedule exam preparation, assignments and other real commitments by their deadline and priority. Keep the existing mandatory shortfall visible. Show past deadlines as overdue. Deduplicate the same exam or workload entered through both the calendar and the student's work list. Calendar events with no work estimate affect priority and explanation. They consume minutes only once a real study block is allocated.
3. **Schedule eligible due reviews.** Take a bounded share of the remaining time, with time-sensitive or prerequisite reviews first. If ordinary reviews do not fit, show why and preserve their review dates. In vacation, keep reviews for active goal skills, their foundations and the prerequisites of upcoming registered or confidently planned courses. If the upcoming courses are unknown, show that gap and use the goal filter. Record which course reviews were postponed. Fit accepted optional work from the remaining discretionary time, subject to the same calendar and budget rules. Show optional work that was deferred.
4. **Split the remaining study time.** Start ordinary weeks at the existing 60% academic share. A disclosed CPI below the chosen floor, falling SPI, confirmed backlogs, or weak **observed** evidence in current courses can increase it. Add a ten-day exam lead-up and stronger exam-day weighting where applicable. Use a modest goal-heavy split on ordinary mid-sem break days and no new regular coursework on vacation days. A recovery student can still use break time for the work they need. Treat the coefficients and time-share limits as prototype settings. Set and pin them in the allocator's unit tests, then check them on representative replays before approving defaults.
5. **Offer the student a choice.** `BALANCED` applies the recommended split. `PROTECT_CPI` can shift discretionary time toward live academic work. `GOAL_SPRINT` can shift time toward goals in safer periods. A requested sprint and a dated sprint use the same adjustment. Lock the reduction while preparing for or taking an exam, during active backlog recovery, or when known CPI is below the prototype safety margin of 5.5. If CPI is unknown, use Balanced when safety cannot be established and explain the missing input. All presets keep required work and the study budget intact.
6. **Use overlap to improve the order.** If an Algorithms activity helps both the course and a software interview goal, label both reasons on one block. Count its minutes once toward the study budget and count its academic allocation once. Prefer overlapping work among similarly urgent candidates. Measure overlap on canonical skills and record goal prerequisites separately. A fixed quota for overlap can leave minutes unused or starve a due course topic, so reserve the academic share for the course pool and let priority choose within it.
7. **Respond to learning.** If quizzes expose a repeated miss, use an available explanation and an independent fresh check. Use actual observations for any mastery signal, with coverage and recency. Treat missing or untested skills as unknown. If the planner lacks an eligible question or lesson, return a reason. Keep already completed work out of the revised schedule.

For mixed weeks, assign the discretionary minutes to local days using actual availability or the documented weighting above. Apply the appropriate share to each day's minutes, then sum the academic and goal totals. Count each minute exactly once after subtracting required work and reviews. If a pool has no feasible activities, show unused minutes or allow a compatible activity to use them. Vacation academic practice remains limited to confirmed commitments and the eligible reviews described above.

## 4. Implementation order

| Step | Implementation | How to verify |
| --- | --- | --- |
| 1 | Add a pure calendar resolver for local dates, cohort, applicable summer registration, real dated commitments, and holiday or swap overlays. Return day states, source confidence and the next relevant dates. | Date-table cases above run without a database. Verify ten-day start, exact exclusions, missing cohort, summer repeat versus supplementary, and mixed/boundary weeks. |
| 2 | The [study allocator](split_allocator.py) starts at 60% in normal teaching, adds 10 percentage points during exam preparation and 20 during exams before the risk and preset adjustments, and caps due reviews at roughly one-quarter of time after required work. These are prototype defaults. | Check unknown CPI or mastery, shortfall under time changes, guarded goal sprints, mixed days, and once-only time for overlapping skills. |
| 3 | Wire the resolver and allocator into [weekly.py](weekly.py). Keep the current or last accepted semester plan as the term snapshot for answer-driven replans. Fetch or recompute it when the week, registration or relevant planning inputs change. Read course and prerequisite skills using canonical IDs. Preserve version history and record affected blocks, calendar inputs and decision reasons. | Replay strong and weak answers, the same timestamp in UTC and Asia/Kolkata, and the supplied Dec 7–13 workload fixture. Verify 300 minutes scheduled from 420 required, a 120-minute shortfall, and that the optional 60-minute block is deferred. |
| 4 | Add the objective preferences to [semester.py](semester.py) and [macro.py](../prototype_1/macro.py) once the calendar and weekly split are verified. Keep registered courses stable between approved edits. | Keep the existing semester and ordinance tests. Add a case where required courses exceed the preferred 20 credits, an eligible overload without approval, an approved exception, and a first-year backlog that blocks a third-year course. |
| 5 | Evaluate across teaching, exams, breaks, summer recovery and an out-of-coverage week. Compare the resulting plans with the current weekly planner before choosing the final coefficients. | Zero hard-rule or time-budget violations. Review evidence-sensitive changes, deferred required work, time spent per activity, missing-material cases, and explanations. |

This work targets Prototype 2. The unified research loop is a separate follow-up if the study policy is selected for comparison. The product requirement is a realistic and explained plan under real constraints. See the [PS rubric](../../docs/PS.md#7-evaluation-framework) and the [December workload fixture](../../evals/fixtures/adobe_case_1_study_load.json).

## Planner inputs

Pass these in the student's existing `constraints` through `Onboarding.save_facts`.

| Section | Fields |
| --- | --- |
| `academic_calendar` | `cohort`, optional `autumn_semester_2026` anchor for atypical progression, and `commitments` with `id`, `kind`, `on` and optional `course_id` |
| `semester_plan` | `goal_cpi_target`, `cpi`, `spi_last`, `split_preset`, `goal_sprint_windows`, and `registered_courses` by semester |
| `weekly_plan` | Existing workload `items` and rejections, optional `available_minutes_by_date`, `completed_minutes` by workload item ID, and `other_study_minutes_by_date` for recorded work outside the weekly answer log |

Dates outside the supplied year's coverage stay unknown until another institutional calendar is provided. The weekly API returns an ordered list without appointment times. When dated availability is supplied it also assigns blocks to dates. Exam and results reminders and streak-protection flags are planner data for the product to consume.
