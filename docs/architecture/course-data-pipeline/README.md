# Course-data change pipeline (prototype)

Branch `wbs/6.5-course-change-pipeline`, by the tech lead (stream 6), 2026-11-30. **This is a prototype to show the
idea and start the discussion, not a decided design.** It runs, and it has tests. The open questions are at the end.

## The problem

Today a new course, new course material or a change to course data can get in two ways. Neither is enough on its own:

| Way | What it does well | What it misses |
|---|---|---|
| **Offline**: edit `kg/<folder>/courses/*.json`, then `kg/build.py --load --reset --export-seed` | Reviewed in git; it is the seed that ships | Slow. `--reset` **throws away every admin edit** made in the running system. |
| **Runtime admin edit** (`admin_edit.py`) | Takes effect at once and re-plans students | Covers 4 kinds only: course name and credits, question text and key. It can't add a course, topic, skill, prerequisite or material, and nothing re-embeds the search vectors until a restart. |

## The idea: change sets

A **change set** is a small JSON file for one graph: a title and a list of **ops**, applied in order.

```
change set ──► checks (code) ──► preview (dry run) ──► apply ──► follow-ups: caches, notes index,
                                                          │        re-embed job, planner reload, re-plans
                                                          ▼
                                  p1_course_changes (the log) ──► revert · replay after a reload · export
```

1. **Checks.** Every op is checked by code against the database, including the earlier ops of the same set. If one op
   fails, **nothing** is written. The checks:
   - id format: an alias course id such as `CSX42`; topics and skills in `snake_case`
   - ids are never reused
   - graph isolation (a `cs` change can't touch `me`)
   - semesters 1 to 8, and credits above 0 and at most 12
   - programmes the graph actually has
   - no real-looking course codes in names
   - a prerequisite is taught in the **same or an earlier semester**, and there are **no loops**
2. **Preview.** The same code runs inside a transaction that is rolled back, so the preview shows exactly what apply
   would do:
   - what gets created
   - which search rows change, which is also how many vectors go stale
   - whether the planner reloads, and which students get re-planned
   - how material was cut and tagged
   - warnings, for example "a skill with no questions can never be proven"
3. **Apply.** One transaction, then one row in `p1_course_changes` that holds the ops and an undo list. Then the
   follow-ups run, so the change **takes effect at once**:
   - retrieval and admin caches are cleared
   - the notes word index (`p1_note_fts`) is synced
   - a `kg_reembed` job re-embeds the new and changed search rows (it uses `kb.vectors`, which until now only ran at
     start-up)
   - the planner rebuilds its catalogue from Postgres, and every student who plans a touched course is re-planned with
     the admin-edit reason
4. **Revert.** This undoes the newest change in a graph, follow-ups included.
5. **Replay.** After `build.py --load --reset`, this applies every logged change again, oldest first, and skips the
   ones already present, so runtime changes survive a reload. Material reuses its `documents` row, which a reload
   keeps.
6. **Export.** This writes the log as change-set files, so the graph owner can fold them into the course JSON. The JSON
   stays the reviewed source of truth; replay is the stop-gap until then.

`p1_course_changes` is not in `db.P1_TABLES`. A lab reset wipes student data, not the catalogue's change log.

## The ops

| Op | Fields | Notes |
|---|---|---|
| `add_course` | `id`, `name`, `semester`, `credits`, `course_type` (Core, DE, IDE), `programmes`, `ltpc`, `topics` (each with `skills`) | `programmes` empty means every programme of the graph. `ltpc` is required (the planner computes hours from it). A topic with no `skills` is mapped for you (below). A DE or IDE course also needs an elective slot (warned). |
| `add_topic` | `course_id`, `id`, `name`, `skills` | An L2 under a course |
| `add_skill` | `topic_id`, `id`, `name`, `aliases`, `requires` | An L3 leaf. Topic weights are re-balanced so they still sum to 1. |
| `rename` | `id`, `name` | A course, topic or skill |
| `set_course` | `id`, any of `credits`, `semester`, `course_type`, `programmes` | A new semester re-checks every prerequisite of the course |
| `add_requires` / `remove_requires` | `skill`, `requires` | `requires` may be a skill or a topic (a topic means all its skills) |
| `add_ref` | `parent_id`, `ref` | Reuse an existing node: a skill under a topic, or a topic under a course |
| `add_material` | `course_id`, `title`, `text` | Cleaned (emails and roll numbers), cut at headings into chunks of up to 600 words, then tagged to **that course's** skills by code: does the chunk name the skill or one of its aliases? Each chunk becomes a `kg_notes` row with `covers` edges. |

**Reuse (`ref`).** Anywhere a new skill goes, `{"ref": "<skill_id>"}` puts an existing skill under the topic; anywhere
a new topic goes, `{"ref": "<topic_id>"}` puts an existing topic under the course. The node must be in the change set's
graph or in `common`, and a topic never goes inside a topic.

## Mapping a new course's topics

A new topic sent **without `skills`** is mapped to existing skills before the change is checked (`course_map.py`). No
person approves the picks. A course with no topics is still accepted with an explicit warning that it has nothing to
teach yet.

1. The 30 skills nearest to "course name: topic name" by embedding, from the graph and `common`.
2. A topic whose best cosine is under 0.45 stops here.
3. One model call per course picks up to 5 of each topic's candidates; code keeps only listed ids with score 3.
4. The picks become `ref` entries in the change set, so the log, replay and export need no model.
5. What fits nothing is saved and reported: each `mapping` entry has `course`, `topic`, `skills`, `how` and `why`;
   unmapped topics also get a warning.

If mapping fails, the course is still saved and the topic is reported as unmapped. Without a model or embeddings, only
an exact skill name or alias links. Preview and apply get the same picks through the model door's cache (`LLM_CACHE`,
on by default). Measured on held-out courses
([results](../../../kg/eval_course_map/RESULTS.md)): about 7 in 10 links match the seed's own, under half of the seed's
links are found, and off-subject topics got a link 10 to 14% of the time against a target of 8%, mostly skills that
`common` really teaches. The 0.45 cut-off fits `text-embedding-3-large` at 768; mapping tests used another model than
the judges'.

Skill-name vectors ship in `kg/seed/skill_name_vectors.<model>.gz` (7 MB, text-embedding-3-large at 768) and a thread loads them at start, so a preview takes about 14 s, almost all of it the model call. For another EMBEDDING_MODEL the seed is missing: a warning is logged and the first mapping embeds every skill name (about 30 s). Rebuild after the graph seed changes: `python -m prototype.api.course_map export-seed`.

### Goal fit

After the ops run, every new course gets a `goal_fit` entry in the preview and apply report: which goals need the skills
its topics teach (`goal -needs-> skill`, with the number of skills and summed weight per goal). A course no goal needs adds
a warning, `CSX77 fits no goal: ...`, with one of three reasons: no skills linked, the graph has no goal needs yet (me and
econ have none), or none of its skills is needed by any goal. It is a report only: the course is saved either way.

Worked examples, which the lab loads: [`prototype/api/course_change_examples/`](../../../prototype/api/course_change_examples/).
Example 5 shows a refusal.

## How to make a change

**1. The lab page** (easiest). Start the stack (`cd prototype && docker compose up --build`) and open
`http://localhost:8001/api/admin/course-changes/lab`. Pick an example, edit it, **Preview**, then **Apply**. The log
below it has Revert, Replay and Export.

**2. The API** (scripts, the admin console later):

```
POST /api/admin/course-changes/preview      body: a change set   → what it would do (nothing written)
POST /api/admin/course-changes/apply        body: a change set   → applied, logged, follow-ups run
GET  /api/admin/course-changes              ?graph=cs            → the log, newest first
POST /api/admin/course-changes/{id}/revert                       → undo the newest change in its graph
POST /api/admin/course-changes/replay       ?graph=cs            → re-apply after a graph reload
GET  /api/admin/course-changes/export       ?graph=cs            → the log as change sets, for the graph owner
GET  /api/admin/course-changes/examples                          → the example change sets
```

A refusal is HTTP 422 with `{"detail": {"message": "Nothing was changed.", "errors": [{"op": 0, "message": "..."}]}}`.

**3. The command line** (offline, or for a batch kept in git):

```
python -m prototype.api.course_changes preview prototype/api/course_change_examples/1-new-course.json
python -m prototype.api.course_changes apply   my-change.json
python -m prototype.api.course_changes replay  --graph cs
python -m prototype.api.course_changes export  --graph cs --out kg/cs/changes
```

From the command line, follow-ups don't run. The running server picks up the change on restart.

**4. Adminer** still works for the four kinds `admin_edit.py` covers (its triggers queue them). Anything else edited in
Adminer bypasses the checks and the log. **Prefer change sets.**

## Files

| File | What |
|---|---|
| `prototype/api/course_changes.py` | Ops, checks, preview, apply, revert, replay, export, follow-ups, `kg_reembed` job, API, command line |
| `prototype/api/course_map.py` | Maps new topics onto existing skills |
| `prototype/api/tests/test_course_map.py` | `ref`, required L-T-P-C and mapping, with a fake model and embedder |
| `prototype/api/course_changes_lab.html` | The lab page |
| `prototype/api/course_change_examples/*.json` | Example change sets |
| `prototype/api/tests/test_course_changes.py` | Contract tests (need the compose `db`, like the others) |
| `prototype/api/db.py`, `admin.py` | Two lines: the table's schema, and the router mounted under `/api/admin` |

## What was tested, and what wasn't

- **Tested** (`test_course_changes.py`, 19 tests, plus the 15 `test_c1_edits.py` tests still pass):
  - every check
  - preview writes nothing
  - a new course reaches the tables, word search and the planner
  - credits and rename changes re-plan students and revert cleanly
  - material is cleaned, cut, tagged to the course's own skills and indexed
  - revert order, replay, and export
- **Tested** (`test_course_map.py`, 8 tests): refs and their revert, refused refs, required L-T-P-C, the mapper's
  filtering, unmapped topics, the no-model fallback.
- **One live run** on `gpt-5.6-luna`: a five-topic course mapped, applied and reverted. Not checked: whether the planner
  *picks* such a course for a student.
- **Replay was tested against a simulated reload** (deleting the created nodes), **not against a real
  `build.py --load-seed --reset`.** Run that once before relying on it.
- **`kg_reembed` only ran as a no-op.** Tests have no `EMBEDDING_MODEL`. The job calls `retrieve.embed_on_start()`,
  the same code the server runs at start, but no change has been re-embedded with a real model yet.
- **Planner reload measured at about 9 s** on the test database (168 courses).
- **Careful with `--export-seed`.** On a database with applied changes, `build.py --export-seed` writes them, and
  their `admin_change` documents, into `seed_data/`. Revert them or export from a clean database, until the fold
  into the JSON exists.

## What this prototype does not do yet

- **Fold into the JSON.** Export writes change sets. A script that edits `kg/<folder>/courses/*.json` from them (and
  runs `build.py` to check) is next. Until then, a `--reset` needs a **replay** straight after.
- **Delete** a course, topic or skill. Revert undoes a whole set; retiring a node is a product question (what happens
  to evidence on it?).
- **PDFs and scans.** `add_material` takes text or Markdown. Reading PDFs and OCR is the shared stage S3 of the notes
  pipeline plan, behind one reader interface. Course material at build time keeps the D002/D007 route.
- **Elective slots, goal links (`needs`), questions, aliases on existing skills, `same_as`.** These are ops to add
  once we agree the shape.
- **Model help for material.** Material tagging is code-only. A model could *propose* tags or skills for material that
  matched nothing, shown for approval, never applied on its own.
- **Several admins at once.** A module lock serialises changes; that is enough for the demo.
- **Planner reload** builds the planner's world again (a few seconds). Fine for admin edits, not for a hot path.

## Open questions for the team

1. **Is the change set the one way to change course data at runtime,** with Adminer for viewing and the four existing
   edits? (Graph owner, engine owner, tech-pm.)
2. **Who folds exported changes into the JSON, and how often?** Is it before every seed export? (Graph owner.)
3. **Should material added at runtime be marked `proposed`** until a person approves its tags? D004 has review status;
   the tables dropped it (kg/SCHEMA.md "Review and trust labels").
4. **Which ops are next:** elective slots, question add/edit (through the question bank gates, QB-02), goal links?
5. **Do admin changes need a person's name in the log** (`author`)? Handles only, never names.
