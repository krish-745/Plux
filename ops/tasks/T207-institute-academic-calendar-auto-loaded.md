---
id: T207
type: task
owner: tech-1
status: open
stream: 3
approver: tech-lead
links: [T206, T205, R-161, R-162]
assigned_by: tech-pm
updated: 2026-12-03
---
# T207: The institute's academic calendar, loaded into the app

Assigned to the product lead by tech-pm on 3 Dec. The seed file sits in stream 3 paths, so tech-3 reviews it before merge.

**Why:** The buddy plans a student's weeks, but it doesn't know which days are holidays, when exams are, which Saturday has extra classes, or when the cultural or sports fest takes the whole campus away. Today `seed/calendar.csv` only has term start and end dates (9 rows, sample data). So the plan can put a heavy study day on Diwali or the fest weekend, and it won't slow down before mid-sems. Students don't want to type this, and they shouldn't have to: it's the same for everyone, so it ships with the app.

**What it holds** (one row per day or date range; a new `seed/academic_calendar.csv` or an extension of `calendar.csv`):
- **Term dates:** start, end, last day to add or drop courses, and registration days.
- **Exams:** quiz weeks, mid-semester exams, end-semester exams.
- **Holidays:** national and festival holidays, and mid-term breaks.
- **Swapped days:** "Saturday follows Monday's timetable", or extra class days.
- **Events:** cultural fest, sports fest, tech fest, placement season, and convocation. Each has a **load** level (light, medium, heavy) that says how much study time to expect.

**How the app uses it (automatically, no student input):**
1. **The week (T206):** holidays have no classes, swapped Saturdays get that weekday's classes, and the class recap card follows these days.
2. **The planner sets weight and stress by the calendar:**
   - **Day weight:** each calendar day adds to T206's day load score. Exam days and fest days add a lot, holidays add little. So the plan size follows both the student's own week and the institute's calendar.
   - **Stress windows:** mid-sems, end-sems, submission weeks and fests are high-stress periods. In them the plan:
     - asks for less;
     - switches to revision of the exam's courses;
     - stops adding new goal topics;
     - keeps streaks safe, so a lighter week doesn't count as a break.
   - **Ramp before exams:** 7–10 days before an exam block, the plan raises time on the degree's own courses step by step and lowers time on goal work. After the exam it ramps back.
   - **Holidays:** these are free days, so the plan can offer more work. It only offers, it never forces. The student can say "I'll study on holidays" or "holidays are off".
   - **Personal:** two students get different plans in the same week. One with 3 exams on Monday gets a lighter weekend before it. One with no exam that week doesn't. The rule is the same and written down; only the inputs differ.
3. **Reminders:** "Mid-sems start in 10 days", or "Fest this weekend, so your plan is lighter. Catch up Monday."
4. **New term:** when a term ends, the app moves the student to the next semester and asks them to confirm courses (T206) and upload new results (T205).
5. **Simulation:** the semester simulation and demo use these dates, so "advance the semester" lands on real-looking weeks.

**Rules:**
- **Sources:** public sources only, meaning the calendar the institute posts without login. Anything behind a login needs the owner's permission (organiser answer, 2 Dec). Cite the source in the seed metadata.
- **Anonymity:** anything we submit must not name the institute (`docs/anonymity.md`). Use generic names ("cultural fest", "sports fest"), not the real fest names, and keep the institute's name out of the file. `scripts/anonymity-check.sh` must pass.
- **Fallback:** if we can't use the real calendar, ship a realistic sample one, clearly marked `# SAMPLE DATA`, and say so in the README.
- **Admin edits:** admin can add or move a day (for example a holiday announced late), and the plan updates on the next request (PS data-control rule).
- **Loaded at startup:** it is plain CSV, loaded at startup, and the reset command restores it.

**Do:**
1. Collect the public calendar (tech-3 reviews the seed file) for the current and next semester, and turn it into the CSV above with generic names and a source line.
2. Backend: load it at startup and add a small "what kind of day is this date" function (class day, holiday, exam, event with load, swapped day).
3. Planner (stream 5): read day type and load when placing study sessions and sprints.
4. Frontend: the week and Today show the day's label ("Holiday", "Mid-sem exam", "Fest, light plan").
5. Admin page: view and edit calendar rows.

**Done when:**
- **Auto-loaded:** the calendar loads at startup with no student input. Every date in the semester returns a day type and weight (test).
- **Weight:** a test over one full semester shows:
  - no study session on a holiday unless the student opted in;
  - swapped Saturdays get the right classes;
  - each day's plan size follows calendar weight plus the student's own week (T206).
- **Stress windows:**
  - in exam weeks, no new goal topics are added and degree-course revision is at least half the plan;
  - a revision ramp runs in the 7–10 days before each exam block;
  - the fest weekend plan is at least 50% lighter than a normal weekend;
  - all these numbers are for the product lead to confirm.
- **Personal:** two test students with different exam days in the same week get different plans, each lighter around their own exams.
- **Changes follow:** an admin adds a surprise holiday, and the plan for that day changes on the next request.
- `scripts/anonymity-check.sh` passes on the new seed file.
- Reset restores the original calendar.

**Open question for the product lead:** use the real public calendar (anonymised) or a realistic sample? The real one helps the demo feel true. The sample one has zero anonymity risk.
- **Answered (product lead, 3 Dec): the real public calendar.** Keep its dates and term structure, strip the institute's name, logo and URLs, and pass `scripts/anonymity-check.sh` before any push.

Streams: 3 (seed), 5 (planner), 1 (screens). Base: `origin/wbs/6.4-unified-backend`. Merges go through the tech lead's windows.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
