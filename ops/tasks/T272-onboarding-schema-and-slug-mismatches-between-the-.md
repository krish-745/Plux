---
id: T272
type: task
owner: product-lead
status: open
stream: 2
approver: product-lead
plan: []
links: [T161, T111]
assigned_by: tech-pm
updated: 2026-12-05
---
# T272: Onboarding: schema and slug mismatches between the design UI and onboarding.py

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 06-onboarding-schema-and-slugs. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 1 product-and-ui (product-lead); stream 6 professor (tech-lead).

The design UI sends programme slugs (cse, aids, me, econ, other), a cgpa 'unknown' sentinel, and a separate transcript-consent tick; `prototype/api/onboarding.py` wants programme names, a float, and no transcript field. The onboarding branch `wbs/1.11-onboarding-view` (local only, d38ee93d, unpushed) adds no calls. Verified 5 Dec: transcript upload and confirm (`origin/wbs/5.48-t205-transcript-upload:prototype/api/transcript_routes.py:52,84`, mounted at its main.py line 129) exist only on that branch and `origin/int/5.48-t205`, neither merged, and the file is not on the base; the record rows need `academic_record.router` mounted (on the base, unmounted). Pick one side per field and record the call on the ticket. Label: intended (frontend/ not wired yet) for `riffs/onboarding/v4`; the `/start` page in prototype/web is a reference only.

## Draft contracts (copied from raw/contracts-B.md)

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/trials
- Request (frontend/src/mvp/Unsure.tsx:39 `onDone(trials: JourneyId[])`, computed by `trialsFrom(picks)` in frontend/src/mvp/onboard.ts:185): `{ picks: string[] /* option ids from UNSURE questions enjoy|tried|afraid */, accepted: JourneyId[] /* 2 or 3 of sde|pm|ai|design */ }`.
- Response (Unsure.tsx:27 copy and `trialWhy`): `{ trials: [{ journey: JourneyId, why: string }], starts_day: number }`.
- Persistence: the chosen trials and the picks that led there, so the two-week trial survives reload. Today only `lead='not_sure'` is stored (prototype/api/onboarding.py Goals).
- Owner: stream 5 (algorithms, tech-2) for the plan side, stream 1 for the UI. Needs a product call on YAP-01/05 first (no ticket found).

## Field additions on existing routes

- PATCH /api/onboarding/{draft_id} step consent: add transcript consent (row 4; branch wbs/5.48-t205 reads transcripts at POST /record/upload).
- GET /api/onboarding/options: programmes[] need `id` and `short` (row 7).

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference | shape-gap | confirmed | Open as existing student (#today link) | auth/session | frontend/src/base/LandingScreen.tsx:105 |
| intended + reference (prototype/web/app/start/page.tsx:116) | shape-gap | confirmed(handler) | Separate transcript-consent tick | transcript_consent (Consent has only adult, store_answers) | frontend/src/riffs/onboarding/v4/copy.ts:15 |
| intended + reference (prototype/web/app/start/page.tsx:116) | shape-gap | confirmed(handler) | Programme + year/term pickers (Background card) | programme ids cse/aids/me/econ/other are UI slugs; backend wants the ~ | frontend/src/riffs/onboarding/v4/Cards.tsx:90 |
| intended + reference (prototype/web/app/start/page.tsx:209) | shape-gap | confirmed | PROGRAMMES, GOALS, SUBJECTS, past cores, LEARN_BY, VOICES o~ | UI per-programme CORES lists and 'covered' flags are local; backend r~ | frontend/src/riffs/onboarding/v4/script.ts:17 |
| intended + reference (prototype/web/app/start/page.tsx:116) | shape-gap | confirmed(handler) | Grades: type CGPA or leave unknown (never zero) | cgpa='unknown' sentinel (backend: float 0..10 or null) | frontend/src/riffs/onboarding/v4/Flow.tsx:416 |
| intended | missing-route | on-branch(wbs/5.48-t205-transcript-uplo~ | Grades: PDF/photo transcript upload (file input) | UI keeps only the file name; no upload/parse route in openapi. | frontend/src/riffs/onboarding/v4/Cards.tsx:134 |
| intended | missing-route | on-branch(wbs/5.17-t198-academic-record) | Transcript review: editable rows (term, course, grade) + Co~ | rows with confidence, source, missing terms | frontend/src/riffs/onboarding/v4/Cards.tsx:144 |
| intended | missing-route | on-branch(wbs/5.17-t198-academic-record) | Term-by-term academic record (credits, grade, result, backl~ |  | frontend/src/riffs/onboarding/v4/Flow.tsx:423 |
| intended + reference (prototype/web/app/start/page.tsx:116) | shape-gap | confirmed(handler) | Teach-a-junior opener: pick a strength or 'Nothing yet' | teach topic (free subject) and 'nothing yet'; Claims.levels only acce~ | frontend/src/riffs/onboarding/v4/Cards.tsx:165 |
| intended + reference (prototype/web/app/start/page.tsx:799) | shape-gap | confirmed(handler) | Test-out on the claimed topic: 3 questions, proof new/pract~ | proof level result (backend returns per-subject summary strong/mixed/~ | frontend/src/riffs/onboarding/v4/Flow.tsx:342 |
| intended | missing-route | planned(T170 product-lead; partial) | Nothing-to-claim micro-lesson route |  | frontend/src/riffs/onboarding/v4/Flow.tsx:360 |
| intended + reference (prototype/web/app/start/page.tsx:1297) | shape-gap | confirmed | Typed answer -> readback chips (Confirm / Change) | guide only for 3 of 8 steps | frontend/src/riffs/onboarding/v4/Talk.tsx:129 |
| intended | missing-route | planned(T206 product-lead, open) | This term's courses + timetable slots, clash fixing |  | frontend/src/riffs/onboarding/v4/Flow.tsx:388 |
| intended | missing-route | on-branch(wbs/1.22-t207-calendar) | Institute calendar: term dates, exams, holidays, day-load |  | frontend/src/riffs/onboarding/v4/Flow.tsx:46 |
| intended + reference (prototype/web/app/start/page.tsx:799) | shape-gap | confirmed | Goal rapid-fire 3-8 questions, don't-know, no score | sure/'guess' toggle (Answer.sure) not in CheckAnswer {item_id,respons~ | frontend/src/riffs/onboarding/v4/Diagnostic.tsx:54 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:608) | shape-gap | confirmed | When-then moment + 2-7 proof-day target + habit opt-in | moment, proof-day target 2-7 (opt-in carries only {on}) | frontend/src/mvp/Unsure.tsx:104 |
| intended | missing-route | planned(T170 product-lead; partial) | First Board lesson / Today warm-up recall after onboarding |  | frontend/src/riffs/onboarding/v4/Flow.tsx:482 |

Drift since the pin (5 Dec, base `cfa3ccfe`):

- row `frontend/src/riffs/onboarding/v4/Cards.tsx:144`: Transcript review: editable rows (term, course, grade) + Co~. not served by PATCH /api/admin/edit/record/{sid} (admin only, other path). Student-facing GET/POST/PATCH /api/students/{sid}/record is academic_record.py:137,156,161 and the file is on base, but the router is not mounted in base main.py. Upload and confirm (origin/wbs/5.48-t205-transcript-upload:prototype/api/transcript_routes.py:52,84) are only on origin/wbs/5.48-t205-transcript-upload and origin/int/5.48-t205, not merged. Remaining gap: mount academic_record.router (mounted at origin/wbs/5.17-t198-academic-record main.py:125), merge T205 for the transcript review rows.
- row `frontend/src/riffs/onboarding/v4/Flow.tsx:423`: Term-by-term academic record (credits, grade, result, backl~. not served by the admin record route. Student GET/POST/PATCH /api/students/{sid}/record exists in base academic_record.py but is not mounted (mount line is main.py:125 on origin/wbs/5.17-t198-academic-record, which is merged into base without it). Remaining gap: mount it.

Unverified rows in this area (no live sample, not a finding): 2.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** Onboarding is wired live: 16 of the 18 onboarding call definitions are invoked (`ask` and `guide` are not). The term/timetable row is now partly served and the institute calendar row is served by the calendar routes. Two onboarding gaps (sharpen 'keep', CGPA and grades not sent) are shape defects, not missing routes.

**Audit rows of this area on 3.14 + base.** 7 judged: still missing 5, partly served 1, served 1.

Now served or partly:

- `B-22` served: Institute calendar: term dates, exams, holidays, day-load. Route: GET /api/calendar/student/{sid}; POST /api/calendar/week
- `B-21` partly: This term's courses + timetable slots, clash fixing. Route: POST/DELETE /api/calendar/student/{sid}/slots store timetable slots; no semester/course pick or clash-fix rou~

Still missing (row ids as in `raw/verified-*.json`): `B-10`, `B-11`, `B-12`, `B-15`, `B-33`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls C08, C09; invoked but result not read C05, C06, C07, C08, C09, C10, C11, C12, C15; defined and never invoked C16, C17; unsaved writes 5 (rows 3, 4, 5, 6, 7 of section 4 in WIRED-314.md); call definitions in this area 18.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
