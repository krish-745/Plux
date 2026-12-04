---
id: T250
type: task
owner: tech-pm
status: open
stream: 2
links: [T207, T248, T249, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T250: Coordinate review of calendar planner numbers

**Why:** T207's calendar weights and planning rules are proposed values, not yet confirmed by the product lead.

**Do:** Bring `CALENDAR_RULES` in `prototype/api/calendar_rules.py` on `wbs/1.22-t207-calendar` at `228d2aca` to the product lead for review. The proposal is: normal 1.0; holiday offer 0.3 and opt-in 1.0; exam day and window 0.6; heavy event 0.4 and medium event 0.7; mid-semester break offer 1.2; revision at least 60% in stress windows; fest weekends at most 50% of normal; and a 10-day pre-exam ramp to 50% goal time and 150% degree-course time, recovering over 3 days.

**Done when:** Record the product lead's confirmation or requested changes for each rule, with any follow-up assigned before the T207 merge. The product lead remains the decision-maker for the numbers.
