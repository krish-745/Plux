---
id: T279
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
# T279: Frontend wiring defects on 3.14: shape gaps, swallowed errors, local-state flips

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 13-frontend-wiring-defects-314. Draft ticket from the contract audit (3.14 report), not yet in ops/tasks. Label: **read** (nothing was run in a browser; the runtime proof in WIRED-314.md section 8 is meant to confirm). `file:line` refer to `origin/wbs/3.14-integration` `c0117537` unless marked `@1ea453eb`.

Owner (suggested, tech-pm decides): stream 1 product-and-ui (product-lead) for `frontend/*`; tech-3 did the wiring and is the natural doer; stream 6 (tech-lead) for the two backend-side items marked below.

The screens call the backend now, but several calls do not do what the screen implies. This ticket lists every defect found, so the wiring is not called done while the UI shows success the server never gave. Counts come from `raw/int314-*.json` through `raw/build-314.py`.

## A. The 9 shape gaps, with the fix

| Call | Route | file:line | What is wrong | Fix | Owner |
|---|---|---|---|---|---|
| C08 | PATCH `/api/onboarding/{draft_id} step=sharpen` | frontend/src/riffs/onboarding/v4/api.ts:33; frontend/src/riffs/onboarding/v4/Flow.tsx:113 | An unmapped lead is never sharpened: `sharpenValue` returns null, `persist()` drops it, finish can 409 'still to answer: sharpen'. | Send `{choice: 'keep'}` for an unmapped lead (the backend accepts it); do not drop a null in `persist()`. | product lead (frontend); backend already accepts |
| C09 | PATCH `/api/onboarding/{draft_id} step=background` | frontend/src/riffs/onboarding/v4/api.ts:33; frontend/src/riffs/onboarding/v4/Flow.tsx:499-506 | The CGPA and the transcript rows the student typed are collected but never sent. | Add `cgpa` and `grades` to `backgroundValue()`; the PATCH background step accepts both. Read-back needs the GET in ticket 11 row 6. | product lead (frontend) |
| C24 | POST `/api/students/{sid}/proposals/{id}/approve` | frontend/src/riffs/today/v2/api.ts:54; frontend/src/riffs/today/v2/Rows.tsx:121-122 | Approve is fire-and-forget; the card flips to 'approved' even on 404, 409 or refused. | Await the call, read `status`, flip local state only on an approved result, show the error otherwise. | product lead (frontend) |
| C25 | POST `/api/students/{sid}/proposals/{id}/decline` | frontend/src/riffs/today/v2/api.ts:55 | No reason picker; every decline is stored as `something_else`. | Add a picker for `not_enough_time`, `not_my_goal`, `rather_choose`, `something_else` and send it; read the result. | product lead (frontend) |
| C30 | GET `/api/students/{sid}/plan-log` | frontend/src/riffs/plan/v1/api.ts:31 | The TS type `PlanLogResponse` declares `next_before`; the backend returns `{entries, more}`. | Change the type to `{entries, more}` (or add `next_before` to the route). Type only: the body is never read yet. | product lead (frontend) |
| C31 | GET `/api/students/{sid}/model` | frontend/src/riffs/plan/v1/api.ts:32 | `adaptModelTopic` uses `topics[0].name` as 'the topic the student is at'; the route sorts by proof state, so that is not today's step. `bar` is not in the rows. | Use `/today` `step.topic_name` (C19) for the current topic, or add a `current` flag to the model route. Drop `bar` or add it. | product lead (frontend); tech lead if the route changes |
| C34 | GET `/api/students/{sid}/mock` | frontend/src/mvp/arenaApi.ts:60; frontend/src/mvp/ArenaScreen.tsx:174 | The live mock overwrites the paper mock's own questions, and a 25-minute paper run is graded against the backend's 20-minute clock (late by definition). | Apply the live mock only in live-mock mode; or send the minutes with the answers and grade `within_time` on them. Show `ready`/`why` when `questions` is empty. | product lead (frontend); tech lead for the minutes parameter |
| C38 | POST `/api/plux/turn` | frontend/src/agent/api.ts:12; frontend/src/agent/TalkScreen.tsx:35 | The turn is not bound to the thread the UI opened, `off_record` is never sent (an off-the-record Talk turn is stored), `fallback` shows as a normal reply, cites and sources are dropped. | Send `off_record` from the dock toggle; bind the turn to the thread (`agent.py` ignores `session_id`); label a fallback reply; render `cites` as source chips. | tech-3 (Talk wiring); tech lead for `plux/router.py` thread binding |
| C47 | GET `/api/admin/lab/calls?limit=30` | frontend/src/mvp/AdminLive.tsx:101-115; prototype/api/lab.py:67-80 | The route returns the OLDEST 30 calls (`ORDER BY id ASC LIMIT 30`); the page titles them 'newest real model calls' and also receives full prompts. | Order by id DESC, and drop `system`, `user`, `text` from the list payload (fetch one call on demand). | tech lead (lab.py) |

## B. Writes whose result is dropped, errors swallowed, local state flipped (11 calls)

Rule for all of them: await the call, read the result, change the screen only after a 2xx, show the refusal otherwise, never `console.warn` and move on.

| Call | Route | file:line | What happens |
|---|---|---|---|
| C05 | PATCH `/api/onboarding/{draft_id} step=who` | frontend/src/riffs/onboarding/v4/api.ts:33 | saveStep; failure only console.warn (Flow.tsx:116). |
| C06 | PATCH `/api/onboarding/{draft_id} step=consent` | frontend/src/riffs/onboarding/v4/api.ts:33 | Both values are literal true; the Consent card cannot be submitted unticked (Cards.tsx:85), no decline path. |
| C07 | PATCH `/api/onboarding/{draft_id} step=goals` | frontend/src/riffs/onboarding/v4/api.ts:33 | Ids resolved through options; unknown id becomes not_sure. |
| C08 | PATCH `/api/onboarding/{draft_id} step=sharpen` | frontend/src/riffs/onboarding/v4/api.ts:33 | Skipped when sharpenValue returns null (persist drops a null value, Flow.tsx:113). |
| C09 | PATCH `/api/onboarding/{draft_id} step=background` | frontend/src/riffs/onboarding/v4/api.ts:33 | Sent twice: first with not_passed=[], then with unticked core codes. |
| C10 | PATCH `/api/onboarding/{draft_id} step=claims` | frontend/src/riffs/onboarding/v4/api.ts:33 | levels is always {} (riff asks no self-rated levels). |
| C11 | PATCH `/api/onboarding/{draft_id} step=time` | frontend/src/riffs/onboarding/v4/api.ts:33 | result dropped |
| C12 | PATCH `/api/onboarding/{draft_id} step=voice` | frontend/src/riffs/onboarding/v4/api.ts:33 | result dropped |
| C15 | POST `/api/onboarding/{draft_id}/check/skip` | frontend/src/riffs/onboarding/v4/api.ts:38 | Also called by finishLive when next_step==='check'. |
| C24 | POST `/api/students/{sid}/proposals/{id}/approve` | frontend/src/riffs/today/v2/api.ts:54 | Fire-and-forget; result and errors dropped (.catch(()=>undefined)), local state flips regardless. |
| C25 | POST `/api/students/{sid}/proposals/{id}/decline` | frontend/src/riffs/today/v2/api.ts:55 | No reason picker in the UI; always something_else. Fire-and-forget. |

Also: `X03` (`frontend/src/base/api.ts:8`) is a second client that turns every error into `null`, so a failed read looks like an empty screen; `X02` (`frontend/src/api/client.ts:29`) falls back to student `S028` when no sid is set (no auth, a gap the file notes). Use one client; let errors reach the screen.

## C. Writes the student sees as saved that stay in memory or browser storage

17 of the 20 unsaved writes (WIRED-314.md section 4) have a mounted route today, so the fix is wiring, not a new route. The other rows need ticket 12 (mount) first.

| WIRED-314 §4 row | What the student does | file:line | Kept in | Route that holds it |
|---|---|---|---|---|
| 3 | Onboarding: a PATCH step that fails (422) or finish that fails | frontend/src/riffs/onboarding/v4/Flow.tsx:116, 576 | none (console.warn only) | PATCH /api/onboarding/{id}, POST .../finish |
| 4 | Onboarding: sharpen for an unmapped lead goal | frontend/src/riffs/onboarding/v4/Flow.tsx:451 / api.ts:63 | dropped (persist ignores null) | PATCH step=sharpen choice=keep is accepted by backend |
| 5 | Onboarding: typed CGPA and uploaded/reviewed transcript rows, 'about me' line | frontend/src/riffs/onboarding/v4/Flow.tsx:499-506, 565 | memory (Profile ref) | Background.cgpa/grades accepted by PATCH background; transcript/upload routes e~ |
| 6 | Onboarding: claimed-topic test-out answers | frontend/src/riffs/onboarding/v4/Flow.tsx:413 (liveCheck=fa~ | memory | check/answer exists |
| 7 | Onboarding at #welcome (the app's real entry) | frontend/src/base/OnboardingScreen.tsx | localStorage funda-onb-v1 + funda-mvp-v2 | POST /api/onboarding + PATCH steps |
| 8 | Today: approve/decline a change when no live proposal exists, and any approve/d~ | frontend/src/riffs/today/v2/Rows.tsx:116-122 | valtio today.changes (memory) | POST proposals/{id}/approve/decline |
| 9 | Today: dismiss/open a nudge | frontend/src/riffs/today/v2/api.ts:53 | not done at all | POST nudges/{id}/{opened/dismissed} |
| 10 | Today/Home: change cards approve, decline, undo, keep (/mvp) | frontend/src/mvp/ChangeCards.tsx:72-84 | valtio log + localStorage funda-mvp-v2 | proposals approve/decline, plan-log put-back/object |
| 11 | Plan: put back a version / object / move a clash | frontend/src/riffs/plan/v1/Sheets.tsx:170, 508 | valtio plan state (memory, lost on reload) | POST plan-log/{v}/put-back/object |
| 12 | Arena mock: flag a question, Save mistake, 'added to Notebook' | frontend/src/mvp/ArenaScreen.tsx:273, 371 | React state / localStorage notebook | POST /api/items/{item_id}/flag |
| 13 | Arena mock result (agreed 'x of y right', level) | frontend/src/mvp/ArenaScreen.tsx:208 | valtio arena.results (not in persist.ts) | POST mock/answers persists evidence only for live MCQ mocks |
| 14 | Arena practice answers and hints | frontend/src/mvp/ArenaScreen.tsx:719 | valtio arena.tries (memory) | POST /blocks/{topic}/answers, rapid-fire/answer |
| 15 | Evidence from cards/practice (levels, proof, coins) | frontend/src/mvp/evidence.ts:47 | localStorage funda-mvp-v2 | POST /blocks/{topic}/answers |
| 16 | You: correct / object to / forget a Plux belief, memory edits | frontend/src/mvp/YouMore.tsx:74, 140, 294 | valtio log/memory + localStorage | POST/PATCH/DELETE /memory/{id}, /memory/forget-all |
| 17 | Voice choice, journeys, prefs, settings (/mvp) | frontend/src/mvp/VoicePick.tsx:15 | valtio prefs + localStorage | onboarding PATCH voice only; no student prefs route called |
| 18 | Dock chat 'Keep this', off-the-record, reply feedback | frontend/src/agent/agent.ts:91-105; mvp/dock.ts:88 | valtio (memory) | POST /plux/turn off_record, POST /memory |
| 19 | Admin: edit a catalogue course | frontend/src/mvp/AdminScreen.tsx:107-118 | React state (memory) | PATCH /api/admin/edit/course/{code} |

Unmounted (ticket 12 first): rows 1, 2.

## D. Reads fetched and never shown (6)

Render the data or stop fetching it. A fetched-and-dropped read hides a screen that still shows sample.

| Call | Route | file:line | Note |
|---|---|---|---|
| C19 | `/api/students/{sid}/today` | frontend/src/riffs/today/v2/api.ts:45 | Fetched into today.live.data via adaptToday but nothing renders it (only today.live.proposals is read, Rows.tsx:115). |
| C20 | `/api/students/{sid}/nudges` | frontend/src/riffs/today/v2/api.ts:46 | Fetched, never rendered. |
| C22 | `/api/students/{sid}/options` | frontend/src/riffs/today/v2/api.ts:48 | Fetched into today.live.options, never read. |
| C28 | `/api/students/{sid}/plan/semester` | frontend/src/riffs/plan/v1/api.ts:29 | Fetched into plan.live.semester, never read. |
| C29 | `/api/students/{sid}/plan/past` | frontend/src/riffs/plan/v1/api.ts:30 | Fetched, never read. |
| C30 | `/api/students/{sid}/plan-log` | frontend/src/riffs/plan/v1/api.ts:31 | Fetched, never read (Sheets keeps change cards local). |

## E. Wrappers defined and never invoked (13)

Wire each to its screen or delete it. The five `C49a`-`C49e` rows in `frontend/src/mvp/adminApi.ts` duplicate the calls `AdminLive.tsx` already makes through `base/api.ts`: delete them.

| Call | Route | file:line | Note |
|---|---|---|---|
| C16 | POST `/api/onboarding/{draft_id}/ask` | frontend/src/riffs/onboarding/v4/api.ts:39 | askGuide wrapper; never called (side question stays sample). |
| C17 | POST `/api/onboarding/{draft_id}/guide` | frontend/src/riffs/onboarding/v4/api.ts:40 | guide wrapper; never called. |
| C23 | POST `/api/students/{sid}/nudges/{id}/{status}` | frontend/src/riffs/today/v2/api.ts:53 | markNudge wrapper; never called. |
| C26 | POST `/api/students/{sid}/options/choose` | frontend/src/riffs/today/v2/api.ts:57 | chooseOption wrapper; never called. |
| C32 | POST `/api/students/{sid}/plan-log/{version}/put-back` | frontend/src/riffs/plan/v1/api.ts:51 | putBack never imported; Sheets.tsx:508 keeps it local (file comment says so). |
| C33 | POST `/api/students/{sid}/plan-log/{version}/object` | frontend/src/riffs/plan/v1/api.ts:55 | objectTo never imported. |
| C36 | POST `/api/engine2/{sid}/rapid-fire/next` | frontend/src/mvp/arenaApi.ts:62 | rapidNext wrapper; never called (ArenaScreen.tsx:688 says wiring is pending). |
| C37 | POST `/api/engine2/{sid}/rapid-fire/answer` | frontend/src/mvp/arenaApi.ts:63 | rapidAnswer wrapper; never called. |
| C49a | GET `/api/admin/status` | frontend/src/mvp/adminApi.ts:7 | Duplicate wrapper in adminApi.ts; never imported (AdminLive.tsx uses base/api.ts directly). |
| C49b | GET `/api/admin/flags` | frontend/src/mvp/adminApi.ts:8 | Duplicate wrapper in adminApi.ts; never imported (AdminLive.tsx uses base/api.ts directly). |
| C49c | GET `/api/admin/feedback` | frontend/src/mvp/adminApi.ts:9 | Duplicate wrapper in adminApi.ts; never imported (AdminLive.tsx uses base/api.ts directly). |
| C49d | POST `/api/admin/flags/{question_id}/clear` | frontend/src/mvp/adminApi.ts:10 | Duplicate wrapper in adminApi.ts; never imported (AdminLive.tsx uses base/api.ts directly). |
| C49e | POST `/api/admin/reset` | frontend/src/mvp/adminApi.ts:11 | Duplicate wrapper in adminApi.ts; never imported (AdminLive.tsx uses base/api.ts directly). |

## F. 1.11 elements whose route exists on the base (15): wire them

These need no new route. They are on sample data on 3.14 (You v1, Board). `file:line` at `@1ea453eb` are the 1.11 files; on 3.14 the same files carry the synced copy.

| Screen | UI element | file:line (@1ea453eb) | Route that exists | Contract note |
|---|---|---|---|---|
| You/Beliefs | Skill wall (state, source, strength, claim per skill) | frontend/src/riffs/you/v1/sections/Beliefs.tsx:45@1ea453eb | GET /api/students/{sid}/model | Map views topics[] to Belief{state,source,strength,claim,evidence[]}; "Plux is sure" strength tier and source~ |
| You/Keeps | Active / proposed / older memory list | frontend/src/riffs/you/v1/sections/Keeps.tsx:47@1ea453eb | GET /api/students/{sid}/memory |  |
| You/Keeps | Edit what Plux keeps (Save) | frontend/src/riffs/you/v1/sections/Keeps.tsx:22@1ea453eb | PATCH /api/students/{sid}/memory/{memory_id} |  |
| You/Keeps | Forget (one) | frontend/src/riffs/you/v1/sections/Keeps.tsx:33@1ea453eb | DELETE /api/students/{sid}/memory/{memory_id} | Receipt only after done (record.ts:160) |
| You/Keeps | Keep this / Dont keep (proposed) | frontend/src/riffs/you/v1/sections/Keeps.tsx:53@1ea453eb | POST .../memory/{memory_id}/confirm / /reject |  |
| You/Keeps | Still true / Correct it / Forget | frontend/src/riffs/you/v1/sections/Keeps.tsx:81@1ea453eb | POST .../memory/{memory_id}/confirm + PATCH | Confirm that "still true" is a confirm of an active row and a correction a supersede |
| You/Keeps | Forget everything (slide to confirm) | frontend/src/riffs/you/v1/sections/Keeps.tsx:100@1ea453eb | POST /api/students/{sid}/memory/forget-all |  |
| You/Keeps | Memory On/Paused | frontend/src/riffs/you/v1/sections/Keeps.tsx:118@1ea453eb | POST /api/students/{sid}/memory/pause |  |
| You/Keeps | Download | frontend/src/riffs/you/v1/sections/Keeps.tsx:130@1ea453eb | GET /api/students/{sid}/memory/export |  |
| You/Settings | Let Plux learn your habits switch | frontend/src/riffs/you/v1/sections/Settings.tsx:46@1ea453eb | POST /api/students/{sid}/habits/opt-in | Off/opt-out path to confirm |
| Board | Boards drawer (grouped thread list, new board) | frontend/src/base/LearnBoard.tsx:2481@1ea453eb | GET /api/students/{sid}/threads?kind=board; POST /api/students/{sid}/threads | Group "In your plan / Other lessons" is client side; confirm surface_key |
| Board | Dock composer / side questions (assistant-ui) | frontend/src/base/LearnBoard.tsx:2017@1ea453eb | POST /api/plux/turn (SSE) ; POST /api/threads/{tid}/asides/{turn_id}/save | Side-answer citations (sources[]) shape |
| Board | Ask about any drawn part (askAbout) | frontend/src/base/LearnBoard.tsx:1165@1ea453eb | POST /api/plux/turn | Part context chip as turn input (scene part id + text) |
| Board | Flag dialog (Wrong/Confusing/Inappropriate/Something el~ | frontend/src/base/LearnBoard.tsx:2307@1ea453eb | POST /api/items/{item_id}/flag | Flag reasons list vs flags.py kinds |
| Plan | Practice and exam performance gap (status row plan-prac~ | frontend/src/studio/status.json:646@1ea453eb | GET /api/students/{sid}/gaps | Not drawn yet (design todo) |

## Done when

(1) every row in A to E is fixed or waived in writing on this ticket; (2) for each fixed write, a browser or component test shows the screen unchanged after a 4xx and changed after a 2xx, and a reload shows the saved value; (3) the 15 rows in F call their route and render the answer; (4) `raw/int314-shape-check.json` is re-judged and the 9 gaps read `ok`; (5) the runtime proof (WIRED-314.md section 8) shows the journey with these calls.

Who does what: frontend items go to the product lead (stream 1, `frontend/*`); backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
