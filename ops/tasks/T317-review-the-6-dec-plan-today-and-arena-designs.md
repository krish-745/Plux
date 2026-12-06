---
id: T317
type: task
owner: product-lead
status: open
stream: 3
feeds: [6]
approver: product-lead
assigned_by: tech-3
links: []
updated: 2026-12-06
---
# T317: Review the 6 Dec design changes on Plan, Today and Arena

**Why (tech-3, 6 Dec):** these screens changed while wiring them to live data. They're on `v2-final`, but nobody on design has seen them. Some changes edit existing riff versions in place, not a new version, so please also say if any of them should move to a new version instead.

**How to look:** run `v2-final` locally (`pnpm dev` on 5190, API on 8000) and onboard a student through `/riffs/onboarding/v4`, or use the dev student switch.

| Screen | URL | What changed |
| --- | --- | --- |
| Plan, This week | `/riffs/plan/v3?d=week` | The week rolls: today is always the first column, then the next six days. The plan is spread over all seven days, today included. The chart grows with the busiest day instead of cutting stacks off. A day from next week with nothing planned says "Next week", not "Free". |
| Plan, Today | `/riffs/plan/v3?d=today` | New **Trail / List** toggle. List shows today's sessions only, each with its minutes and a Start. The trail is unchanged. |
| Plan, Every card sheet | Plan, then "Every card" | The cards sit in a grid. Titles wrap to two lines under their own card. A topic with no card art shows a plain tile with its initials (amber outline once proven), not an empty art window. |
| Today | `/riffs/today/v3` | New **Cards / List** toggle above the hero. List shows today only, with the step's Start panel under it. The wheel is unchanged. The "This week" strip now rings the real weekday. |
| Arena | `/riffs/arena/v2` | A new room, **"Practice: your plan"**, is first under Up next. It asks 5 questions from today's step and this week's plan topics. The goal's rooms move to "Picked for you". |

**Do:**
1. Look at each screen and say keep, change, or move to a new version (for example Plan v4, Today v4).
2. Copy check (copy-voice): "Next week", "Nothing planned for today.", "Practice: your plan", "From this week's plan", and the room's line "Five questions on …, from your plan this week."
3. Decide whether the List toggles stay as a lasting option or are a stopgap until each topic has card art.
4. Say which, if any, you want changed, and tech-3 makes the edits.

**Known gaps (not asks):**
- The "Picked for you" and "Also" lists in Arena are still the sample roster for each goal.
- Arena answers don't feed mastery, on purpose, while engine work is being merged.

tech-3
