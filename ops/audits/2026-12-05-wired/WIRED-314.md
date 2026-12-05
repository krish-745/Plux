# Wired report: front end vs backend on v2-final (the final branch)

For tech-pm. Refresh of the 4 Dec report (base `07968aa5`), redone 5 Dec on `origin/v2-final` only. **Mostly "Read"**: routes come from importing the v2-final app and dumping its OpenAPI (no server, no request); calls come from a static scan of `frontend/src`. Nothing here is "Proven" by a request, and the old runtime proof is not repeated.

## 0. Tip

| Branch | Tip | Role |
|---|---|---|
| `origin/v2-final` | `dd157ed5` (5 Dec 19:09 IST) | **the final branch: every number below is from it** |
| `origin/wbs/3.14-integration` | `eeb15e4e` | input; fully merged into v2-final |
| `origin/wbs/1.11-prd-v2-build` | `ef80115a` | input; fully merged into v2-final (front end) |
| `origin/wbs/6.4-unified-backend` | `302fbdb9` | input; **25 commits not on v2-final**, see section 5 (gaps) |

## In plain words

- **What we checked.** The routes v2-final serves against the API calls its front end makes. Read, not run.
- **Backend size.** v2-final serves **279** operations (296 with the studio, uploads, board and sharing switches on). The old report had 189. Every route the 6.4 backend tip serves is also on v2-final; v2-final has 42 more.
- **Front end.** 162 call sites to 124 distinct paths. 130 of the 279 operations are called by a screen; 149 are not (67 admin or test, 82 for students). The old report said 158 of 189 had no screen.
- **Calls with no route: one real one.** The You screen asks for the levels view. The backend serves it without the `/api` prefix (details in 3.2). The screen now tries that path first, but the front end's proxy only forwards `/api/*` (`next.config.ts:18`), so it still cannot reach it and falls back to sample. (Two other "no route" hits, the gate and quant mock paths, are my scanner reading a path built with a conditional; routes exist.)
- **Routers once unmounted are mounted** (notebook, to-dos, rewards, challenges, academic record, goal mocks, quant interview, admin lab). Still off by default behind switches: studio, uploads, board, sharing (+17 operations).
- **Writes that did not survive a reload** (the old 20): a code read at v2-final `432525a2` found 0 fully saved, 6 partly, 13 local only, 1 gone. **Not re-read at today's tip** (section 4).
- **Shape gaps.** Today approve and decline were still fire-and-forget at `432525a2`; onboarding v5 sends the sharpen choice but I found no grades or CGPA sent (spot check, section 3.4).
- **Not redone.** The 179-element sample count (a helper failed on it) and the runtime proof.
- **What to do first.** (1) Tech lead: decide the 25 commits on 6.4 (section 5), mostly the UPSC and quant finance seed and 132 profile rows. (2) Fix the levels path (proxy `/engine2`, or serve under `/api`). (3) Product lead: await and read the approve, decline and nudge calls. (4) Screens for the routes with no screen, easy first.

## What changed since 07968aa5

| Item | 4 Dec report | Now (v2-final `dd157ed5`) |
|---|---|---|
| Backend operations | 189 | **279** (296 with the switches on) |
| Unmounted routers | notebook, to-dos, rewards, challenges, record, goal mocks, quant, admin lab | mounted |
| Front end calls | 59 call defs | 162 call sites, 124 paths |
| Riffs live | onboarding v4 only | Today, Plan, Notebook, Arena, You, onboarding v5 |
| Routes with no screen | 158 of 189 | 149 of 279 (67 admin or test) |
| Calls with no route | 0 | 1 real (levels path) |
| 3.14 and 1.11 | separate | merged into v2-final |

## Who does what next

| Owner | Work | Ticket |
|---|---|---|
| tech-lead | Rule on the 25 commits only on 6.4 (section 5); close T278 on main (done in code); contract gate baseline to 279 | T278, T280 |
| tech-lead | Routes the new You and Board screens need that do not exist (16 elements) | T280 |
| tech-3 | Live data rows left on Today, Plan, Notebook, Arena; admin rows; sign-in and test hygiene | T259 to T266 |
| product-lead | Levels path; await and read approve, decline, nudge; CGPA and grades in onboarding v5; screens for routes with no screen | T279, new |
| tech-lead and tech-3 | Admin course changes and agent turns merge | T281 |

Ticket files on `origin/main` read `open` for T259 to T266 and T278 to T281; owners as in the files (T259 to T266 tech-3; T278, T280, T281 tech-lead; T279 product-lead).

## Backend endpoints with no screen: how much front end work

Operations on v2-final that its front end does not call: **82 for students** (78 admin or test ones excluded: 67). Days are the old report's rough one-developer estimates; "0 left" means a v2-final screen now calls the group or its routes are flag-gated. Not measurements.

### VERY HIGH (8 groups, 30 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Professor chat: turns, streaming, threads, history | 6 | 5 to 8 | no screen yet |
| Speech and voice | 8 | 5 to 8 | no screen yet |
| Board (flag-gated) | 1 | 5 to 8 | no screen yet |
| Gate mock test | 5 | 4 to 6 | no screen yet |
| Rapid fire practice | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Note uploads (flag-gated) | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Studio rooms (flag-gated) | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Goal mocks, quant interview, mental maths | 10 | 6 to 10 | no screen yet |

### MEDIUM (13 groups, 34 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Quant mock test | 4 | 2 to 3 | no screen yet |
| Calendar: slots, settings, week view | 4 | 2 to 3 | no screen yet |
| Ground an answer in notes | 2 | 1 to 2 | no screen yet |
| Memory: list and edits | 0 | 0 left; check shape | called by a v2-final screen, or flag-gated only |
| Lesson blocks | 3 | 2 to 3 | no screen yet |
| Profile, goal, reject course, start session | 3 | 2 to 3 | no screen yet |
| Outside skills: mini-check | 3 | 1 to 2 | no screen yet |
| Fit band, plan or blocked, levers | 3 | 2 to 3 | no screen yet |
| Onboarding extras (ask, guide, say, teach, test-out, about) | 2 | 1 to 2 | no screen yet |
| Notebook save and versions | 1 | 2 to 3 | no screen yet |
| To-dos and rewards (marks book, shop) | 1 | 2 to 4 | no screen yet |
| Challenges | 6 | 2 to 3 | no screen yet |
| Academic record | 2 | 2 to 3 | no screen yet |

### EASY (4 groups, 9 operations without a screen)

| Group | Ops with no screen | Old days | State |
|---|---|---|---|
| Change cards: explain and feedback | 3 | 0.5 to 1 | no screen yet |
| Question help: hint and flag | 2 | 0.5 to 1 | no screen yet |
| Progress, gaps, ready next | 2 | 0.5 to 1 | no screen yet |
| Habits, memory privacy buttons, models, how-tos, past papers, nudges | 2 | 0.5 to 1 each | no screen yet |

Not in a group (9): `GET /api/goals`, `GET /api/skills/{skill_id}/passages`, `GET /api/students/{sid}/arena`, `/conversation`, `/learning`, `POST /api/students/{sid}/attempts/{attempt_id}/answer` and `/hint`, `POST /api/students/{sid}/voice/pending/{pid}/confirm` and `/cancel`.

Admin and internal, no tier: 67 operations. Flag-gated, off by default: studio 8, uploads and consent 3, board 3, sharing 3 (17).

## 3. Lists

### 3.2 Front end calls with no backend route
`GET /api/engine2/{sid}/levels` (`frontend/src/riffs/you/v1/api.ts:169`): route is `/engine2/{sid}/levels` (`levels_router.py:19`); proxy forwards `/api/*` only. State: mid-fix on v2-final (it tries both paths), still unreachable in the proxied app.

### 3.3 Screens still on sample or localStorage
Not re-derived; the old 179 stand as a baseline. Element-level pass needed per screen.

### 3.4 Answer shapes (spot check at `432525a2`, not re-run at `dd157ed5`)
C08 sharpen: v5 sends `{choice}` (looks fixed). C09 CGPA and grades: not found in v5 `Flow.tsx` (open). C24 approve: `void approveProposal(...)`, `Rows.tsx:139` (open). C25 decline reason: still `something_else` (open). Others not re-checked.

## 4. Unsaved writes (20), Read at `432525a2`
0 saved, 6 partly (notebook blocks post to the server; Today approve and decline for a live proposal; Plan put-back and object for live entries; Arena mock submit; Admin course edit; Talk thread), 13 local only, 1 gone (`markNudge` has no call site). Per row: `wired/out-writes.json`. Rerun on `dd157ed5` before quoting as current.

## 5. Gaps: on an input branch, not on v2-final
- **6.4 `302fbdb9`: 25 commits not on v2-final.** No route is missing (every 6.4 operation is on v2-final), but the code is not: kg seed for UPSC and quant finance, bank v60 re-cut (T283, T284, T285), export of 132 synthetic profiles and 12 edge cases (T185), and `sources.csv` removed and restored. Tech-lead and t5m to decide; not used here.
- 1.11 and 3.14: nothing outstanding (0 commits ahead of v2-final).

## 7. Proven and Read
Proven: nothing. Read: route dump (app imported with `LLM_FAKE=1`, fastapi 0.115 and sqlalchemy in a throwaway folder), call scan (calls built outside known prefixes are missed; methods guessed per line), ticket files, git history.

## 9. Open items
- Ticket files on main all read `open` although parts are done in v2-final.
- Still-open items from the brief: compose web still builds `prototype/web` (T288) and the `PLUX_CUTOVER` default versus ARCHITECTURE 4.9 are stated as neither fact here.

## 10. Rerun
`fecalls.py`, `match.py`, `build.py` and the route dumps in the scratchpad `wired/` folder. They do not feed `raw/build-314.py`, which needs the old probe JSONs.
