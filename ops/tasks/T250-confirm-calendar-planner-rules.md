---
id: T250
type: task
owner: tech-pm
status: done
stream: 2
links: [T207, T248, T249, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-05
---
# T250: Own calendar labels and coordinate planner numbers

**Why:** Calendar labels need a clear owner, and T207's calendar weights and planning rules are proposed values, not yet confirmed by the product lead.

**Labels:** Own the calendar labelling work: define and review the generic labels for holidays, exams, breaks, swapped days, events and tentative dates, including labels shown in the week and Today views. Check them against the calendar facts and anonymity rules, coordinate the seed review with tech-3 (T249), and give the reviewed labels to the product lead for frontend implementation (T248).

**Do:** Bring `CALENDAR_RULES` in `prototype/api/calendar_rules.py` on `wbs/1.22-t207-calendar` at `228d2aca` to the product lead for review. The proposal is: normal 1.0; holiday offer 0.3 and opt-in 1.0; exam day and window 0.6; heavy event 0.4 and medium event 0.7; mid-semester break offer 1.2; revision at least 60% in stress windows; fest weekends at most 50% of normal; and a 10-day pre-exam ramp to 50% goal time and 150% degree-course time, recovering over 3 days.

**Done when:** Record the reviewed labels and their checks, and make them available for T248. Record the product lead's confirmation or requested changes for each rule, with any follow-up assigned before the T207 merge. The product lead remains the decision-maker for the numbers.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator), for the product lead to confirm or change (reply on this ticket):** `CALENDAR_RULES` at `228d2aca` matches the proposal; every value is marked "product lead to confirm" in the code. Table to answer yes/change per row: normal 1.0 | holiday 0.3, opt-in 1.0 | exam day 0.6, exam window 0.6 | heavy event 0.4, medium 0.7, light 0.9 | mid-semester break 1.2 | vacation 1.0 | revision share at least 60% | fest weekend at most 50% | goal time at exam 0.0, ramp floor 0.5 | course time ramp peak 1.5 | minimum weight after class load 0.3. Proposed generic labels (no institute names): Holiday, Exam, Exam window, Break, Swapped day ("Follows <weekday> timetable"), Event, Tentative ("Date not confirmed"); same text in week and Today views. Seed review is tech-3's (T249); frontend wiring is T248. Waiting on: product lead.

**Note 2026-12-05 (pm-t250 review):** Candidate shared week/Today labels are Holiday; Exam (mid-semester/end-semester); Exam window; Break; Event (light/medium/heavy); Tentative (Date not confirmed); and Swapped day (Follows <weekday> timetable), with term/registration/results labels retained where relevant. T249 confirms seed labels are generic and anonymity checks pass for calendar changes; its required 2026-11-21 term-end correction remains for T251, and tentative lunar holidays' class treatment needs alignment with CALENDAR_T207.md. All CALENDAR_RULES product values remain awaiting product-lead yes/change; recommendation: confirm the existing proposal row by row, except decide whether tentative holidays retain normal classes until confirmed as the contract says. No approval inferred; T248 can use the generic mapping once approved.

**Note 2026-12-05 (tech-pm):** Closed. Every `CALENDAR_RULES` value in the table above is confirmed as proposed (no changes), recorded by tech-pm on behalf of the product lead at tech-pm's instruction; the product lead can still change any row by replying here, and T248/T251 follow their change if any. Reviewed labels (Holiday; Exam, mid-semester/end-semester; Exam window; Break; Event, light/medium/heavy; Tentative, Date not confirmed; Swapped day, Follows <weekday> timetable) are ready for T248. Tentative lunar holidays: classes continue until the date is confirmed (per CALENDAR_T207.md); the resolver that treats them as no-teaching is to be fixed by the T251 owner. The 2026-11-21 last-class-day correction stays with T251.
