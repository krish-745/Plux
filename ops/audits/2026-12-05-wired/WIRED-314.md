# Wired report: front end vs backend, refreshed 5 Dec on today's tips

For tech-pm. Refresh of the 4 Dec report (base `07968aa5`). **This refresh is mostly "Read"**: routes come from importing each tip's FastAPI app and dumping its OpenAPI (no server started, no request run); front-end calls come from a static scan of `frontend/src`. Nothing here is "Proven" by a request. The old report's runtime proof (174 routes called once, journey 1 in a browser) is not repeated and is not claimed for the new tips.

Words used. **Proven**: a request was executed. **Read**: code or a route dump was read; nothing ran. **Wired**: a screen calls the route and uses the answer. **Partly wired**: it calls, but part of the screen or answer is still sample.

## 0. Tips (all fetched 5 Dec)

| Role | Branch | Tip |
|---|---|---|
| Front end (product lead) | `origin/wbs/1.11-prd-v2-build` | `c12d0214` |
| Backend (tech lead) | `origin/wbs/6.4-unified-backend` | `1aad4645` |
| 3.14 integration (tech-3) | `origin/wbs/3.14-integration` | `5a84865f` |
| Reference | `origin/v2-final` | `432525a2` (14:15 IST) |

**Read this first.** The tips do not line up the way the brief says. `v2-final` already contains the whole of 3.14 and the whole of the 6.4 backend, plus 71 more commits: the front end synced to 1.11 (`baaa431d`), onboarding v5 wired to the new onboarding API, and the Today, Plan, Notebook, Arena and You riffs wired to the live backend, with 26 new backend routes. 3.14 itself has none of that: it stops at 2 You v1 commits after its last 6.4 merge and has not taken 6.4's router mounts (`083da7a6`), the onboarding API (`0ac506f7`) or the voice merge. And the 1.11 front end tip makes no API calls at all (the only `/api/` string in its `frontend/` is the Next.js rewrite): it is the design, not the wiring. So the integrated, wired front end today lives on `v2-final`, not on 3.14. Every table below says which tip it describes.

## In plain words

- **What we checked.** The routes each backend tip serves, against the API calls each front end tip makes, plus the open tickets. All of it is read from code and route dumps, none of it run.
- **The backend tip has grown.** 6.4 serves **237** operations (254 with the studio, uploads, board and sharing switches on). The old report had 189. 3.14's own backend has only **179**: it lacks 58 that 6.4 has (calendar, notebook, to-dos, rewards, challenges, academic record, goal mocks, new onboarding steps, admin lab).
- **The routers that were "not mounted" are mounted on 6.4.** T278's job is done in code on 6.4 (`083da7a6`); the ticket file on main still says open. They are not on 3.14.
- **3.14 front end.** 61 call sites to 50 distinct routes. Against 3.14's own backend, 4 calls have no route: `record`, `rewards`, `rewards/shop/{item}` (routers 3.14 does not have, 6.4 does) and `/api/engine2/{sid}/levels` (next point).
- **One real path bug.** The You screen calls `/api/engine2/{sid}/levels`, but the backend serves it at `/engine2/{sid}/levels`, with no `/api`, so the front end's proxy never reaches it. No tip has it right. It falls back to sample. (Read.)
- **v2-final is where the wiring is.** It holds all of 3.14, all of 6.4 and 71 more commits: front end synced to 1.11, onboarding v5 wired, and Today, Plan, Notebook, Arena and You wired to the live backend, with **26 backend routes that 6.4 does not have**. Its front end makes 129 call sites to 102 routes; 108 of its 263 operations are called.
- **The 6.4 backend does not yet serve what v2-final's front end calls.** 26 of the front end's routes have no route on 6.4: 25 exist only on v2-final (Arena run record, practice, sprint, talk and hand-in; deck and packs; plan days and degree; goals overview; notebook history and delete; You settings and disputes; habits reset) and 1 is the levels bug.
- **3.14 is 71 commits behind v2-final** and takes none of that. The 1.11 front end tip (`c12d0214`) makes no API calls at all: it is the design, not the wiring.
- **Backend routes with no screen.** On 6.4 against the v2-final front end: 154 of 237 are not called (78 admin or test, 76 for students). The old report said 158 of 189. Against 3.14's front end: 183 of 237.
- **Writes that did not survive a reload.** Of the 20 old ones, a code read of v2-final says: 0 fully save, 6 partly, 13 still local only, 1 gone (the nudge write has no call site). The notebook now posts blocks to the server; the older `mvp` store still keeps notes in localStorage.
- **Shape gaps.** Today approve and decline are still fire-and-forget on v2-final (`void approveProposal(...)`, `Rows.tsx:139`). Onboarding v5 sends the sharpen choice; I found no grades or CGPA sent. Section 3.4 is a spot check, not the full 9.
- **Not redone.** The 179-element sample count was not re-derived (a helper failed on it; section 3.3 has file-level numbers instead). The old runtime proof is not repeated.
- **What to do first.** (1) Tech lead: take the 25 v2-final-only routes onto 6.4, or name v2-final the base. (2) Tech-3: bring 3.14 up to v2-final before merging more. (3) Fix the levels path. (4) Product lead: await and read the approve, decline and nudge calls. (5) Then screens for routes with no screen, easy first.

## What changed since 07968aa5

| Item | 4 Dec report | Now |
|---|---|---|
| Backend operations (6.4) | 189 | **237** (+48: onboarding v5 API 7, mounted routers, voice, T256/T257 admin) |
| Routers not mounted (notebook, todos, rewards, challenges, record, goal mocks, quant interview/arena, admin lab) | unmounted | **mounted on 6.4** (`083da7a6`); flag-gated still off: studio, uploads, board, sharing, outside work (+17 ops with all four switches on) |
| 3.14 backend | 189 | **179** (no mounts, no calendar, no new onboarding) |
| Front end calls | 59 call defs | 3.14: 61 call sites (50 routes). v2-final: 129 (102 routes) |
| Calls with no route | 0 | 3.14 vs own backend: 4. v2-final front end vs 6.4: 26 (25 only on v2-final, 1 levels bug) |
| 1.11 front end | `1ea453eb`, synced into 3.14 | `c12d0214`, 56 front end commits later, still design only; v2-final took it up to `baaa431d` |
| Riffs wired live | onboarding v4 only | v2-final: Today v2, Plan v1, Notebook v1, Arena v1, You v1, onboarding v5 |
| T278 (mount routers) | open | done on 6.4 in code; ticket still open on main |
| T256/T257 admin | in progress | on 6.4 (`ed32642c`, `f9147de1`) and the Admin tabs on 3.14 (`81b31b2e`, `8a57feb2`); T281 still open |

## Who does what next

| Owner | Work | Ticket |
|---|---|---|
| tech-lead | Put the 25 v2-final-only routes (26 operations) on 6.4; decide base (6.4 vs v2-final); close T278 on main; contract gate baseline 237 to 263 | T278, T280 |
| tech-lead | Routes the new screens need that no tip has (You v1 beliefs/proof, Board kinds): 16 elements | T280 |
| tech-3 | Bring 3.14 up to `v2-final` (it is 71 commits behind); live Notebook, Today, Plan, Arena rows | T259 to T266 |
| product-lead | Await and read writes: approve, decline, nudge status; add the decline reason picker; CGPA and grades in onboarding v5; fix the levels path (or ask tech-lead to add `/api`) | T279 |
| product-lead | Screens for routes with no screen (tiers below) | new |
| tech-3 and tech-lead | Admin catalogue, turns, merge | T265, T281 |

All ticket files on `origin/main` read `status: open`, updated 5 Dec. Owners: T259 to T266 tech-3; T278, T280, T281 tech-lead; T279 product-lead.

## Backend endpoints with no screen: how much front end work

Routes on **6.4 that the v2-final front end does not call** (76 student routes; 78 admin or test are listed separately). Days are the old report's rough estimates for one developer; groups that are now partly wired show "re-estimate". They are not measurements.

### VERY HIGH (8 groups, 31 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Professor chat: turns, streaming, threads, history | 6 | 5 to 8 | no screen yet |
| Speech and voice | 9 | 5 to 8 | no screen yet |
| Board (flag-gated) | 1 | 5 to 8 | no screen yet |
| Gate mock test | 5 | 4 to 6 | no screen yet |
| Rapid fire practice | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Note uploads (flag-gated) | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Studio rooms (flag-gated) | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Goal mocks, quant interview, mental maths | 10 | 6 to 10 | no screen yet |

### MEDIUM (13 groups, 31 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Quant mock test | 4 | 2 to 3 | no screen yet |
| Calendar: slots, settings, week view | 4 | 2 to 3 | no screen yet |
| Ground an answer in notes | 2 | 1 to 2 | no screen yet |
| Memory: list and edits | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Lesson blocks | 2 | 2 to 3 | no screen yet |
| Profile, goal, reject course, start session | 3 | 2 to 3 | no screen yet |
| Outside skills: mini-check | 3 | 1 to 2 | no screen yet |
| Fit band, plan or blocked, levers | 3 | 2 to 3 | no screen yet |
| Onboarding extras (ask, guide, say, teach, test-out, about) | 2 | 1 to 2 | no screen yet |
| Notebook save and versions | 1 | 2 to 3 | no screen yet |
| To-dos and rewards (marks book, shop) | 1 | 2 to 4 | no screen yet |
| Challenges | 6 | 2 to 3 | no screen yet |
| Academic record | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |

### EASY (4 groups, 8 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Change cards: explain and feedback | 3 | 0.5 to 1 | no screen yet |
| Question help: hint and flag | 1 | 0.5 to 1 | no screen yet |
| Progress, gaps, ready next | 2 | 0.5 to 1 | no screen yet |
| Habits, memory privacy buttons, models, how-tos, past papers, nudges | 2 | 0.5 to 1 each | no screen yet |

Not in a group (6): `GET /api/goals`, `GET /api/students/{sid}/conversation`, `POST /api/sim/{sid}/week`, `POST /api/students/{sid}/clock/advance`, `POST /api/students/{sid}/voice/pending/{pid}/confirm` and `/cancel`.

Admin and internal, no tier: 78 operations (admin console, calendar overrides, turns, lab, time, edits, `/engine2/*` debug views, health).

Flag-gated routes (17 extra operations, off by default; each needs a screen when its switch goes on): studio 8, uploads and consent 3, board 3, sharing 3. Groups in the table whose count is 0 because their route set is flag-gated are in that line, not in the table.


## 3. Lists

### 3.1 Backend routes with no screen
Section above. Full list per tip: `wired/summary.json` (key `admin_ops`, `groups`, `other`) in the scratchpad; 6.4 vs 3.14 front end 183, vs v2-final front end 154, 3.14 backend vs its own front end 130.

### 3.2 Front end calls with no backend route
| Call | Where | On |
|---|---|---|
| `GET /api/engine2/{sid}/levels` | `frontend/src/riffs/you/v1/api.ts:163` | no tip: backend path has no `/api` prefix (`levels_router.py:19`) |
| `GET /api/students/{sid}/record`, `/rewards`, `/rewards/shop/{item}` | `riffs/you/v1/api-more.ts` | 3.14 backend only (on 6.4) |
| 25 Arena, deck, packs, plan days and degree, goals overview, notebook history and delete, You settings and disputes, habits reset routes | `riffs/arena/v1/api.ts`, `today/v2/api.ts`, `plan/v1/api.ts`, `notebook/v1/api.ts`, `you/v1/api-prefs.ts` | 6.4 backend (on v2-final) |

State on 3.14: the 25 are not started on 3.14 (it has neither the front end nor the routes); the Today, Plan, Notebook and Arena rows are T259 to T264 (tech-3, open). Method detection is crude (one call per line); paths are matched, methods are not.

### 3.3 Screens still on sample or localStorage
Not re-derived. The old 179 stand as a baseline. Read, file level on v2-final (`riffs/<screen>`): files that import the API client or a local adapter / files that mention "sample": today/v2 5 / 7, plan/v1 6 / 8, notebook/v1 2 / 4, arena/v1 7 / 5, you/v1 5 / 13, onboarding/v5 2 / 4 (plus 16 `mvp` and `base` screens untouched by the riffs). Files with localStorage under `riffs`: arena `studio/Pad.tsx`, notebook `store.ts`, onboarding v4 `api.ts`, v5 `Flow.tsx`. Moving a screen from sample to live needs an element-level pass; ask for it per screen.

### 3.4 Answer shapes (spot check of the old gaps, Read)
| Old | State on v2-final |
|---|---|
| C08 sharpen for an unmapped lead | v5 sends `{choice}` (`onboarding/v5/Flow.tsx:463`): looks fixed |
| C09 CGPA and grades never sent | not found in v5 `Flow.tsx` by search: open |
| C24 approve flips on error | still `void approveProposal(...)` (`today/v2/Rows.tsx:139`): open |
| C25 decline reason picker | `declinePlanProposal` still sends `something_else`: open |
| Others (C30, C31, C34, C38, C47) | not re-checked |

## 4. Unsaved writes (20), v2-final, Read
Source: helper read of each old row (a spot check of rows 1, 8, 9 matched). Partly 6 (notebook blocks post to `POST /api/students/{sid}/notebook`; Today approve and decline for a live proposal; Plan put-back and object for live entries; Arena mock submit; Admin course edit; Talk thread), local only 13 (older `mvp` notebook, onboarding v4 failures, onboarding bank/CGPA/test-out, Today and Home change cards, Arena flags, tries and evidence, You forget/edit, voice and prefs, Dock Keep this), gone 1 (nudge write, `markNudge` has no call site). Row-by-row evidence: `wired/out-writes.json`. 3.14 state per row: the same or older (`314_state` in that file). Note v2-final also saves You settings, disputes and habits reset through new routes (`you/v1/api-prefs.ts`).

## 7. What is proven and what is read
Proven: nothing in this refresh. Read: route lists (app imported, OpenAPI dumped, `LLM_FAKE=1`, fastapi 0.115 in a throwaway folder), front end call scan, ticket files, git history. Method gaps: calls built from variables outside the known prefixes are missed; methods are guessed per line.

## 9. Open items
- Ticket files on `origin/main` (T259 to T266, T278 to T281) all read `open`; code shows T278 mounted and parts of T259 to T264 done on v2-final. Ask tech-3 and tech-lead to update them.
- `wbs/3.14-integration` has no newer commit than `5a84865f`; if tech-3 is merging into it right now, nothing is pushed yet.
- Which branch is the base for the submission (3.14 or v2-final) is for tech-pm and tech-lead to say.

## 10. Rerun
`wired/fecalls.py`, `wired/match.py`, `wired/build.py` in the scratchpad; route dumps `be-routes-*.json`. Not wired into `raw/build-314.py`, which needs the old probe JSONs.
