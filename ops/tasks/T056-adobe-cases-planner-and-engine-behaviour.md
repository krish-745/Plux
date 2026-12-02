---
id: T056
type: task
owner: tech-2
status: superseded
superseded_by: [T130]
stream: 5
feeds: [2, 1, 6]
assigned_by: tech-pm
links: [T043, T044, T052, R-007, R-011, R-013, R-050, R-053, JDG-04, JDG-05, JDG-06, JDG-07, JDG-08, JDG-11]
updated: 2026-12-01
---
# T056: Make the planner and engine do all eight Adobe cases

> **Superseded on 2 Dec 2026 by [T130](T130-adobe-levers-on-the-base-service-path.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** the plan and engine behaviour behind every case is yours. Most of it exists as levers in the admin; the new parts are two levers and the infeasible result.

**Do:**
1. Cases 1, 4, 5, 6, 7: confirm each lever (study hours, a course's offering semester, a skill score, stronger evidence from the same snapshot, the goal) re-plans through the engine and writes a change card that names the edit.
2. Case 2: add a lever for remaining credits and elective slots (R-007 has four levers and none for this). Read the limits from the rule table, with no constant in the planner code.
3. Case 3: fold it into T043 and T044 (CGPA across a threshold, minor cut-off and seats). Do not open a new task. Use 7.5 only as test data until the source is verified. Blocked on T033's rule and minor tables: mark it blocked with the reason if they are not in the seed.
4. Case 8: when no valid plan exists, return the existing `blocked` shape from `04h` §2 (`blocked_by`, `rule_text`, `nearest`). Never return an invalid plan. Also handle a student with no plan yet by saying so and offering the first step.
5. Each lever is an endpoint in `docs/architecture/v2-contracts-2026-12-01.md` (ask tech-pm if a shape is missing).

**Done when** (tech-pm's suite in T059 runs these; you do not build the suite):
- Each of the eight cases passes the five invariants in the table: valid plan, changed only where it should, reason names the edit, same snapshot and edit give the same plan, no model computes it.
- Case 3 twin: the same student at 7.4 and 7.6 gets different eligibility, with the CPI gap named.
- Case 8 returns `blocked` with a rule and a nearest option, and a test finds no invalid plan returned.
- Cases that wait on data say `blocked` and why, not a silent pass.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin and [T043](T043-plan-follows-transcript-grades-cgpa.md)/[T044](T044-minors-cpi-eligibility-and-seats.md)/[T052](T052-wire-the-engine-in-shadow.md)/[T057](T057-adobe-cases-data-behind-the-plan.md) by case; no [T044](T044-minors-cpi-eligibility-and-seats.md) dependency for hours-only

**Persist and independently verify each Adobe decision**

**Rows:** R-007 R-013. **Owner:** tech-2; runtime owner supplies Adminer/change adapter; tech lead approves state contract; tech-pm independently owns replay.
- Goal/boundary: code applies actual changes once, independently verifies and reads persisted result. Reuse source routes/validator, T043/044/052; same API student plus Adminer trigger behavior, not a fresh planner in UI. Noted bug candidate: existing hour test co-edits goal; existing score edit corrects one stored event, not matched low/high; base course route accepts title/credits only.
- Paths/base: stream 5 active planner and validator named by T054; shared API/runtime via owner. T033/T057 supply rules, bank and offerings; T058 words; T059 runner. T063 owns deciding whether to reuse 6.5 infrastructure; case 4 verification does not wait for new-course product scope to reopen.
- Check S: run the eight fixtures in [T059](T059-adobe-cases-eight-case-suite-and-split-screen.md). Append binding R-007 API and Adminer edits with read-visible result within 5s; run independent verifier against changed raw inputs and 150-student determinism suite once exact split is approved; no-op reports invariants instead of faking a visible plan change. Duplicate edit and stale proposal cannot apply evidence twice; invalid result doesn't become current. Agree run cap, immutable hash fields and partial/unknown/timeout distinction with tech lead before claiming closure.
- Handoff: Adaptation/Personalisation. Typed decision IDs, exact inputs/change/reason and preserved facts; unblock T058/T059. Fallback do only hours test or fixture-level rejection/retain checks when authoritative data missing.
