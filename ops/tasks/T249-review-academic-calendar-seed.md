---
id: T249
type: task
owner: tech-3
status: open
stream: 3
links: [T207, T248, T250, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T249: Review the academic calendar seed

**Why:** T207 uses real public calendar dates with generic labels. The seed needs the source owner's review before merge.

**Do:** Review `seed/academic_calendar.csv` on `wbs/1.22-t207-calendar` at `228d2aca` against the public calendar. Check term and exam dates, all 17 holidays, tentative flags, no-teaching days, cohort-specific dates and timetable swaps. Keep source documents and identifying names out of the repository and task notes.

**Done when:** Record the review outcome and any corrections needed on this task. Confirm the seed has generic labels and no identifying source details; run the applicable anonymity check and report any pre-existing unrelated failures separately.
