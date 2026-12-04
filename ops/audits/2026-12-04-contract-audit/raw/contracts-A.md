# Draft contracts for 'new' missing-route items (first half of screens: admin to plan-trail)

Source rows: raw/verified-A.json (status = new, 15 items). Paths are the proposals of this audit; none exist on any of ~300 branches (union route scan of prototype/api and app, 5 Dec) or in ops/tasks. Request fields come from the UI handler named in each item; response fields from the sample-data TS type named. Stream owners from ops/streams.yaml (1 product-and-ui/product-lead, 2 truth/tech-pm, 3 sources-and-catalogue/tech-3, 4 graph-and-retrieval/tech-1, 5 algorithms/tech-2, 6 professor/tech-lead, 7 runtime-and-platform/tech-3). Owner suggestions are mine; the PM decides.

Note on notebook saves: `POST /api/students/{sid}/notebook` already exists on origin/int/6.54-merge-4dec (notebook.py:52, body kind, source_id, skill_id, author, content; plus GET list and GET /{block_id}/versions). The contracts below only add what that branch lacks.

## A. Plan: schedule and plan edits (screen `map`)

### A1. Move a clashing session (row 73)
- Method and path: `POST /api/students/{sid}/plan/sessions/{session_id}/move`
- Request (Week.tsx:70-73, clash object Day.clash in data.ts:90): `{to: {day: string (ISO date), at: string ("11:00")}, reason?: "clash"}`
- Response (Day/Sess types, data.ts:89-90): the change card used by other plan edits plus `{version, entry_id}` so the existing `POST /plan-log/{version}/put-back` can serve the Undo action (Week.tsx:72 passes an Undo).
- Persistence: a plan-log row with kind `move_session` and inverse payload; plan/week must then return the session on the new day. Needs a day/at field on plan/week blocks first (see shape-gap row 72).
- Owner: stream 5 (tech-2), UI in stream 1.

### A2. Probe sprint: predict, then answer 3 checks (row 82)
- Method and path: `POST /api/students/{sid}/goals/{goal_id}/probe` (start, returns the 3 checks and the pass band) and `POST /api/students/{sid}/goals/{goal_id}/probe/answers`
- Request (Sheets.tsx:272-290): start `{}`; answers `{answers: [{skill_id, pred: 1|2|3 (how sure), ans: int}]}`
- Response (PROBE in data.ts:175-181): start `{goal, why, band, skills: [{id, t, q, opts[]}]}` (the correct option `a` stays server-side); answers `{right: int, of: 3, passed: bool, band, per_skill: [{id, right, pred}]}`
- Persistence: probe attempt per student per goal, counted as practice not proof; result feeds the interest-vs-evidence rule (T196 IVE-01..06). Confidence is stored like Answer.confidence (main.py:463).
- Owner: stream 5 (tech-2); T196 defines the rule set but no route.

### A3. Add a skipped skill back (row 89)
- Method and path: `POST /api/students/{sid}/plan/add-back` and `DELETE /api/students/{sid}/plan/add-back/{skill_id}` (for the Undo at Degree.tsx:199)
- Request (Degree.tsx:192-202, SKIPS in data.ts:222): `{skill_id: string, minutes?: int}`
- Response: `{skill_id, added: true, minutes, day, version}` (UI shows "On Thursday, 20 min"), plus the change card.
- Persistence: plan-log row kind `add_back` with inverse; the planner must keep the skill out of the next re-plan skip list while the row stands.
- Owner: stream 5 (tech-2).

### A4. Student-side "new course lands" (row 93)
- Method and path: `GET /api/students/{sid}/course-changes`
- Request: none (Sheets.tsx:22-34 imports COURSE_ADDED from data.ts:~210).
- Response (COURSE_ADDED, data.ts): `{code, t (title), term, when, by: "The institute", mapped: bool, moved: string[]}` as a list of changes affecting this student's plan.
- Persistence: derived from the admin course-changes records (`/api/admin/course-changes`) joined to the student's plan versions; read only, no new table needed.
- Owner: stream 3 (tech-3) for the course-change pipeline, student view in stream 5.

## B. Notebook: remove, restore, mix, export, search (screens `notebook`, `dock`)

### B1. Remove a block / undo a capture (rows 139 and 172)
- Method and path: `DELETE /api/students/{sid}/notebook/{block_id}`
- Request (store.ts:80-82 `remove(id)`; DockReply.tsx:223 undo): path param only.
- Response: `{block_id, removed_at}`; 204 is also acceptable.
- Persistence: soft delete that appends a tombstone version so GET /{block_id}/versions still shows it and Forget Everything (forget.py) still wipes it. Nothing it held may be counted as proof (T167).
- Owner: stream 1 (product-lead) with T167, which today lists only "block and version routes".

### B2. Restore an earlier version / revert an accepted proposal (rows 143 and 145)
- Method and path: `POST /api/students/{sid}/notebook/{block_id}/restore` body `{version: int}`; for a whole-notebook restore `POST /api/students/{sid}/notebook/restore` body `{to_version: int}`
- Request (store.ts:114-130 `revert(pid)` and `restore(n)`; Version type notebook/v1/data.ts:196): `{version}` or `{to_version}`; revert of a proposal sends `{proposal_id}`.
- Response: the new block version in the shape of notebook.py `_COLUMNS` (block_id, version, kind, source_id, skill_id, author, content, created_at). A restore is itself a new version (store.ts comment at line 122).
- Persistence: append-only versions table already on the branch; restore appends, never rewrites.
- Owner: stream 1 with T167.

### B3. Mix notebook of 2+ courses or goals (row 147)
- Method and path: `POST /api/students/{sid}/notebook/mixes` and `GET /api/students/{sid}/notebook/mixes`, `DELETE /api/students/{sid}/notebook/mixes/{mix_id}`
- Request (store.ts:160-168 `makeMix(of: BookId[])`): `{of: string[] (course or goal ids, at least 2)}`
- Response (Book, notebook/v1/data.ts:12-21): `{id, title, kind: "mix", code: "Mix", of: string[], order: string[]}` where `order` is merged server-side in syllabus order (mixOrder, data.ts:57-62). Duplicate mix returns 409 (store says "You already have that mix").
- Persistence: a membership table only; blocks are not copied ("it shows the same blocks").
- Owner: stream 1.

### B4. One-page export of a notebook (row 149)
- Method and path: `GET /api/students/{sid}/notebook/export?book={book_id}&format=html|pdf`
- Request (NotebookMore.tsx:15-30, no handler yet; the row only names the surface): `book` (course, goal or mix id), `format`.
- Response: one printable page of the book's blocks in syllabus order with mastery per skill and citations (Blk fields kind, text, cite, skill; masteryOf in data.ts:46). No new student data.
- Persistence: none (rendered on request). Must exclude anything not from the student's own saved blocks and respect the egress rule (no outbound call).
- Owner: stream 1 with stream 6 if an LLM tidy-up is wanted (not recommended).

### B5. Notebook search (row 151)
- Method and path: `GET /api/students/{sid}/notebook/search?q=&skill=&book=&source=`
- Request (Notebook.tsx:48-56 imports `search`): `q` text plus optional `skill`, `book`, `source` filters.
- Response: `{results: [{block_id, version, kind, skill_id, book, snippet, source_id}]}` (Blk fields, notebook/v1/data.ts:68-84).
- Persistence: reads the notebook tables; plain text match is enough, no embedding needed. Not the agent's `search_notes`, which searches teaching material only.
- Owner: stream 1.

## C. Arena (screens `arena`, `arena-studio-room`)

### C1. Arena home: rooms by goal (row 154)
- Method and path: `GET /api/students/{sid}/arena/rooms`
- Request: none (arena.ts:25-60 builds ROOMS locally).
- Response (Room, arena.ts:12-23, plus arena.results at arena.ts:195-199): `{rooms: [{id, kind: "interview"|"practice"|..., role: {glyph, icon, kind, title, who}, brief, chips: string[], offer: "first"|"also"|"ask", mins: int, as?: [string, string]}], results: [{id, room, title, when, state: "done"|"split", agreed, level?}], oa: {title, window, daysTo, mins, questions}}`
- Persistence: rooms derived from the student's goal and the quant/GATE mock availability (goal_graphs.plan_scope mock flags); `results` read from the arena result log (see C2).
- Owner: stream 5 (tech-2), per spec/no-route-yet.tsv; needs a phase L ticket (T173 covers marking, not the room list).

### C2. Save a report card and redo (row 167)
- Method and path: `POST /api/students/{sid}/arena/results` (save) and `POST /api/students/{sid}/arena/rooms/{room_id}/restart` (redo)
- Request (StudioRooms.tsx:112-128, `onSave`, `onRedo`): save `{room_id, title, state, agreed, level?, criteria?: [...]}`; restart `{}`.
- Response: the saved `ArenaResult` (arena.ts:195-199 shape) with server-set `id` and `when`.
- Persistence: arena_results table per student; also the destination for the Notebook save button ("Save to notebook" posts to the existing notebook route). A result is practice, not proof (R-127 solo rate reads the tries log only).
- Owner: stream 1 with stream 5; depends on T173 open-work marking for the criteria.

## D. Board

### D1. Plux gets quieter / Catch it (row 135)
- Method and path: `POST /api/students/{sid}/plux/quiet` body `{level: "quiet"|"normal"}` and `POST /api/students/{sid}/plux/catch` body `{turn_id, what: string}`
- Request (LearnBoard.tsx:40-52 area; the row names line 46, but no handler sits there, so these fields are inferred and low confidence): `level` and a correction note tied to a turn.
- Response: `{ok: true, level}`; catch returns the memory row written (memory.py types: learning).
- Persistence: a learning-type memory (memory.py:19 `learning`: "feedback on how the Professor teaches") may be enough with no new route: reuse `POST /api/students/{sid}/memory`. Check that before building a route.
- Owner: stream 6 (tech-lead). Suggest no new route; map to memory.
- Drift check (5 Dec, base cfa3ccfe): `POST /api/students/{sid}/board-tap` (main.py:684) does not serve this. It records a graded tap on a Board `ask` beat (`{skill, item, correct}` -> `{recorded, score_before, score_after, proven}`), not a quiet level or a correction. This contract stands.

## E. Admin (screen `admin`)

### E1. Review queue verdicts (row 192)
- Method and path: `POST /api/admin/review/{queue}/{item_id}` where queue is `eval-cases`
- Request (AdminParts.tsx:486-497 `decide(q.id, 'added' | 'dismissed')`): `{decision: "added"|"dismissed", reviewer?: string, note?: string}`
- Response: `{item_id, decision, decided_at}`.
- Persistence: a verdict table with reviewer and date; today reviews run on the file-based page of T196/T208 (jsonl under evals/labels), so a route is only needed if the admin screen must write live.
- Owner: stream 2 (tech-pm).

## Not drafted (not new)
Rows that look new but are on a branch or planned are listed in verified-A.json with status on-branch(...) or planned(...): notebook save/list/versions, uploads, sharing, studio submit, ghost run, board sessions (origin/int/6.54-merge-4dec); notebook draft, teaching-sources, passages (origin/wbs/6.17-source-todos-and-tools); stt and tts (T176, tech-3, held by E14); sources API (T222).
