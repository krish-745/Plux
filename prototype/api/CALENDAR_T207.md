# T207 calendar integration

`seed/academic_calendar.csv` is the date source for labels, holiday status,
tentative flags, timetable swaps and cohort applicability. The prototype reads it
when its calendar resolver loads. Event labels are generic and overlapping facts
remain separate.

`POST /api/calendar/week` previews seven days. Student views map the simulated
clock to an anchored date, infer the cohort from available profile details, and
show calendar labels. Student calendar settings store holiday preference,
personal exam dates and free/class slots. A holiday has an optional
study offer; no session is scheduled unless the student opts in. Tentative
holidays keep the normal class timetable until confirmed. A recorded personal
exam schedule is used for that student's course selection and ramp; otherwise
institution-wide exam windows are the fallback. No personal exam dates are
inferred from those windows.

Planner weights and stress values live together in `calendar_rules.py` under
`CALENDAR_RULES`; each is proposed for product-lead review. Normal days have
weight 1.0. Holidays offer 0.3 by default and 1.0 after opt-in. Exam
days and exam-window days use 0.6. Heavy and medium event days use 0.4 and 0.7;
mid-semester breaks use 1.2, and vacations use 1.0. Heavy fest weekends are
capped at half the normal weekend total. These weights set daily minute offers.

Exam windows and heavy fest days defer new goal topics. During those weeks the
planner offers checks on degree-course topics with existing student evidence,
prioritising recorded exam courses. If no such checks are available, the plan
may be empty; new lessons are not presented as revision. The proposed revision
share is at least 60% of the plan. Starting 10 days before a known exam block, goal time ramps down to
half and degree-course time ramps up to 1.5 times normal. After the block, those
targets ramp back over 3 days. A reduced calendar day preserves the streak.

Events lower study weight but do not remove classes. Only a row explicitly
marked `no_teaching=true` removes the class timetable for that date. Swapped
weekday classes follow the student's cohort. Individual free/class slots are
used when scheduling sessions; this prototype does not import a timetable from
T206.

Admin overrides are read on each request, so a new holiday changes the next
plan. Reset clears overrides and personal calendar entries and restores the
CSV-backed calendar. Dates beyond the supplied calendar remain unknown. Direct
T206 timetable import, frontend changes and cross-term progression remain
outside this prototype integration.
