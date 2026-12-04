---
id: T280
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
# T280: You v1 and Board: the routes the new screens need and the base does not have

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 14-you-v1-and-board-routes. Draft ticket from the contract audit (3.14 report), not yet in ops/tasks. Label: **intended** (the screens are on sample data on 3.14, `@1ea453eb`; no route exists). Source: `raw/int111-new-elements.json` (product lead's newest 1.11 work, You v1 and Board).

Owner (suggested, tech-pm decides): stream 6 professor (tech-lead) for the routes in `prototype/api` (no glob in `ops/streams.yaml`); stream 1 product-and-ui (product-lead) for the screen. Evidence-based routes (proof by day, belief check) touch `prototype/api/engine2/*` readers: stream 5 algorithms (tech-2) reviews. Board scene kinds: `prototype/api/board/*`, tech lead.

The 16 elements below have no route on base `07968aa5`. Nine more elements have an unmounted router (ticket 12) and 15 have a route and need wiring only (ticket 13). Do ticket 12 first: Record and Rewards depend on it. Every contract is a draft for the owner to cut down; the product lead says which are wanted before anything is built (never cut a feature the product lead asked for: the cost is listed so they can choose).

## The 16 elements and the contract that serves each

| Screen | UI element | file:line (@1ea453eb) | Contract |
|---|---|---|---|
| You/Beliefs | Take the check / Settle it / Take a check | `frontend/src/riffs/you/v1/sections/Beliefs.tsx:144@1ea453eb` | C1 |
| You/Beliefs | That's wrong / Mark disputed for now / Drop the dispute | `frontend/src/riffs/you/v1/sections/Beliefs.tsx:146@1ea453eb` | C2 |
| You/Beliefs | Prove it / Later (claim made in chat, YOU-11) | `frontend/src/riffs/you/v1/sections/Beliefs.tsx:193@1ea453eb` | C3 |
| You/Beliefs | Reads: sure 17/22, solo 6/9 (R-033, R-127) | `frontend/src/riffs/you/v1/data.ts:137@1ea453eb` | F1 |
| You/Keeps | Pick-ups On/Fewer/Off | `frontend/src/riffs/you/v1/sections/Keeps.tsx:124@1ea453eb` | C5 |
| You/Proof | Proof-by-day strip, 12 weeks, rest day | `frontend/src/riffs/you/v1/sections/Proof.tsx:34@1ea453eb` | C4 |
| You/Proof | Day detail: what was proven on a day | `frontend/src/riffs/you/v1/sections/Proof.tsx:68@1ea453eb` | C4 |
| You/Record | Add a term: choose PDF, read, fix rows, Confirm N rows | `frontend/src/riffs/you/v1/sections/Record.tsx:111@1ea453eb` | C8 |
| You/Record | CGPA runway (typed CGPA, Dont know it) | `frontend/src/riffs/you/v1/sections/Record.tsx:169@1ea453eb` | C9 |
| You/Settings | Language / Tone | `frontend/src/riffs/you/v1/sections/Settings.tsx:31@1ea453eb` | C6 |
| You/Settings | Effort (Quick/...) and Model picker | `frontend/src/riffs/you/v1/sections/Settings.tsx:39@1ea453eb` | C6 |
| You/Settings | Habits Start over | `frontend/src/riffs/you/v1/sections/Settings.tsx:48@1ea453eb` | C7 |
| You/Settings | Lighter week status | `frontend/src/riffs/you/v1/sections/Settings.tsx:53@1ea453eb` | C7 |
| You/Pass | Show/hide lines, save image, flip (T) | `frontend/src/riffs/you/v1/state.ts:53@1ea453eb` | C10 |
| Board | Catch it / That is wrong / Looks right (R-223, R-224) | `frontend/src/base/LearnBoard.tsx:496@1ea453eb` | C11 |
| Board | Four new checked kinds: graph, sort, probtree, confusion (R-140) | `frontend/src/scenes/checked.ts:1@1ea453eb` | C12 |

## Draft contracts

### C1. Belief check: POST /api/students/{sid}/beliefs/{skill}/check, POST .../check/{check_id}/answers
- Why: 'Take the check / Settle it' (`Beliefs.tsx:144`). Nearest existing route is `POST /api/students/{sid}/blocks/{topic}/answers` (no belief-check route).
- Request (start): `{}`. Response: `{check_id, skill, questions: [{id, prompt, options?}]}`, 3 questions from the item bank for that skill (reuse `outside/{skill}/check` or the engine2 levels route for the items; do not copy them).
- Request (answers): `{answers: [{question_id, answer}]}`. Response: `{score, changed: [{skill, from_word, to_word}], belief: {state, strength}}` (the 're-ink' the screen shows).
- Persistence: answers become evidence rows through the existing evidence path, so the belief word is computed in code, not by the model; a check row (student, skill, day, score). Repeat of the same `check_id` is a no-op (ticket 11 row 1).
- Owner: tech lead (stream 6) with tech-2 for the evidence rule.

### C2. Dispute and undispute: POST and DELETE /api/students/{sid}/beliefs/{skill}/dispute
- Why: 'That's wrong / Mark disputed for now / Drop the dispute' (`Beliefs.tsx:146`). Ticket 05 already drafts the POST (`{word, reason?}` from the older `YouMore.tsx`); You v1 adds the DELETE and a held-out meaning.
- Request POST: `{word: string, reason?: string}`. Response: `{recorded: true, disputed: true, check: {available}}`. DELETE: no body, response `{disputed: false}`.
- Persistence: an objection row (student, skill, word, day, active flag). While disputed, the belief is held out of the evidence that raises the proof word (open question: `flags.py` is per question, not per belief, so this needs a new rule; decide with the product lead). Plux asks about it on the Board later.
- Owner: tech lead (stream 6).

### C3. Claim made in chat: POST /api/students/{sid}/claims, POST .../claims/{claim_id}/prove, POST .../claims/{claim_id}/later
- Why: 'Prove it / Later (claim made in chat, YOU-11)' (`Beliefs.tsx:193`).
- Request: `{skill, turn_id}` (the chat turn where the student said 'I know X'). Response: `{claim_id, offered: true}`; one open offer per (student, skill, turn), so a repeat returns the same id. `prove` returns the 3-question proof as C1; `later` returns `{claim_id, status: 'later'}` and costs the student nothing.
- Persistence: a claim-offer row (student, skill, turn_id, status open/proved/later). 'Later' must not lower any score.
- Owner: tech lead (stream 6; the claim is made in a Plux turn, `prototype/api/plux/*` is stream 6).

### C4. Proof by day: GET /api/students/{sid}/proof/days, GET .../proof/days/{date}
- Why: 'Proof-by-day strip, 12 weeks, rest day' (`Proof.tsx:34`) and 'Day detail' (`Proof.tsx:68`). `GET /habits` has a weekly rollup only.
- Request: `?weeks=12` (1 to 26). Response: `{from, to, days: [{date, count, rest: boolean}]}`; day detail `{date, items: [{skill, what, branch}]}`.
- Persistence: none new; reads the evidence events by day. 'Rest day' comes from the plan's rest-day rule (decide whether a day with no plan is rest or just empty). 'Marks earned' on the same screen needs `GET /rewards` (ticket 12).
- Owner: tech-2 (stream 5) for the evidence reader, tech lead for the route.

### C5. Pick-ups On / Fewer / Off: PUT /api/students/{sid}/memory/pickups
- Why: 'Pick-ups On/Fewer/Off' (`Keeps.tsx:124`). The full draft is in [05-you-memory-pickups-disputes.md](05-you-memory-pickups-disputes.md) ('PUT /api/students/{sid}/memory/pickups', `{mode}`, response `{mode, paused}`). Not repeated here.
- Owner: tech lead (stream 6, memory gate).

### C6. Settings: language, tone, effort: GET and PUT /api/students/{sid}/settings
- Why: 'Language / Tone' (`Settings.tsx:31`; LANG-01/02) and 'Effort and Model picker' (`Settings.tsx:39`). The model list already exists (`GET /api/models`); the effort write does not. Nothing stores a per-student language or tone on the base.
- Request PUT: `{language?: string, tone?: string, effort?: string}`; the allowed values are the ones `Settings.tsx` offers (read them from the file when building; 'Quick' is the first effort tier, the rest is not stated in the audit evidence). Response: the full settings object. GET returns the same.
- Persistence: three fields on the student, read by Plux at the start of a turn (`plux/modeldoor` honours effort). Defaults when unset; a value the screen does not offer is a 422.
- Owner: tech lead (stream 6; `prototype/api/plux/*`).

### C7. Habits start over, lighter-week status: POST /api/students/{sid}/habits/reset, GET /api/students/{sid}/lighter-week
- Why: 'Habits Start over' (`Settings.tsx:48`) and 'Lighter week status' (`Settings.tsx:53`). The opt-in switch next to them already has a route (`POST /habits/opt-in`, in the 15 wiring-only rows).
- Habits reset: no body; response `{reset: true}`; deletes the rolled-up habit rows for that student only, and a second call is a no-op. Lighter-week status: response `{until: date | null}`; the POST that starts one is drafted in ticket 05 (`POST /lighter-week`, consent first, ends on its own, extendable once).
- Persistence: delete rows; the lighter-week note is the dated, expiring note ticket 05 describes. No health text stored.
- Owner: tech lead (stream 6).

### C8. Result-sheet PDF import: POST /api/students/{sid}/record/import/consent, POST .../record/import, POST .../record/import/{import_id}/confirm, DELETE .../record/import/{import_id}
- Why: 'Add a term: choose PDF, read, fix rows, Confirm N rows' (`Record.tsx:111`). Needs ticket 12 (`academic_record.router`) and may already exist on `origin/wbs/5.48-t205-transcript-upload` (`transcript_routes.py`, unmerged; check it before writing anything new).
- Request: consent `{accepted: true}`; import: multipart file; confirm `{rows: [{term, course_code, grade, credits}]}`. Response: import `{import_id, rows: [...]}` read in the process; confirm `{written: n, replan: {status, version}}`.
- Persistence and constraints: PS section 5, the file never goes to an outside service (parse in process); the file is deleted on confirm or delete; rows are written through the record routes with the revision check; the consent is stored.
- Owner: tech lead (stream 6); the screen is stream 1.

### C9. Typed CGPA and runway: GET /api/students/{sid}/profile (and a runway read)
- Why: 'CGPA runway (typed CGPA, Dont know it)' (`Record.tsx:169`). `POST /api/students/{sid}/profile` already saves cgpa, but no GET reads it back (ticket 11 row 6). The screen also reads a runway rule list (`RULE`, `STOPS`).
- Response GET: `{cgpa: number | null, grades?: [...], headroom?: ...}` (what POST saves). The runway: decide whether it is computed on the screen from the saved cgpa and the rule (then no route), or served as `{cgpa, runway: [{stop, needed}]}` by code (then a route). The audit evidence does not say which; the product lead decides.
- Persistence: none new; fixes ticket 11 row 6.
- Owner: tech lead (stream 6).

### C10. Pass face: which lines are shown (optional): PUT /api/students/{sid}/pass
- Why: 'Show/hide lines, save image, flip' (`state.ts:53`). Only needed if the choice has to survive a reload; the audit marks it conditional. Cheapest option: keep it in the browser and record the decision on this ticket.
- Request: `{shown: [line_id]}`; response the same. Persistence: one row per student. Owner: stream 6 if wanted.

### C11. Catch it: POST /api/students/{sid}/board/catch
- Why: 'Catch it / That is wrong / Looks right' (`LearnBoard.tsx:496`; R-223, R-224). Not `POST /board-tap`: the delta proof shows board-tap is a graded tap on an `ask` beat (`{skill, item, correct}`), not a planted wrong answer with a verdict.
- Request: `{skill, item, planted: string, verdict: 'wrong' | 'looks_right'}`. Response: `{recorded, correct, strong_evidence: boolean}`.
- Persistence: an event like the `board_practice` one board-tap writes (proven in `raw/delta-proof.json`: one event, a fresh process reads it); catching a planted error counts as strong evidence only by the rule in code.
- Owner: tech lead (stream 6; `prototype/api/board/*`).

### C12. Four new checked kinds: graph, sort, probtree, confusion
- Why: 'Four new checked kinds' (`frontend/src/scenes/checked.ts:1`, R-140). The base holds the 7 older kinds in `prototype/api/board/stock.py` and `components.py`.
- Change: scene JSON for the four kinds and the answer computed in code on the server; `checked.ts` duplicates that logic on the client, so one side must be the source of truth (server) and the client only draws. No new route: a new `kind` value in the existing scene payload (`GET /api/board/scenes`, ticket 12 mounts it).
- Persistence: none. Owner: tech lead (stream 6; board).

### F1. Field additions on existing routes

- `GET /api/students/{sid}/model`: add `confidence {sure, total}` and `solo {alone, tried}` with a minimum-sample rule (R-033, R-127; `Beliefs`/`data.ts:137`). Same fields as ticket 05 row 113. Also 'Plux is sure' strength tier and `sources[].span` (the Skill wall row, which has a route) are not in the payload.

## Cost to choose from

Biggest: C8 (PDF import, consent, deletion, PS 5), C2 and C1 (new belief rules), C6 (Plux reads language and tone). Smallest: C4, C7, C9, C10 (reads or one row). C12 is code, not a route. Nothing here is built until the product lead says which of the 16 are wanted for the submission.

## Done when

For each contract the product lead keeps: (1) a persistence round-trip test passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes classified and the call sites in the allowlist; (3) the matching rows in `raw/int111-new-elements.json` are re-judged `yes`; (4) a contract the product lead drops is recorded on this ticket with the date.

Who does what: frontend items go to the product lead (stream 1, `frontend/*`); backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
