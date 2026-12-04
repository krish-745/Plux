# Draft contracts for 'new' missing routes, second half of screens (unverified-by-owner drafts)

Scope: the 8 rows tagged `new` in raw/verified-B.json (status = no ticket, no branch, no no-route-yet row). Every other missing-route row in this half is on a branch or has a ticket, see verified-B.json. Persistence column says what must survive a reload. Owners follow ops/streams.yaml (prototype/api/* has no glob; stream taken from the nearest ticket).

## Area 1: Onboarding trials (screen unsure)

### POST /api/students/{sid}/trials
- Request (frontend/src/mvp/Unsure.tsx:39 `onDone(trials: JourneyId[])`, computed by `trialsFrom(picks)` in frontend/src/mvp/onboard.ts:185): `{ picks: string[] /* option ids from UNSURE questions enjoy|tried|afraid */, accepted: JourneyId[] /* 2 or 3 of sde|pm|ai|design */ }`.
- Response (Unsure.tsx:27 copy and `trialWhy`): `{ trials: [{ journey: JourneyId, why: string }], starts_day: number }`.
- Persistence: the chosen trials and the picks that led there, so the two-week trial survives reload. Today only `lead='not_sure'` is stored (prototype/api/onboarding.py Goals).
- Owner: stream 5 (algorithms, tech-2) for the plan side, stream 1 for the UI. Needs a product call on YAP-01/05 first (no ticket found).

## Area 2: Today (to-dos, packs, comeback)

### POST /api/students/{sid}/todos (own to-do)
- Request (frontend/src/riffs/today/v2/state.ts:78 `addOwn(t: string)`): `{ text: string /* trimmed, non-empty */ }`.
- Response (Todo in frontend/src/riffs/today/v2/data.ts, interface `Todo`): `{ id, type: 'own', kind, t, path: string[], source, where, when, check }` with empty strings for fields the student did not give.
- Persistence: row in p1_todos (branch wbs/5.29-t171-to-dos, prototype/api/todos.py:41) with `type='own'`, so it survives reload; accept/skip/done already exist there.
- Owner: stream 5 (T171, product-lead owner, tech-2 algorithms).

### POST /api/students/{sid}/packs/{tier}/open
- Request (frontend/src/mvp/TodayMore.tsx:205-214 `open`, state.ts `openPack(t: Tier)`): path `tier = bronze|silver|gold`, empty body.
- Response (interface `Pack`, data.ts:127): `{ tier, word, every, have, need, contents: string[], opened_day: number }`. Must refuse with 409 when `have < need`.
- Persistence: opened flag with day, so a pack cannot open twice and the charge resets from proof-days. The rewards GET on branch wbs/5.28-t166-challenges (rewards.py:389) has no pack keys, so add `packs: Pack[]` there.
- Owner: stream 5 (T166, tech-2); UI stream 1.

### POST /api/students/{sid}/comeback
- Request (frontend/src/riffs/today/v2/data.ts:94 `GOT_IN_WAY`, state.ts `act.why(w)`): `{ reason: 'Exams'|'Fest'|'Too hard'|'Lost interest'|'Forgot'|'Other' }`.
- Response (`WHY_EFFECT` strings): `{ effect: string, minutes_cap: number | null, days: number, plan_version: number }`.
- Persistence: the reason with day, the lighter-plan window (5-minute steps for 7 days when 'Too hard'; 3 cards and one 5-minute step for 3 days otherwise), applied through a checked plan change so the change card appears. Never inferred (PLX-11); streak and points frozen, not lost (T202 answers 3).
- Owner: stream 6 (professor, tech-lead) with stream 5 plan lever; T202 decision exists but no build ticket was found.

## Area 3: You (beliefs and memory)

### POST /api/students/{sid}/beliefs/{skill}/dispute
- Request (frontend/src/mvp/YouMore.tsx:207-211 `dispute()`, button at :234): `{ word: string /* current proof word shown */, reason?: string }`.
- Response: `{ recorded: true, check: { available: boolean, items?: [...] } }`. When a quick check exists the UI runs it (YouMore.tsx:246 `provenBy`), so the check items should come from the existing outside/{skill}/check route or the engine2 levels route, not be duplicated.
- Persistence: an objection row (student, skill, word, day) so Plux asks on the Board later (UI text at YouMore.tsx:211). Today `record('objections', ...)` is local only.
- Owner: stream 6 (tech-lead).

### POST /api/students/{sid}/observations/{oid}/feedback
- Request (frontend/src/mvp/YouMore.tsx:43-75 `Observations`): `{ action: 'hide' | 'correct', text?: string /* correction, trimmed */ }`.
- Response: `{ ok: true, hidden: boolean, corrected: boolean }`.
- Persistence: hidden ids and corrections, so a hidden observation never returns and a correction ("You corrected this") shows on reload. Needs observation ids, which GET /habits does not carry (keys line, opted_in, weeks).
- Owner: stream 6 (tech-lead; habits are T227).

### PUT /api/students/{sid}/memory/pickups
- Request (frontend/src/mvp/you.ts:100, YouMore.tsx:312 GlassTabs): `{ mode: 'On' | 'Fewer' | 'Off' }`.
- Response: `{ mode, paused: boolean }` (`Off` equals the existing `POST /memory/pause {on:true}`).
- Persistence: the mode on the student, read by the memory write gate so 'Fewer' lowers pick-up rate. Today only the boolean pause exists (response key `paused`).
- Owner: stream 6 (tech-lead; memory gate, T200/T086).

## Area 4: Hard times at home (screen you)

### POST /api/students/{sid}/lighter-week
- Request (product answers in ops/tasks/T202-hard-times-at-home-product-question.md, UI entry near frontend/src/base/YouScreen.tsx:31): `{ extend?: boolean }`. The offer comes from Plux in a reply, never a button, so the call is made after the student accepts: `{ accepted: true, remember: boolean }`.
- Response: `{ starts_day, ends_day, daily_minutes_factor: 0.5, reviews_only: true, plan_version, contacts: [...] }` where contacts come from the seeded support table (T209, tech-1 open; GET /api/howtos exists on base).
- Persistence: a dated, expiring note "lighter week until <date>" only with consent, plus the plan change; no event or health text stored. Ends on its own, extendable once (14 days max).
- Owner: stream 6 (tech-lead) for memory gate and plan change, stream 1 for the plan card.

## Field additions on existing routes (not new routes, from this half's confirmed shape-gaps)
- PATCH /api/onboarding/{draft_id} step consent: add transcript consent (row 4; branch wbs/5.48-t205 reads transcripts at POST /record/upload).
- POST /api/students/{sid}/habits/opt-in: add `target: 2..7` (row 29, prototype/api/habits.py:252 OptIn has only `on`).
- POST /api/students/{sid}/outside/{skill}: add optional `note` (rows 51, 59; OutsideTick has only `done`); free-text activity without a skill id needs a skill-less variant.
- POST /api/students/{sid}/speech: model and effort choice (row 115) and a voice list on GET /speech (rows 116, 117).
- GET /api/students/{sid}/progress: add `confidence {sure,total}` and `solo {alone,tried}` (row 113).
- GET /api/onboarding/options: programmes[] need `id` and `short` (row 7).
- GET /api/students/{sid}/model: add `last_proof_day` per topic (row 66) and the clock day to the evidence block (row 99).
