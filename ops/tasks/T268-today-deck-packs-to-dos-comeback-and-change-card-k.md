---
id: T268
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
# T268: Today: deck, packs, to-dos, comeback and change-card Keep

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 02-today-deck-packs-todos. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 5 algorithms (tech-2); stream 1 product-and-ui (product-lead).

Today reads its deck, packs and to-dos from sample data (`frontend/src/riffs/today/v2/data.ts`). Verified 5 Dec on the base: `todos.py:18`, `rewards.py:18` (incl. `POST /shop/{item}` at :397) and `challenges.py:17` exist because `wbs/5.29-t171-to-dos`, `wbs/5.28-t166-challenges` and `wbs/5.26-t166-rewards` are merged, but none is mounted in base `main.py` (mounted at `origin/wbs/6.17-source-todos-and-tools` main.py:140, 163, 164, not merged). `wbs/1.22-t207-calendar` (`calendar_routes.py`, mounted at its main.py:130) is not merged and the file is not on the base; `wbs/6.35-continuity-l` (`continuity.py`, mounted at its main.py:146) likewise. Mount or merge before writing new routes. Label: intended (frontend/ not wired yet).

## Draft contracts (copied from raw/contracts-B.md)

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/todos (own to-do)
- Request (frontend/src/riffs/today/v2/state.ts:78 `addOwn(t: string)`): `{ text: string /* trimmed, non-empty */ }`.
- Response (Todo in frontend/src/riffs/today/v2/data.ts, interface `Todo`): `{ id, type: 'own', kind, t, path: string[], source, where, when, check }` with empty strings for fields the student did not give.
- Persistence: row in p1_todos (branch wbs/5.29-t171-to-dos, prototype/api/todos.py:41) with `type='own'`, so it survives reload; accept/skip/done already exist there.
- Owner: stream 5 (T171, product-lead owner, tech-2 algorithms).

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/packs/{tier}/open
- Request (frontend/src/mvp/TodayMore.tsx:205-214 `open`, state.ts `openPack(t: Tier)`): path `tier = bronze|silver|gold`, empty body.
- Response (interface `Pack`, data.ts:127): `{ tier, word, every, have, need, contents: string[], opened_day: number }`. Must refuse with 409 when `have < need`.
- Persistence: opened flag with day, so a pack cannot open twice and the charge resets from proof-days. The rewards GET on branch wbs/5.28-t166-challenges (rewards.py:389) has no pack keys, so add `packs: Pack[]` there.
- Owner: stream 5 (T166, tech-2); UI stream 1.

Label: intended (frontend/ not wired yet)

### POST /api/students/{sid}/comeback
- Request (frontend/src/riffs/today/v2/data.ts:94 `GOT_IN_WAY`, state.ts `act.why(w)`): `{ reason: 'Exams'|'Fest'|'Too hard'|'Lost interest'|'Forgot'|'Other' }`.
- Response (`WHY_EFFECT` strings): `{ effect: string, minutes_cap: number | null, days: number, plan_version: number }`.
- Persistence: the reason with day, the lighter-plan window (5-minute steps for 7 days when 'Too hard'; 3 cards and one 5-minute step for 3 days otherwise), applied through a checked plan change so the change card appears. Never inferred (PLX-11); streak and points frozen, not lost (T202 answers 3).
- Owner: stream 6 (professor, tech-lead) with stream 5 plan lever; T202 decision exists but no build ticket was found.

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference | shape-gap | confirmed | Accept / Decline / Undo / Redo | Redo of an undo (no route) | frontend/src/mvp/ChangesTray.tsx:61 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:293) | shape-gap | confirmed | Header numbers: proofs this week, weekly ring, streak, poin~ | proof-days per eligible check, frozen days kept (progress has points/~ | frontend/src/riffs/today/v2/state.ts:59 |
| intended + reference (prototype/web/app/s/[sid]/plan/page.tsx:155) | shape-gap | confirmed | Exam countdown in header ('not published' state) | verified exam dates; no exam date field known | frontend/src/riffs/plan/v1/data.ts:107 |
| intended | missing-route | on-branch(wbs/1.22-t207-calendar) | Set exam date by hand when not published (date input) |  | frontend/src/mvp/TodayMore.tsx:163 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:293) | shape-gap | confirmed | Daily deck: 3-5 cards of 9 kinds (step, recall, teach, reca~ | deck[] with kind, source, due, optional; today has step/alternatives/~ | frontend/src/riffs/today/v2/data.ts:51 |
| intended + reference (prototype/web/app/s/[sid]/practise/[topic]/page.t~) | shape-gap | confirmed-partial | Answer a deck card (right/wrong/unsure) and swipe judgments~ | unsure/'later' judgments, confidence (answers accept confidence) | frontend/src/riffs/today/v2/state.ts:71 |
| intended | missing-route | on-branch(wbs/5.21-t167-notebook) | Save a deck mistake to Notebook |  | frontend/src/mvp/Today.tsx:397 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:580) | shape-gap | confirmed | Proactive to-dos (<=3 from Plux + campus + outside + own): ~ | path, source, where, when, check, campus type (nudges: nine kinds, pe~ | frontend/src/riffs/today/v2/data.ts:109 |
| intended + reference (prototype/web/components/funda/professor-dock.tsx~) | shape-gap | confirmed | Accept / Skip a to-do with a reason (SKIP_WHY chips) | skip reason | frontend/src/mvp/Today.tsx:452 |
| intended | missing-route | new | Add own to-do (text) | No create-nudge route; own tasks would vanish on reload. | frontend/src/riffs/today/v2/state.ts:78 |
| intended + reference (prototype/web/components/funda/progress-bits.tsx:~) | shape-gap | confirmed | Outside step: tick done, record what you learned (input), 2~ | free-text 'what did you learn' (kept as memory) | frontend/src/mvp/OutsideStep.tsx:57 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:293) | shape-gap | confirmed-partial | Change cards: tier applied/proposed, what, why, source | tier (applied/proposed) label; 'source' string | frontend/src/riffs/today/v2/data.ts:118 |
| intended | missing-route | on-branch(wbs/5.26-t166-rewards; partia~ | Pack shelf: bronze/silver/gold charging on proof-days, cont~ | pack charge, contents | frontend/src/riffs/today/v2/data.ts:127 |
| intended | missing-route | new | Open a pack (tap/hold) |  | frontend/src/mvp/TodayMore.tsx:223 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:602) | shape-gap | confirmed | Week reckoning: 7 days planned/proven/changed, one pattern | planned vs proven per day, changed list (habits gives patterns after ~ | frontend/src/mvp/TodayMore.tsx:9 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:608) | shape-gap | confirmed | 'Anything outside?' text + habit opt-in | free-text outside activity (no route for unnamed activity; outside/{s~ | frontend/src/mvp/TodayMore.tsx:327 |
| intended | missing-route | new | Comeback: 'what got in the way?' (GOT_IN_WAY chips) -> smal~ | reason chip and its effect (5-min steps for 7 days) | frontend/src/riffs/today/v2/data.ts:94 |
| intended + reference (prototype/web/app/s/[sid]/page.tsx:293) | shape-gap | confirmed | Comeback state: days away, stamp, warm-up | days_away (today has `day` clock only), warm card | frontend/src/riffs/today/v2/data.ts:13 |
| intended | missing-route | on-branch(wbs/6.35-continuity-l) | Continuity line after first question (sourced, consent-gate~ |  | frontend/src/riffs/today/v2/data.ts:86 |
| intended | missing-route | on-branch(wbs/1.22-t207-calendar) | Class recap + ICS booking, calendar week fit labels |  | frontend/src/riffs/plan/v1/data.ts:91 |
| intended + reference (prototype/web/app/s/[sid]/plan/page.tsx:155) | shape-gap | confirmed | Week wheel (other days' cards) | per-day card kinds; week has blocks with items and day not known | frontend/src/riffs/today/v2/data.ts:68 |
| intended + reference (prototype/web/app/s/[sid]/you/page.tsx:89) | shape-gap | confirmed-partial | Cards collection: proven cards newest-first, per-branch cou~ | newest proof date per card; model has topics/state/proven | frontend/src/mvp/CardsCollection.tsx:9 |
| intended | shape-gap | confirmed | Proven reveal: level name and evidence line | four proof words 'Not started/In progress/Shaky/Proven' (levels route~ | frontend/src/mvp/ProvenReveal.tsx:4 |
| intended | missing-route | on-branch(wbs/5.26-t166-rewards) | Stamps, chalk tiers, shop items with price/limit, balance | points ledger, owned items, stamps | frontend/src/mvp/economy.ts:29 |
| intended + reference (prototype/web/app/s/[sid]/practise/[topic]/page.t~) | missing-route | on-branch(wbs/5.26-t166-rewards; partia~ | Buy shop item (hint, second look, pack, freeze, character, ~ | Points exist in today.progress but there is no spend route. | frontend/src/mvp/Rewards.tsx:74 |

Unverified rows in this area (no live sample, not a finding): 7.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** Today v2 now calls today, nudges, proposals and options, but only the proposals row is rendered; approve and decline are fire-and-forget. `todos`, `rewards` and `challenges` are still unmounted (4 probes on todos and rewards return 404). The exam-date-by-hand row is served by the new calendar route (B-39).

**Audit rows of this area on 3.14 + base.** 10 judged: still missing 8, partly served 1, served 1.

Now served or partly:

- `B-39` served: Set exam date by hand when not published (date input). Route: POST /api/calendar/student/{sid}/exams (add; UI says set, route appends and DELETE .../exams/{exam_id} remove~
- `B-64` partly: Class recap + ICS booking, calendar week fit labels. Route: POST /api/calendar/week + GET /api/calendar/student/{sid} give week/day labels; no ICS booking or class recap~

Still missing (row ids as in `raw/verified-*.json`): `B-46`, `B-49`, `B-56`, `B-57`, `B-60`, `B-63`, `B-122`, `B-123`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls C24, C25; invoked but result not read C19, C20, C22, C24, C25; defined and never invoked C23, C26; unsaved writes 4 (rows 8, 9, 10, 15 of section 4 in WIRED-314.md); call definitions in this area 8.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
