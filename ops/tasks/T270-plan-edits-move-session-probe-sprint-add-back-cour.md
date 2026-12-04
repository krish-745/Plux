---
id: T270
type: task
owner: tech-2
status: open
stream: 2
approver: product-lead
plan: []
links: [T161, T111]
assigned_by: tech-pm
updated: 2026-12-05
---
# T270: Plan edits: move session, probe sprint, add-back, course-changes, calendar and record

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 04-plan-edits-calendar. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 5 algorithms (tech-2); stream 1 product-and-ui (product-lead).

Calendar sync is T207 (`origin/wbs/1.22-t207-calendar`), academic record is T198 (`origin/wbs/5.17-t198-academic-record`), goals are T199 (product-lead). Land those before inventing parallel routes. Verified 5 Dec: the T198 branch is merged and `academic_record.py:15` (`/api/students/{sid}/record`, GET/POST/PATCH) is on the base but unmounted (mount line is `origin/wbs/5.17-t198-academic-record` main.py:125); T207 calendar is not merged and not on the base. Drift: `PATCH /api/admin/edit/record/{sid}` (admin_edit.py:328) now serves the admin record edit only. `GET /api/students/{sid}/gaps` (main.py:695, `{gaps: [{skill, practice_acc, practice_n, exam_acc, exam_n}]}`) is not consumed by any audited row: `frontend/` at 58ff392e has no call to it; the Board 'Find my gaps' card (LearnBoard.tsx:1490) is a 10-question check, not this read. Unclassified, no screen yet. Label: intended (frontend/ not wired yet); the plan shape-gaps are also reference (the prototype/web Plan page already uses those routes, see the file:line in the rows).

## Draft contracts (copied from raw/contracts-A.md)

Label: intended / intended + reference (frontend/ not wired yet)

### A1. Move a clashing session (row 73)
- Method and path: `POST /api/students/{sid}/plan/sessions/{session_id}/move`
- Request (Week.tsx:70-73, clash object Day.clash in data.ts:90): `{to: {day: string (ISO date), at: string ("11:00")}, reason?: "clash"}`
- Response (Day/Sess types, data.ts:89-90): the change card used by other plan edits plus `{version, entry_id}` so the existing `POST /plan-log/{version}/put-back` can serve the Undo action (Week.tsx:72 passes an Undo).
- Persistence: a plan-log row with kind `move_session` and inverse payload; plan/week must then return the session on the new day. Needs a day/at field on plan/week blocks first (see shape-gap row 72).
- Owner: stream 5 (tech-2), UI in stream 1.

Label: intended (frontend/ not wired yet)

### A2. Probe sprint: predict, then answer 3 checks (row 82)
- Method and path: `POST /api/students/{sid}/goals/{goal_id}/probe` (start, returns the 3 checks and the pass band) and `POST /api/students/{sid}/goals/{goal_id}/probe/answers`
- Request (Sheets.tsx:272-290): start `{}`; answers `{answers: [{skill_id, pred: 1|2|3 (how sure), ans: int}]}`
- Response (PROBE in data.ts:175-181): start `{goal, why, band, skills: [{id, t, q, opts[]}]}` (the correct option `a` stays server-side); answers `{right: int, of: 3, passed: bool, band, per_skill: [{id, right, pred}]}`
- Persistence: probe attempt per student per goal, counted as practice not proof; result feeds the interest-vs-evidence rule (T196 IVE-01..06). Confidence is stored like Answer.confidence (main.py:463).
- Owner: stream 5 (tech-2); T196 defines the rule set but no route.

Label: intended (frontend/ not wired yet)

### A3. Add a skipped skill back (row 89)
- Method and path: `POST /api/students/{sid}/plan/add-back` and `DELETE /api/students/{sid}/plan/add-back/{skill_id}` (for the Undo at Degree.tsx:199)
- Request (Degree.tsx:192-202, SKIPS in data.ts:222): `{skill_id: string, minutes?: int}`
- Response: `{skill_id, added: true, minutes, day, version}` (UI shows "On Thursday, 20 min"), plus the change card.
- Persistence: plan-log row kind `add_back` with inverse; the planner must keep the skill out of the next re-plan skip list while the row stands.
- Owner: stream 5 (tech-2).

Label: intended (frontend/ not wired yet)

### A4. Student-side "new course lands" (row 93)
- Method and path: `GET /api/students/{sid}/course-changes`
- Request: none (Sheets.tsx:22-34 imports COURSE_ADDED from data.ts:~210).
- Response (COURSE_ADDED, data.ts): `{code, t (title), term, when, by: "The institute", mapped: bool, moved: string[]}` as a list of changes affecting this student's plan.
- Persistence: derived from the admin course-changes records (`/api/admin/course-changes`) joined to the student's plan versions; read only, no new table needed.
- Owner: stream 3 (tech-3) for the course-change pipeline, student view in stream 5.

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference | shape-gap | confirmed | Trail top to bottom: stops with proof state, evidence line,~ | stop.needs (prerequisite edges), evidence line per stop (model has ev~ | frontend/src/riffs/plan/v1/data.ts:34 |
| intended + reference | shape-gap | confirmed | Week view: sessions by day with kind, minutes, clash, busy ~ | per-day slot, session kind (review/practice/new/revision), clash, eve~ | frontend/src/riffs/plan/v1/Week.tsx:107 |
| intended | missing-route | new | Move a clashing session to Sun 11 am (Week 'Move to') | move-session lever (KINDS: study_time, credits, minor, offering, skil~ | frontend/src/riffs/plan/v1/Week.tsx:78 |
| intended + reference | shape-gap | confirmed | Semester view: courses with topics, exam flags, registratio~ | exam dates, registration opens/eligible/outside, topics-per-course wi~ | frontend/src/riffs/plan/v1/Semester.tsx:96 |
| intended | shape-gap | confirmed | Pick a department elective (radiogroup) | elective choice (lever 'offering' takes course+value; credits/minor r~ | frontend/src/riffs/plan/v1/Semester.tsx:137 |
| intended + reference | shape-gap | confirmed | Degree view: terms done/now/ahead, SPI, credits, CPI runway | per-term SPI and credits, RECORD.{cpi, done, total}; student_card has~ | frontend/src/riffs/plan/v1/data.ts:122 |
| intended + reference | shape-gap | confirmed | Enter/Change CGPA, credits done, target CPI (inputs) | credits done, target CPI (profile takes grades, credit_headroom, not_~ | frontend/src/riffs/plan/v1/Sheets.tsx:553 |
| intended + reference | shape-gap | confirmed | Letter to future me at the cup (textarea, Save) | letter/note-to-self as goal-start line (R-207); no dedicated field | frontend/src/riffs/plan/v1/Degree.tsx:168 |
| intended | shape-gap | confirmed | Set lead goal / add goal / pause goal (Goals sheet) | lead vs exploring vs paused roles, multiple goals (POST /goal takes o~ | frontend/src/riffs/plan/v1/Sheets.tsx:213 |
| intended + reference | shape-gap | confirmed | Goals list with interest vs evidence, fit band, forecast | interest (Curious/Keen/Committed), forecast ready%/likely range | frontend/src/riffs/plan/v1/data.ts:145 |
| intended | missing-route | new | Probe sprint: predict then answer 3 checks for a new goal |  | frontend/src/riffs/plan/v1/Sheets.tsx:275 |
| intended | shape-gap | confirmed | Fork screen: commit / lead+side / explore / stash (CHOICES) | choice ids commit/lead/explore/stash (backend choice string is free-f~ | frontend/src/mvp/ForkScreen.tsx:197 |
| intended + reference | shape-gap | confirmed | Plan history: versions with when, why, by, source, moved[] | by (You/Plux), source, moved[] kinds | frontend/src/riffs/plan/v1/data.ts:202 |
| intended | missing-route | new | Add a skipped skill back onto the plan | add-back lever (none in KINDS) | frontend/src/riffs/plan/v1/Degree.tsx:199 |
| intended + reference | shape-gap | confirmed | Mock forms by level band, goal-specific | band suppression for no eligible items | frontend/src/riffs/plan/v1/Sheets.tsx:743 |
| intended | missing-route | planned(product-lead/T199; calendar T20~ | Registration rules with dates, eligibility, outside steps |  | frontend/src/riffs/plan/v1/data.ts:140 |
| intended | missing-route | new | New course lands: mapped tags/links, affected plans | Student sees the result as a change card; the data would come via his~ | frontend/src/riffs/plan/v1/Sheets.tsx:26 |
| intended | missing-route | planned(product-lead/T222) | Deep goal maps, sourced citations and licences |  | frontend/src/riffs/plan/v1/data.ts:160 |
| intended | missing-route | planned(product-lead/T222) | Catalogue source link per step |  | frontend/src/riffs/plan/v1/Sheets.tsx:155 |

Unverified rows in this area (no live sample, not a finding): 5.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** The calendar part is served: 10 new operations (`/api/calendar/*`, `/api/admin/calendar/overrides`), mounted at `main.py:131-132`, proven with a fresh-client read-back and deletes. Reschedule, add-back, registration and ICS are still open. Plan v1 now calls week, semester, past, plan-log and model; put-back and object are defined and never invoked, so the change-card sheet keeps its state in memory.

**Audit rows of this area on 3.14 + base.** 7 judged: still missing 7, partly served 0, served 0.

Still missing (row ids as in `raw/verified-*.json`): `A-73`, `A-82`, `A-89`, `A-92`, `A-93`, `A-94`, `A-95`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls C30, C31; invoked but result not read C28, C29, C30; defined and never invoked C32, C33; unsaved writes 1 (rows 11 of section 4 in WIRED-314.md); call definitions in this area 7.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
