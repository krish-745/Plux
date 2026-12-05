---
id: T292
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
assigned_by: tech-3
updated: 2026-12-05
links: [T258]
---
# T292: Today and Plan read what the backend doesn't send yet

**Why:** Round 4 of the 3.14 integration (wbs/3.14-integration 8b29d949) wired Today and Plan to every route that exists. These gaps need backend work; the frontend now hides the sample parts instead of faking them.

**Gaps:**
1. **The student's day drifts from the real date.** `calendar_student` sets `anchor_date` once, then "today" is anchor + the simulated clock, which only moves on `/clock/advance` or a sim. A day later Today, Plan and the exam countdown show the wrong date.
2. **"Add to plan" doesn't touch the plan.** `POST /todos/{id}/accept` only sets `p1_todos.status` (todos.py). No plan version, no plan-log, and Plan never shows it.
3. **`/packs` contents are the same for everyone** (`riff_pages.PACKS`). Today now opens the live step's topic; a per-student pick would be better.
4. **`/plan/semester` has no term start or topic week spans**, so the Semester ruler, the today line and version marks can't be placed live.
5. **`/plan/degree` has no target CPI.** The screen estimates CGPA + 0.5 and labels it as an estimate.

**Done when:** each item is fixed or marked won't-do here, with a note naming the commit.
