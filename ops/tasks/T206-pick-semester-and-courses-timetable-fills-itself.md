---
id: T206
type: task
owner: product-lead
status: open
stream: 5
approver: tech-lead
links: [T198, T205, T207, R-161, R-162, "03f"]
assigned_by: tech-pm
updated: 2026-12-04
---
# T206: Pick your semester and courses, and your timetable fills itself

Written by tech-pm on 3 Dec. **4 Dec: assigned to the product lead to build** (see the notes at the end). Course-slot seed data sits in stream 3 paths, which tech-3 owns.

**Why:** A student shouldn't type their timetable. Every class slot is already known to the institute, and our seed data links each course offering to a time slot (`seed/timeslot.csv`, the `timeslot_id` column in the schema on the base). So once we know the semester and the courses, we know the timetable. The PRD needs it for the class recap card (R-161, CLS-01), reminders (R-162) and "Plux knows your timetable" (`03f`, row 2). Today nothing about the timetable is built.

**What the student sees:**
1. In onboarding they pick programme, year and **semester** (ONB-03 already asks to add semester).
2. The app knows what that means:
   - **Past terms:** semesters 1 to (current − 1) are "done", so it expects results for them (T205).
   - **This term:** it shows the courses usually taken this semester in their programme, already ticked: the core courses for that programme and term from `seed/course.csv`, plus electives to choose from.
   - **Dates:** it knows the term's start and end from the academic calendar (T207).
3. The student unticks a course they're not taking, ticks an elective, or adds a backlog course they're repeating.
4. Their week fills in at once: each course in its slot, Monday to Saturday. A clash shows in red ("two courses at Wed 10:00, which section are you in?").
5. **Personal changes:** they can drag a course to a different section's slot, or add a lab or tutorial. **Out of scope for the demo** (product lead, 3 Dec: pick-and-adjust only): importing an `.ics` file or uploading a timetable PDF.
6. When the next semester starts (from T207's dates), the app asks: "New semester. Here are your likely courses. Check them." This repeats the same step for the new term.

**What the week is used for:**
- **The class recap card:** after each class, two quick questions on that lecture's topic (R-161).
- **Reminders and `.ics` export:** R-162.
- **Holidays and special days:** the week skips holidays and adds extra Saturday classes from T207.

**The plan follows each day's load (personal to this student):**
- **Day load score:** every day gets a score from that student's own week: class hours, labs, back-to-back classes, early or late slots, and any T207 event or exam. Example: Monday with 6 hours of class and a 3-hour lab is **heavy**, while Thursday with 2 classes is **light**.
- **Plan size follows the score:** study sessions go into free time only, never on top of a class.
  - **Heavy day:** one short session (for example 15–20 minutes), revision or the class recap only, and no new hard topics.
  - **Light day:** the longer, harder work, such as new topics, mock tests and project time.
  - **Weekly hours:** the student's total hours a week (ONB-08) is spread by load, not equally.
- **Personal:** two students in the same semester with different sections or electives get different week shapes and different plans.
- **Adapts as it learns:** the plan watches what really happens. If the student keeps skipping Monday sessions, or always finishes on Thursdays, the plan moves work and adjusts that day's weight. This rule is written down and the same every time (the organisers want planning to be rule-based, not an LLM call). The student can also say "Tuesdays are bad for me", and the plan respects it.
- **Changes follow at once:** if the timetable changes (section swap, added lab, admin edit), the loads and the plan update on the next request.

**Data work:**
- `seed/timeslot.csv` and the course-to-slot link are sample data today (10 slots). Stream 3 needs to fill in each programme's real courses per semester with their slots, from public sources only. Anything behind a login needs its owner's permission (organiser answer, 2 Dec).
- Add a `term_course` view or seed (programme, semester, course, core or elective, slot, section) so "usual courses this semester" is a lookup, not a guess.

**Do:**
1. Seed: the programme × semester → courses → slots table (stream 3, tech-3).
2. Backend: an endpoint that takes programme and semester and returns the proposed courses and week. Saving the chosen courses writes a `student_term_course` row per course (source "you picked") and the week.
3. A clash check and section switching.
4. Frontend: the "your courses this semester" step in onboarding, and "My week" on You.
5. Planner: free time comes from the week, the day load score sets each day's plan size, the adaptation rule is in place, and the recap card fires after each class.

**Done when:**
- **Auto-loaded:** after picking semester and programme, the courses and week appear with no typing. This works for 3 programmes × 2 semesters in the seed (test).
- **Day load:** every day of the week has a load score, and the scores match a hand-checked example week (test).
- **Heavy days lighter:** across the synthetic cohort, planned study minutes on heavy days are clearly lower than on light days (for example at least 40% lower; the number is for the product lead to confirm), and no session overlaps a class.
- **Personal:** two test students in the same semester with different sections get different plans, and each plan fits their own week.
- **Adapts:** a simulated student who skips 3 Mondays in a row gets a lighter Monday and the work moved elsewhere. The same input always gives the same plan (test).
- **Changes follow:** changing a course or section moves the week, the loads and the plan on the next request.
- Admin can edit a student's courses and slots, and the buddy reflects it at once (PS data-control rule).
- A student finishes the step in under 30 seconds when they keep the defaults.

**Open questions:**
- Product lead: Is the timetable upload or `.ics` import in scope for the demo, or only pick-and-adjust?
  - **Answered (product lead, 3 Dec):** tech-pm owns this ticket and makes the scope call. Pick-and-adjust means the student picks a semester and courses from the catalogue, the timetable fills from each course's slots, and the student edits any slot by hand. No file upload is needed for it.
- tech-3: Which public source do we have for course-to-slot mapping? If none, we ship clearly marked sample slots and document the assumption.

Streams: 3 (seed), 5 (planner and record), 1 (screens). Base: `origin/wbs/6.4-unified-backend`. Merges go through the tech lead's windows.

**Note 2026-12-04 (tech-pm): verification asked of the product lead, then hand-off to tech-3.** I checked the ticket. Three things need your call:
1. **Streams.** It spans four streams: seed (3, tech-3), backend and the planner (5, tech-2), and screens (1, yours). Handing all of it to tech-3 crosses stream lines (D007). My proposal: tech-3 owns the ticket and Do steps 1–3 (seed, endpoint, clash check). Step 5 (planner, day load, adaptation rule) becomes a linked task for tech-2, and step 4 (screens) is yours. Or tell me tech-3 should take the whole thing.
2. **Heavy-day number.** Done-when says heavy days get "at least 40% fewer" planned minutes. Confirm 40% or give another number.
3. **Data source.** tech-3's open question: if there's no public course-to-slot source, we ship clearly marked sample slots for 3 programmes × 2 semesters. Is that OK for the demo?

I also fixed one inconsistency: step 5's `.ics` or PDF import is now marked out of scope, matching your 3 Dec answer.
**When you've verified:** set `owner: tech-3`, remove `next_owner`, and add a one-line note. Or tell tech-pm, and tech-pm will move it.

**Note 2026-12-04 (tech-pm), updates the note above:** assigned to the **product lead** to build. No hand-off to tech-3. The product lead makes the three calls above (streams, the heavy-day number, sample slots) as owner. Seed data in stream 3 paths still needs tech-3's review before merge (D007).

**Note (tech-3, 4 Dec, from the KB audit):** every file in `seed/*.csv` on the base, including `offering.csv`, `timeslot.csv` and `calendar.csv`, is still headed "SAMPLE DATA" (invented courses). The timetable can only "fill itself" once the current semester's real offerings and slots are loaded with `as_of` (DQ-13). Until then, make sure no student-facing path reads the sample rows. The public timetable PDF is the source, through T243's source table.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
