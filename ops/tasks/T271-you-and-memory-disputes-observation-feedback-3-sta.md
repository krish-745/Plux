---
id: T271
type: task
owner: tech-lead
status: open
stream: 2
approver: product-lead
plan: []
links: [T161, T111]
assigned_by: tech-pm
updated: 2026-12-05
---
# T271: You and memory: disputes, observation feedback, 3-state pick-ups, lighter week

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 05-you-memory-pickups-disputes. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 6 professor (tech-lead); stream 1 product-and-ui (product-lead).

Memory add, pin, export and forget routes exist and passed the persistence run; `frontend/` has no element for add, pin or export (rows tagged no-ui-writer below). Pick-ups need a 3-state mode (today only `pause` boolean). Verified 5 Dec: the record rows below are `academic_record.py` routes on the base, unmounted (mount line at `origin/wbs/5.17-t198-academic-record` main.py:125); the admin PATCH record route does not serve them. Label: intended (frontend/ not wired yet).

## Draft contracts (copied from raw/contracts-B.md)

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/beliefs/{skill}/dispute
- Request (frontend/src/mvp/YouMore.tsx:207-211 `dispute()`, button at :234): `{ word: string /* current proof word shown */, reason?: string }`.
- Response: `{ recorded: true, check: { available: boolean, items?: [...] } }`. When a quick check exists the UI runs it (YouMore.tsx:246 `provenBy`), so the check items should come from the existing outside/{skill}/check route or the engine2 levels route, not be duplicated.
- Persistence: an objection row (student, skill, word, day) so Plux asks on the Board later (UI text at YouMore.tsx:211). Today `record('objections', ...)` is local only.
- Owner: stream 6 (tech-lead).

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/observations/{oid}/feedback
- Request (frontend/src/mvp/YouMore.tsx:43-75 `Observations`): `{ action: 'hide' | 'correct', text?: string /* correction, trimmed */ }`.
- Response: `{ ok: true, hidden: boolean, corrected: boolean }`.
- Persistence: hidden ids and corrections, so a hidden observation never returns and a correction ("You corrected this") shows on reload. Needs observation ids, which GET /habits does not carry (keys line, opted_in, weeks).
- Owner: stream 6 (tech-lead; habits are T227).

Label: intended (frontend/ not wired yet)

### PUT /api/students/{sid}/memory/pickups
- Request (frontend/src/mvp/you.ts:100, YouMore.tsx:312 GlassTabs): `{ mode: 'On' | 'Fewer' | 'Off' }`.
- Response: `{ mode, paused: boolean }` (`Off` equals the existing `POST /memory/pause {on:true}`).
- Persistence: the mode on the student, read by the memory write gate so 'Fewer' lowers pick-up rate. Today only the boolean pause exists (response key `paused`).
- Owner: stream 6 (tech-lead; memory gate, T200/T086).

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/lighter-week
- Request (product answers in ops/tasks/T202-hard-times-at-home-product-question.md, UI entry near frontend/src/base/YouScreen.tsx:31): `{ extend?: boolean }`. The offer comes from Plux in a reply, never a button, so the call is made after the student accepts: `{ accepted: true, remember: boolean }`.
- Response: `{ starts_day, ends_day, daily_minutes_factor: 0.5, reviews_only: true, plan_version, contacts: [...] }` where contacts come from the seeded support table (T209, tech-1 open; GET /api/howtos exists on base).
- Persistence: a dated, expiring note "lighter week until <date>" only with consent, plus the plan change; no event or health text stored. Ends on its own, extendable once (14 days max).
- Owner: stream 6 (tech-lead) for memory gate and plan change, stream 1 for the plan card.

## Field additions on existing routes

- POST /api/students/{sid}/habits/opt-in: add `target: 2..7` (row 29, prototype/api/habits.py:252 OptIn has only `on`).
- POST /api/students/{sid}/outside/{skill}: add optional `note` (rows 51, 59; OutsideTick has only `done`); free-text activity without a skill id needs a skill-less variant.
- GET /api/students/{sid}/progress: add `confidence {sure,total}` and `solo {alone,tried}` (row 113).
- GET /api/students/{sid}/model: add `last_proof_day` per topic (row 66) and the clock day to the evidence block (row 99).

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference (prototype/web/app/s/[sid]/you/page.tsx:89) | shape-gap | confirmed-partial | What Plux thinks you know: card, proof word, evidence line,~ | age of evidence per card ('2 passes, last 18 days ago'); evidence row~ | frontend/src/mvp/you.ts:20 |
| intended | missing-route | new | 'That's wrong' dispute of a belief (text, objection) | objection text; record('objections') local only | frontend/src/mvp/YouMore.tsx:234 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:602) | shape-gap | confirmed | 'What I've noticed' observations list | observation id/from; habits returns rolled-up patterns after opt-in o~ | frontend/src/mvp/YouMore.tsx:51 |
| intended | missing-route | new | Correct / dismiss an observation |  | frontend/src/mvp/YouMore.tsx:45 |
| intended + reference (prototype/web/components/funda/memory-panel.tsx:20) | shape-gap | confirmed | What Plux knows: memory rows by section (Goals, About you, ~ | section (backend has type, name, description, body, status, origin, p~ | frontend/src/mvp/you.ts:74 |
| intended | missing-route | new | Pick-ups On/Fewer/Off (how often Plux asks) | Fewer state | frontend/src/mvp/you.ts:100 |
| intended | no-ui-writer | confirmed | Export my memory | Backend export exists (GET /memory/export); no export button is drawn~ | frontend/src/mvp/YouMore.tsx:370 |
| intended + reference (prototype/web/components/funda/memory-panel.tsx:99) | no-ui-writer | confirmed | Add a memory fact myself | POST /memory exists; no 'add something about me' control in You. | frontend/src/mvp/YouMore.tsx:23 |
| intended + reference (prototype/web/components/funda/memory-panel.tsx:1~) | no-ui-writer | confirmed | Pin a memory | Backend pin route exists; no pin control. | frontend/src/mvp/YouMore.tsx:23 |
| intended + reference (prototype/web/app/s/[sid]/you/page.tsx:90) | shape-gap | confirmed | Sure-and-right and solo rate (counts, thresholds) | sure/total confidence calibration, alone/tried solo counts (progress ~ | frontend/src/mvp/you.ts:61 |
| intended | missing-route | on-branch(wbs/5.17-t198-academic-record) | Academic record term by term, credits, eligibility, CGPA ru~ |  | frontend/src/riffs/plan/v1/Sheets.tsx:561 |
| intended | missing-route | on-branch(wbs/5.17-t198-academic-record) | Edit record rows (course, credits, grade, result, backlog) |  | frontend/src/riffs/plan/v1/Sheets.tsx:563 |
| intended | missing-route | new | Lighter week support, expiry, minimal support note |  | frontend/src/base/YouScreen.tsx:31 |

Drift since the pin (5 Dec, base `cfa3ccfe`):

- row `frontend/src/riffs/plan/v1/Sheets.tsx:561`: Academic record term by term, credits, eligibility, CGPA ru~. not served by the admin record route. GET /api/students/{sid}/record (academic_record.py:137) is on base but unmounted. Remaining gap: mount academic_record.router.
- row `frontend/src/riffs/plan/v1/Sheets.tsx:563`: Edit record rows (course, credits, grade, result, backlog). not served by the admin record route (admin only). POST/PATCH /api/students/{sid}/record (academic_record.py:156,161) are on base but unmounted. Remaining gap: mount academic_record.router.

Unverified rows in this area (no live sample, not a finding): 3.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** No backend change. You v1 (1.11, six sections) arrived on the frontend with 0 backend calls. Record and rewards are unmounted (4 probes on record and rewards return 404). The 16 routeless You and Board elements are in ticket 14.

**Audit rows of this area on 3.14 + base.** 6 judged: still missing 6, partly served 0, served 0.

Still missing (row ids as in `raw/verified-*.json`): `B-101`, `B-103`, `B-109`, `B-118`, `B-119`, `B-120`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls none; invoked but result not read none; defined and never invoked none; unsaved writes 1 (rows 16 of section 4 in WIRED-314.md); call definitions in this area 0.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
