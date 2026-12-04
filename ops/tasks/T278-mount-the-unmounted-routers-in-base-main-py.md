---
id: T278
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
# T278: Mount the unmounted routers in base main.py

**Source:** contract audit, branch `wbs/2.60-contract-audit-pack`, folder `ops/audits/2026-12-04-contract-audit/` (start with `WIRED-314.md`). Owner set 2026-12-05 from the suggested owner (tech-pm can change it). Frontend part: product-lead. Backend part: tech-lead or the stream owner named below. Target: `frontend/` as integrated on `wbs/3.14-integration`, backend base `wbs/6.4-unified-backend`.

Area: 12-mount-unmounted-routers. Draft ticket from the contract audit (3.14 report), not yet in ops/tasks. Label: **actual (probed)** for the 404s, **read** for the router list.

Owner (suggested, tech-pm decides): stream 6 professor (tech-lead). `prototype/api/main.py` has no glob in `ops/streams.yaml`; it is the tech lead's file in practice.

One backend change. On base `07968aa5` many router files exist (merged from their branches) but `prototype/api/main.py` never calls `include_router` or `mount_board` for them, so their routes are absent from the OpenAPI and every probe returns 404. The 3.14 screens that want them (Notebook, Today to-dos, You record and rewards, Arena studio, Board notes) cannot be wired until they are mounted.

## Evidence: 15 probes, 15 return 404

Run on the evidence tree `47d8fe7f` (3.14 + base 07968aa5, `LLM_FAKE=1`), `raw/int314-backend-newops-proof.json` key `unmounted_probes`. `paths_containing` in the same file finds no path with notebook, upload, todo, reward, studio or source; the only `record` path is `/api/admin/edit/record/{sid}`.

| Probe | Status |
|---|---|
| GET /api/students/{sid}/notebook | 404 |
| POST /api/students/{sid}/notebook | 404 |
| GET /api/students/{sid}/notebook/b1/versions | 404 |
| GET /api/students/{sid}/uploads | 404 |
| POST /api/students/{sid}/uploads/consent | 404 |
| GET /api/students/{sid}/todos | 404 |
| POST /api/students/{sid}/todos/refresh | 404 |
| GET /api/students/{sid}/rewards | 404 |
| POST /api/students/{sid}/rewards/shop/x | 404 |
| GET /api/students/{sid}/record | 404 |
| PATCH /api/students/{sid}/record | 404 |
| GET /api/students/{sid}/studio | 404 |
| GET /api/students/{sid}/studio/catalog | 404 |
| GET /api/students/{sid}/source-material | 404 |
| GET /api/students/{sid}/sources | 404 |

Absent from the 177-operation gate baseline (`raw/gate-baseline.json`, computed): no path contains notebook, rewards, todos, challenges, studio, `/api/board`, `mock/goals`, `quant-interview`, `mental-maths`, `lab/readiness`; the only `/record` path is the admin one.

`source-material` and `sources` are 404 for a different reason: `source_material.py` is not on the base at all (it exists only on `origin/wbs/6.17-source-todos-and-tools`). That is a merge, not a mount; out of scope here, note it on ticket 01.

## Routers to mount (read from `07968aa5`, grep of `include_router(` in main.py and admin.py)

| Router | File:line | Prefix | Route decorators | Flag | Needed by |
|---|---|---|---|---|---|
| notebook | `07968aa5:prototype/api/notebook.py:33` | `/api/students/{sid}/notebook` | 3 | none | 01; Notebook riff, Board 'Make me notes' and 'Save a line' |
| uploads | `07968aa5:prototype/api/uploads.py:14` | `/api/students/{sid}/notebook (uploads, consent)` | 3 | `note_uploads_enabled()` (config.py:157, env `FUNDA_NOTE_UPLOADS`, off by default) | 01; note upload |
| todos | `07968aa5:prototype/api/todos.py:18` | `/api/students/{sid}/todos` | 5 | none | 02; Today to-dos |
| rewards | `07968aa5:prototype/api/rewards.py:18` | `/api/students/{sid}/rewards` | 2 | none | 02, 05; You Marks book, Shop, Proof 'Marks earned' |
| challenges | `07968aa5:prototype/api/challenges.py:17` | `/api/students/{sid}/challenges` | 6 | none | 02 |
| studio | `07968aa5:prototype/api/studio/routes.py:44` | `/api/students/{sid}/studio` | 8 | `studio_enabled()` (config.py:148, env `FUNDA_STUDIO`) | 03; Arena studio rooms. The router has its own `lifespan=_startup` (schema): check it runs when the router is included |
| academic_record | `07968aa5:prototype/api/academic_record.py:15` | `/api/students/{sid}/record` | 3 | none | 05, 06; You Record, onboarding background |
| goal_mocks + canvas_routes | `07968aa5:prototype/api/goal_mocks.py:19-20` | `/api/students/{sid}/mock/goals` | 7 | none | 03; goal mocks |
| outside_work | `07968aa5:prototype/api/outside_work.py:29` | `/api/admin/students` | 2 | none | 08; admin |
| quant_mock.interview_router, arena_router | `07968aa5:prototype/api/quant_mock.py:27-28` | `/api/students/{sid}/mock/quant-interview, /arena/mental-maths` | 8 | none (only `quant_mock.router` is included, main.py:145) | 03; Arena rooms |
| board (`mount_board(app)`) | `07968aa5:prototype/api/board/routes.py:82` | `/api/board` | 3 | `board_runtime_enabled()` (config.py:162, env `FUNDA_BOARD_RUNTIME`) | 03, 14; Board lesson load steps. Registers through a function that `main.py` never calls |
| admin_lab | `07968aa5:prototype/api/admin_lab.py:19` | `/api/admin/lab` | 10 | none | 08; admin academic lab. No includer found by grep; its test `test_admin_lab_academic.py:18` expects `/api/admin/lab/readiness` and ten more in the OpenAPI, and none is in the 177-operation baseline |

Route decorator counts are `grep -c '^@\w*\.\(get\|post\|put\|patch\|delete\)('` on the file; some routes use other forms, so count the OpenAPI after the change instead. Already mounted and not in this list: `admin_edit`, `course_changes`, `admin_turns`, `patterns` (included by `admin.py:33-36`), `perf` (`perf.install`, main.py:199). `sharing.py:13` stays off: `sharing_enabled()` defaults to off (T178) and no screen asks for it.

## The change

- In `prototype/api/main.py`, import the modules above and add one `app.include_router(...)` per router, beside the existing ones at lines 131-152. Router lists with a flag go behind the same function the file already names (`studio_enabled()`, `note_uploads_enabled()`, `board_runtime_enabled()`), so the privacy default stays: uploads and studio stay off unless the env flag is set. Call `mount_board(app)` under `board_runtime_enabled()`.
- Routers with a `{sid}` prefix: an unknown student must give 404, not an orphan row (ticket 11 rows 3 to 5). `main.py:217` defines `_sid(sid)` (404 on an unknown student) and the existing student routes call it in the handler; the unmerged `origin/wbs/6.17-source-todos-and-tools` mounts notebook with `dependencies=[Depends(_sid)]` (its main.py:248, per ticket 01). Use that dependency when including a router, or confirm the router's own handlers check the student.
- Do not invent routes. Mount what the files define. New routes for You v1 and Board are ticket 14.

## Test (the check that catches it twice)

Add `prototype/api/tests/test_router_mounts.py`:

1. For each module in a `MOUNTED` list (the table above, minus anything behind a flag that the test turns on with `monkeypatch.setenv`), build the app, read `app.openapi()['paths']`, and assert that every `(method, path)` the module's router defines is present. A router that is imported but never included fails this.
2. Guard: scan `prototype/api/*.py` and `prototype/api/*/*.py` for module-level `APIRouter(`; assert each router is either in `MOUNTED`, included by another router, or in an explicit `NOT_MOUNTED = {'sharing': 'T178 flag'}` allowlist with a reason. A new unmounted router then fails CI, which is the failure this ticket fixes.
3. For each probe in the table above, assert the status is no longer 404 for a seeded student (2xx or a 4xx that is not 404 for a made-up id; 404 for an unknown student is the correct answer, so use the seed student S028).

## Done when

(1) the test above passes; (2) the 15 probes no longer return 404 for the seed student with the flags on; (3) `scripts/contract-check.sh` is green after the new operations are classified and `--update` is run (screen, admin or internal) (ticket 10); (4) the OpenAPI count and the new operations are written on this ticket; (5) the persistence defects of ticket 11 are not made worse (unknown student gets 404).

Who does what: frontend items go to the product lead (stream 1, `frontend/*`); backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
