---
id: T269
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
# T269: Arena, studio rooms and board: room list, report card save, Plux quiet/catch

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 03-arena-studio-board-rooms. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 5 algorithms (tech-2); stream 1 product-and-ui (product-lead); stream 6 professor (tech-lead).

Arena rooms are built locally in `frontend/src/mvp/arena.ts`. Studio submit and ghost run are in `prototype/api/studio/routes.py` on the base (`origin/int/6.54-merge-4dec` and `wbs/5.39-t173-studio-marking` are merged) but base `main.py` does not mount `studio_router` (mounted behind `config.studio_enabled()` at `origin/wbs/6.17-source-todos-and-tools` main.py:168, not merged). The Board command runtime (`wbs/5.36-t170-board-runtime`, `prototype/api/board/`) is merged; its row 'Generated lesson states' is not a missing route on the base files. Drift: `POST /api/students/{sid}/board-tap` (main.py:684, `{skill, item, correct}`) is a graded Board tap, not the quiet/catch route, so row 135 stays open. Interview/role-play rooms need `plux/turn` session state (rows below). Label: intended (frontend/ not wired yet).

## Draft contracts (copied from raw/contracts-A.md)

Label: intended (frontend/ not wired yet)

### C1. Arena home: rooms by goal (row 154)
- Method and path: `GET /api/students/{sid}/arena/rooms`
- Request: none (arena.ts:25-60 builds ROOMS locally).
- Response (Room, arena.ts:12-23, plus arena.results at arena.ts:195-199): `{rooms: [{id, kind: "interview"|"practice"|..., role: {glyph, icon, kind, title, who}, brief, chips: string[], offer: "first"|"also"|"ask", mins: int, as?: [string, string]}], results: [{id, room, title, when, state: "done"|"split", agreed, level?}], oa: {title, window, daysTo, mins, questions}}`
- Persistence: rooms derived from the student's goal and the quant/GATE mock availability (goal_graphs.plan_scope mock flags); `results` read from the arena result log (see C2).
- Owner: stream 5 (tech-2), per spec/no-route-yet.tsv; needs a phase L ticket (T173 covers marking, not the room list).

Label: intended (frontend/ not wired yet)

### C2. Save a report card and redo (row 167)
- Method and path: `POST /api/students/{sid}/arena/results` (save) and `POST /api/students/{sid}/arena/rooms/{room_id}/restart` (redo)
- Request (StudioRooms.tsx:112-128, `onSave`, `onRedo`): save `{room_id, title, state, agreed, level?, criteria?: [...]}`; restart `{}`.
- Response: the saved `ArenaResult` (arena.ts:195-199 shape) with server-set `id` and `when`.
- Persistence: arena_results table per student; also the destination for the Notebook save button ("Save to notebook" posts to the existing notebook route). A result is practice, not proof (R-127 solo rate reads the tries log only).
- Owner: stream 1 with stream 5; depends on T173 open-work marking for the criteria.

Label: intended (frontend/ not wired yet)

### D1. Plux gets quieter / Catch it (row 135)
- Method and path: `POST /api/students/{sid}/plux/quiet` body `{level: "quiet"|"normal"}` and `POST /api/students/{sid}/plux/catch` body `{turn_id, what: string}`
- Request (LearnBoard.tsx:40-52 area; the row names line 46, but no handler sits there, so these fields are inferred and low confidence): `level` and a correction note tied to a turn.
- Response: `{ok: true, level}`; catch returns the memory row written (memory.py types: learning).
- Persistence: a learning-type memory (memory.py:19 `learning`: "feedback on how the Professor teaches") may be enough with no new route: reuse `POST /api/students/{sid}/memory`. Check that before building a route.
- Owner: stream 6 (tech-lead). Suggest no new route; map to memory.
- Drift check (5 Dec, base cfa3ccfe): `POST /api/students/{sid}/board-tap` (main.py:684) does not serve this. It records a graded tap on a Board `ask` beat (`{skill, item, correct}` -> `{recorded, score_before, score_after, proven}`), not a quiet level or a correction. This contract stands.

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Save a board line / side-question answer to Notebook | Side-answer save has ASIDE route but that is thread-only. | frontend/src/base/LearnBoard.tsx:1235 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Save scene to Notebook at lesson end |  | frontend/src/base/LearnBoard.tsx:2071 |
| intended | missing-route | on-branch(origin/wbs/5.36-t170-board-ru~ | Generated lesson states (named loading steps, repair, verif~ |  | frontend/src/base/LearnBoard.tsx:1485 |
| intended | missing-route | new | Plux gets quieter / Catch it correction |  | frontend/src/base/LearnBoard.tsx:46 |
| intended | missing-route | new | Arena home: rooms by goal, offer first/also/ask, minutes, p~ | Room.{kind, role, brief, chips, offer, mins}; arena.results[] | frontend/src/mvp/arena.ts:29 |
| intended + reference | shape-gap | confirmed | Answer mock questions, flag, submit | flagged[] (no field) | frontend/src/mvp/ArenaScreen.tsx:266 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Save mock mistake to Notebook |  | frontend/src/mvp/ArenaScreen.tsx:342 |
| intended | missing-route | planned(product-lead/T173) | Format report: criteria, redline, replay, next rep, level, ~ |  | frontend/src/mvp/arena.ts:168 |
| intended | missing-route | on-branch(origin/wbs/6.17-source-todos-~ | Teaching sources + figure holds per graded item, Learn this |  | frontend/src/mvp/ArenaScreen.tsx:8 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Studio game M21: 80-in-8 sprint, ghost, result line | addResult()/collect() mutate local proxy only. | frontend/src/mvp/StudioRooms.tsx:213 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Studio sheet M16 (numbers + 'where it comes from' text), ca~ | typed values, why text, answer text, ink choice | frontend/src/mvp/StudioRooms.tsx:465 |
| intended | missing-route | new | Redo / save report card |  | frontend/src/mvp/StudioRooms.tsx:119 |
| intended | missing-route | new | Undo a capture ('filed under X') | Capture itself (dock.ts captureText -> notebook) has no write route. | frontend/src/mvp/DockReply.tsx:223 |

Drift since the pin (5 Dec, base `cfa3ccfe`):

- row `frontend/src/base/LearnBoard.tsx:46`: Plux gets quieter / Catch it correction. checked 5 Dec against base cfa3ccfe: NOT served by POST /api/students/{sid}/board-tap. That route (main.py:684) takes {skill: str<=200, item: str<=200, correct: bool}, 404s an unknown skill, and returns {recorded: false} for a wrong tap or {recorded: true, score_before, score_after, proven} for a correct one (a light board_practice signal, never lowers mastery). It is a graded tap on a Board 'ask' beat, not a Plux quiet level or a 'Catch it' correction. Remaining gap: unchanged (quiet level and correction have no route; frontend 58ff392e calls neither).

Unverified rows in this area (no live sample, not a finding): 15.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** Arena now calls `GET /mock` and `POST /mock/answers`; rapid-fire is defined and never called. `studio` is unmounted (probes 404), board routes register through `mount_board(app)`, which `main.py` never calls. Board work from 1.11 (Catch it, load steps, four new checked kinds) has no route or an unmounted one: see ticket 14 and ticket 12.

**Audit rows of this area on 3.14 + base.** 13 judged: still missing 13, partly served 0, served 0.

Still missing (row ids as in `raw/verified-*.json`): `A-129`, `A-130`, `A-133`, `A-135`, `A-154`, `A-157`, `A-162`, `A-164`, `A-165`, `A-166`, `A-167`, `A-172`, `A-196`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls C34; invoked but result not read none; defined and never invoked C36, C37; unsaved writes 3 (rows 12, 13, 14 of section 4 in WIRED-314.md); call definitions in this area 4.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
