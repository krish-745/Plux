---
id: T267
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
# T267: Notebook: mount the existing routers, wire the UI, add the missing writes

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 01-notebook. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 1 product-and-ui (product-lead); stream 6 professor (tech-lead).

Verified by grep on the base (5 Dec, `cfa3ccfe`, which is `99453f0d` plus the audit commits): the notebook router file exists on the base (`prototype/api/notebook.py:33`, routes `POST ''`, `GET ''`, `GET /{block_id}/versions` only; `uploads.py:14` for note uploads) because `origin/int/6.54-merge-4dec`, `origin/wbs/5.21-t167-notebook` and `origin/wbs/5.31-t167-keep-notebook` are all merged into it. It is NOT mounted: base `prototype/api/main.py` has no import of `notebook` and no `include_router` for it or for `uploads` (nor does the tip of 6.54). The mount lives on `origin/wbs/6.17-source-todos-and-tools`, which is not merged: `main.py:248` `include_router(notebook.router, dependencies=[Depends(_sid)])`, `main.py:174` uploads (behind `note_uploads_enabled()`), `main.py:141` `source_material.router` (`/items/{item_id}/teaching-sources`, `/skills/{skill_id}/passages`, new file), and `notebook.py:57` `POST /draft` (the 'Make me notes' row, not in base notebook.py). Step 1 is to mount `notebook.router` (and uploads, if wanted) in base `main.py` or merge the 6.17 hunks, with `source_material.py`; step 2 is the draft routes below; step 3 is to make `frontend/src/riffs/notebook/v1/store.ts` call them. Label: intended (frontend/ not wired yet); `prototype/web` has no notebook screen, so no reference.

## Draft contracts (copied from raw/contracts-A.md)

Label: intended (frontend/ not wired yet)

### B1. Remove a block / undo a capture (rows 139 and 172)
- Method and path: `DELETE /api/students/{sid}/notebook/{block_id}`
- Request (store.ts:80-82 `remove(id)`; DockReply.tsx:223 undo): path param only.
- Response: `{block_id, removed_at}`; 204 is also acceptable.
- Persistence: soft delete that appends a tombstone version so GET /{block_id}/versions still shows it and Forget Everything (forget.py) still wipes it. Nothing it held may be counted as proof (T167).
- Owner: stream 1 (product-lead) with T167, which today lists only "block and version routes".

Label: intended (frontend/ not wired yet)

### B2. Restore an earlier version / revert an accepted proposal (rows 143 and 145)
- Method and path: `POST /api/students/{sid}/notebook/{block_id}/restore` body `{version: int}`; for a whole-notebook restore `POST /api/students/{sid}/notebook/restore` body `{to_version: int}`
- Request (store.ts:114-130 `revert(pid)` and `restore(n)`; Version type notebook/v1/data.ts:196): `{version}` or `{to_version}`; revert of a proposal sends `{proposal_id}`.
- Response: the new block version in the shape of notebook.py `_COLUMNS` (block_id, version, kind, source_id, skill_id, author, content, created_at). A restore is itself a new version (store.ts comment at line 122).
- Persistence: append-only versions table already on the branch; restore appends, never rewrites.
- Owner: stream 1 with T167.

Label: intended (frontend/ not wired yet)

### B3. Mix notebook of 2+ courses or goals (row 147)
- Method and path: `POST /api/students/{sid}/notebook/mixes` and `GET /api/students/{sid}/notebook/mixes`, `DELETE /api/students/{sid}/notebook/mixes/{mix_id}`
- Request (store.ts:160-168 `makeMix(of: BookId[])`): `{of: string[] (course or goal ids, at least 2)}`
- Response (Book, notebook/v1/data.ts:12-21): `{id, title, kind: "mix", code: "Mix", of: string[], order: string[]}` where `order` is merged server-side in syllabus order (mixOrder, data.ts:57-62). Duplicate mix returns 409 (store says "You already have that mix").
- Persistence: a membership table only; blocks are not copied ("it shows the same blocks").
- Owner: stream 1.

Label: intended (frontend/ not wired yet)

### B4. One-page export of a notebook (row 149)
- Method and path: `GET /api/students/{sid}/notebook/export?book={book_id}&format=html|pdf`
- Request (NotebookMore.tsx:15-30, no handler yet; the row only names the surface): `book` (course, goal or mix id), `format`.
- Response: one printable page of the book's blocks in syllabus order with mastery per skill and citations (Blk fields kind, text, cite, skill; masteryOf in data.ts:46). No new student data.
- Persistence: none (rendered on request). Must exclude anything not from the student's own saved blocks and respect the egress rule (no outbound call).
- Owner: stream 1 with stream 6 if an LLM tidy-up is wanted (not recommended).

Label: intended (frontend/ not wired yet)

### B5. Notebook search (row 151)
- Method and path: `GET /api/students/{sid}/notebook/search?q=&skill=&book=&source=`
- Request (Notebook.tsx:48-56 imports `search`): `q` text plus optional `skill`, `book`, `source` filters.
- Response: `{results: [{block_id, version, kind, skill_id, book, snippet, source_id}]}` (Blk fields, notebook/v1/data.ts:68-84).
- Persistence: reads the notebook tables; plain text match is enough, no embedding needed. Not the agent's `search_notes`, which searches teaching material only.
- Owner: stream 1.

## Also

- No write route today for: notebook blocks / versions / lines. Evidence: no notebook route in prototype/api; status.json cites T167 POST /api/students/{sid}/notebook only on unmerged branch wbs/5.31-t167-keep-notebook

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Notebook shelf and blocks filed by skill in syllabus order ~ | all (no notebook route on base) | frontend/src/riffs/notebook/v1/data.ts:48 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Add a typed line (quick capture form: 'Add your own line') | Saved only to localStorage key riff-notebook-v1; lost on a new device~ | frontend/src/riffs/notebook/v1/Notebook.tsx:271 |
| intended | missing-route | new | Remove a block (Undo toast / uncapture) |  | frontend/src/riffs/notebook/v1/store.ts:80 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Receive saved item from Board/deck/mock/btw (receive) |  | frontend/src/riffs/notebook/v1/store.ts:85 |
| intended + reference | shape-gap | confirmed | Accept / Edit-then-accept / Decline a proposal | edited text on accept (approve has no body) | frontend/src/riffs/notebook/v1/store.ts:104 |
| intended | missing-route | new | Revert an accepted proposal (Undo) |  | frontend/src/riffs/notebook/v1/store.ts:114 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | History: versions n, what, who, when |  | frontend/src/riffs/notebook/v1/store.ts:8 |
| intended | missing-route | new | Restore an earlier version |  | frontend/src/riffs/notebook/v1/store.ts:124 |
| intended | missing-route | on-branch(origin/wbs/6.17-source-todos-~ | Make me notes: draft cited lines, Accept / Decline |  | frontend/src/riffs/notebook/v1/store.ts:138 |
| intended | missing-route | new | Make a mix notebook of 2+ courses/goals |  | frontend/src/riffs/notebook/v1/store.ts:160 |
| intended | missing-route | on-branch(origin/wbs/6.17-source-todos-~ | Cited source blocks, learn-this teaching sources |  | frontend/src/riffs/notebook/v1/data.ts:93 |
| intended | missing-route | new | One-page export / download for course, goal or mix | needs notebook blocks first | frontend/src/mvp/NotebookMore.tsx:19 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Student note uploads (consent, photo review) |  | frontend/src/mvp/NotebookMore.tsx:19 |
| intended | missing-route | new | Notebook search (skill/course/source filters) |  | frontend/src/riffs/notebook/v1/Notebook.tsx:53 |
| intended | missing-route | on-branch(origin/int/6.54-merge-4dec) | Share practice (opt-in submission) |  | frontend/src/mvp/NotebookMore.tsx:19 |

Unverified rows in this area (no live sample, not a finding): 2.

Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; repeat write not double counted; unknown student rejected; other student untouched); (2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; (3) the matching rows in `raw/verified-*.json` are re-judged `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

## On 3.14 + base 07968aa5

Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).

**What changed.** No backend change: `notebook` and `uploads` are still not mounted in base `main.py` (5 probes on notebook and uploads return 404). The Notebook riff (`riffs/notebook/v1`) and the mvp notebook still keep everything in localStorage; 0 frontend calls name a notebook route. 'Make me notes' and 'Save a line' on the Board (1.11) also have no call.

**Audit rows of this area on 3.14 + base.** 14 judged: still missing 14, partly served 0, served 0.

Still missing (row ids as in `raw/verified-*.json`): `A-137`, `A-138`, `A-139`, `A-140`, `A-143`, `A-144`, `A-145`, `A-146`, `A-147`, `A-148`, `A-149`, `A-150`, `A-151`, `A-152`.

**Wiring defects that apply** (ticket 13 holds the fixes): gap calls none; invoked but result not read none; defined and never invoked none; unsaved writes 2 (rows 1, 2 of section 4 in WIRED-314.md); call definitions in this area 0.

**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.
