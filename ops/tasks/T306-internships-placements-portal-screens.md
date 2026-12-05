---
id: T306
type: task
owner: product-lead
status: blocked
stream: 1
approver: tech-lead
assigned_by: tech-pm
depends_on: [T305]
links: [T305, T034]
updated: 2026-12-06
---
# T306: Show internships (3rd year) and placements (4th year) in the student screens

**Blocked until T305 is done.** tech-1 adds the India internship and placement rows to the dated seed in T305. You see this ticket as ready when T305 is closed and the rows are on main.

**Why:** Students in 3rd and 4th year need openings and a hiring calendar that follow their goal and month. The data decision (static dated seed, no DB migration) is in T305. tech-pm's local preview of what each view could show: [overview](../handoffs/2026-12-06-internships-seed/overview.html).

**Do (after T305):**
- 3rd-year view: internship openings by name for the student's goal, the last-30-days list, and the yearly programme calendar.
- 4th-year view: placement openings by name, and the placement calendar (apply, tests, joining months).
- On Today, offer a change-card "Applications for <goal> open in <month>": the student accepts it (becomes a to-do with the apply link) or declines.
- Show "as of <date>" on every row; hide a row after its `refresh_days`.

**Decide (yours):** whether the two views are tabs in one screen or separate screens; whether the card goes on Today only or also in Plan.

**Done when:** a student with a goal and a year sees named openings and the calendar, accepting the card creates a to-do, and every row shows its source date.
