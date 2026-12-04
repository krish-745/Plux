---
id: T248
type: task
owner: product-lead
status: open
stream: 1
links: [T207, T249, T250, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T248: Finish the calendar screens

**Why:** T207's calendar backend is on `wbs/1.22-t207-calendar` at `228d2aca`. Students need to see the day, and admins need a way to edit calendar entries.

**Do:** Coordinate the frontend owner to show calendar labels in the week and Today views, including holidays, exams and lighter fest days. Provide an admin screen to view and edit calendar entries using the calendar routes. Keep tentative dates clear and show the result of a change on the next request. Coordinate integration with the tech lead's merge window.

**Done when:** The week and Today show the correct labels; an admin can view and edit a calendar entry; a change is reflected on the next request and reset restores the seed. Record the frontend checks and branch or commit in this task.
