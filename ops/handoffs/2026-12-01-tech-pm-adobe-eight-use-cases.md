# Handoff: Adobe's eight evaluation use cases, who owns each (tech-pm, 2026-12-01)

This is the single table. The four tasks (T056 tech-2, T057 tech-1, T058 tech-3, T059 tech-pm) point here; they do not copy it. Draft proposal for the leads: tech-2 carries most of the logic.

Adobe's list, as given to us, is the evaluator's own list. Seven of the eight already have a row in `07-rubric-and-demo.md` §7.2 (JDG), so this is mostly turning rows we wrote into checks that run. Each case is run the same way: start from one snapshot of one student, apply one edit, and diff the plans.

## What every case must show (the invariants tech-pm's suite checks)

1. The plan is valid after the edit (never an invalid plan; if no valid plan exists, say so, case 8).
2. The plan changes only where it should, and everything else is identical.
3. The change card names the edit that caused the change, in plain words.
4. Same snapshot and same edit give the same plan (determinism, R-013).
5. No model computes the plan. Plux only explains it (PRN-03).

## The table

| # | Adobe case | JDG row | PRD rows | What the plan must show | Logic | Data | Words | Today |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Reduce weekly study time | JDG-06 | R-007, R-050 | Forecast drops; core kept; a deeper card stashed with its cost; or a stated infeasibility with options | tech-2 | none | tech-3 | the hours lever is in the admin edit; no case runs it yet |
| 2 | Reduce remaining credits or elective slots | none (JDG-09 edits a course's credits, a different thing) | R-007 has four levers (score, hours, availability, goal), none for credits or slots; the PS constraints list (`docs/PS.md` line 56) names "remaining credits and elective slots" | The plan fits the smaller credit or slot count, says what was dropped and what it cost | tech-2 | tech-1 (rule table, T033) | tech-3 | **gap: no lever, no JDG row** |
| 3 | Change CGPA across an eligibility threshold | none | T043, T044, PER-01, DEMO-22, R-349 | Same student at 7.4 and 7.6 gets different eligibility, with the gap named; the plan changes only where it should. 7.5 is test data until the source is verified (T044) | tech-2 | tech-1 (T033 minor and rule tables) | tech-3 | **gap: no JDG row; the `low_cgpa` preset exists but "needs the simulator" and cannot run** |
| 4 | Change the offering semester of a recommended course | JDG-07 | R-007 (availability) | A valid swap with the trade-off stated; never an invalid plan | tech-2 | tech-1 (offering semester per course) | tech-3 | the availability edit exists in the admin; no case runs it |
| 5 | Enter a low assessment score for a skill | JDG-05 | R-007 (score), R-025, R-030 | Prerequisite inserted, support switched to guided, reason stated | tech-2 | tech-1 (trust status so the score counts, R-026) | tech-3 | score edit exists (`/edit/score`); the `admin_edit` preset covers a re-plan with a reason |
| 6 | Stronger assessment evidence from the same starting snapshot | JDG-04, PS section 7 split screen (`ps-checklist.md`) | R-024, R-025, R-050 | That card proven if the bank supports it, the dependent card earlier, the change card names the edit; shown beside case 5 from the same snapshot | tech-2 | tech-1 (bank must support proof on the demo topics) | tech-3 | admin "twins" runs a strong and a weak week from one student, on copies; it is the starting point |
| 7 | Update the goal | JDG-08 | R-007 (goal), R-141, R-345, R-346 | New plan version; shared proof kept; for higher studies the CPI runway and exam timeline appear | tech-2 | tech-1 (goal graphs ready) | tech-3 (`change_goal` through `propose_change`, checked by code) | goal edit exists; the higher-studies content is P1 |
| 8 | No existing plan (an infeasible request) | JDG-06, JDG-11 | R-011, `04h` §2 | The planner returns the existing `blocked` shape (`blocked_by`, `rule_text`, `nearest`), names the rule, offers the nearest valid option, and never returns an invalid plan | tech-2 | tech-1 (the rules) | tech-3 | R-011 is a P0 row, not built |

**Reading of case 8:** Adobe's text is "No existing plan (infeasible request)". We read it as "the request cannot be met by any valid plan". We also cover the empty state, a student with no plan yet, which must say so and offer the first step. This is our reading; confirm it against the PS text.

## Owners in one line

- **tech-2** (T056): all the plan and engine behaviour. Case 3 folds into the existing T043 and T044; no new task for it.
- **tech-1** (T057): the data behind cases 2, 3, 4, 7 and the bank trust behind 5 and 6. **T033 (minor and rule tables) blocks cases 2 and 3, and it has no active owner today.** That is the leads' call.
- **tech-3** (T058): how Plux words each change and the infeasible reply, and the goal update through the tool path with code checks.
- **tech-pm** (T059): one suite of eight cases, the split screen for cases 5 and 6, and eight judge presets (R-053 goes from six to eight). R-053 moves from the ladder to green in the plan.

## What I trust least

Cases 2 and 3 depend on data nobody has finished (T033), so those two may land as "blocked, with the reason shown" at the end of the day. The `PRESETS` list in the admin is the lead's behaviour presets, not Adobe's eight, so I treated all eight as new checks.
