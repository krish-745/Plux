# Course-data change pipeline (prototype)

Branch `wbs/6.5-course-change-pipeline`, by the tech lead (stream 6), 2026-11-30. **This is a prototype to show the
idea and start the discussion, not a decided design.** It runs, and it has tests. The open questions are at the end.

## The problem

Today a new course, new course material or a change to course data can get in two ways. Neither is enough on its own:

| Way | What it does well | What it misses |
|---|---|---|
| **Offline**: edit `kg/<folder>/courses/*.json`, then `kg/build.py --load --reset --export-seed` | Reviewed in git; it is the seed that ships | Slow. `--reset` **throws away every admin edit** made in the running system. |
| **Runtime admin edit** (`admin_edit.py`) | Takes effect at once and re-plans students | Covers 4 kinds only: course name and credits, question text and key. It can't add a course, topic, skill, prerequisite or material, and nothing re-embeds the search vectors until a restart. |

## The admin flows

| The admin wants to | What happens |
|---|---|
| **Add a new course** | Write the change set (`add_course` with its topics and skills), or paste the syllabus and let the model **draft** it. An idea the graph already has is reused with `{"ref": id}`, not copied. Checks, preview, apply. The planner reloads, and every student of its programmes who hasn't reached its semester is re-planned, so the course shows up in their plans. Its rows are embedded by a background job. |
| **Edit a course** | `rename`, `set_course` (credits, type, programmes), `add_topic`, `add_skill`, `add_ref`, `add_requires` / `remove_requires`. Students who plan it, or who completed or registered it, are re-planned. |
| **Move a course to another semester** | `set_course` with `semester`. Prerequisites are re-checked **both ways**: what the course needs must be taught by then, and every course that needs it (a skill or a whole topic of it) must come later. Then the same re-plan. |
| **Remove a course or mark it unavailable** | `remove_course` removes it; `set_available` hides it while keeping a snapshot for restore. Students registered in it for the current semester keep their existing course and plan. Other affected students are re-planned. Preview and apply list those kept students under `planner.kept_registered` and the re-plan targets under `planner.students_to_replan`; revert restores the course and re-plans the others. |

## What came from where

This merges two plans. The live part is this prototype. The rules come from tech-1's knowledge-graph pipeline
(`pipeline/`, `kg/SCHEMA.md`) and live-upload draft.

| Piece | From |
|---|---|
| Change sets, checks, preview, apply, the log, revert, replay, export, follow-ups (caches, notes index, re-embed, planner reload, re-plans) | This prototype |
| Tree sizes: 20 to 30 skills for a 3-credit course, 28 to 42 for 4 or more, 12 to 20 lab-heavy, 3 to 8 per topic (warnings here) | tech-1, `pipeline/TREES.md` (D018) |
| Reuse a skill taught again (`ref`), so it's proven once | tech-1, `kg/SCHEMA.md` |
| Twin-skill warning: a new skill named like an existing one | tech-1's live-upload tests: twin skills are the main source of wrong tags |
| Drafting a course from its syllabus with the model | tech-1's offline `TREES.md` step, made live: one call through the model door, and the draft is only a change set |
| Material from files (PDF, slides, scans): read, cut, tag, dedupe | tech-1's live upload, `kb/src/kb/ingest` on `wbs/4.1-knowledge-graphs` (56b5a69, `docs/architecture/live-ingest.md`). `add_material` here stays the plain-text path until the two branches meet. |

**The hand-off to the live upload** (read from 56b5a69):
- **Vectors first.** The upload finds a file's course by comparing it with skill vectors. A course added here has
  none until the `kg_reembed` job has run. So, for a new course: apply the change set, let the job finish, then
  upload its material. A test here checks that the job embeds exactly the new or changed rows.
- **Its in-memory skill map.** `kb.ingest.locate` keeps the skill-to-course map in memory until the **number** of
  skill vectors changes. An `add_ref`, a rename or a semester move doesn't change that number. `after_change` here
  clears it when the upload runs in the same process. A key that also changes with `part_of` edges would cover a
  separate worker process. (Graph owner.)
- **The other way round.** An upload doesn't touch the app's caches or the notes word index (`p1_note_fts`). Whoever
  wires the upload screen should run the same follow-ups as here (caches and notes index, no planner reload) after
  `worker.run_pending`.
- **Two ways to the model.** The upload calls LiteLLM directly (`kb.ingest.model`, its own cache table). The draft here
  goes through the app's model door (daily cap, tracing, fake mode). Both are allowed by PS section 5. One door would
  keep the cost cap whole. (Tech lead.)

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

A lab reset undoes course changes, clears the change log, and restores the seed catalogue and student plans.
After an offline graph reload, use **Replay** to restore changes from the runtime log.

If a course change reloads the planner during a professor reply, the reply finishes on the catalogue it
started with. The API adds `course_data_changed: true` to the reply or final stream event. The next turn
in the same thread reads the updated catalogue.

## The ops

| Op | Fields | Notes |
|---|---|---|
| `add_course` | `id`, `name`, `semester`, `credits`, `course_type` (Core, DE, IDE), `programmes`, `ltpc`, `topics` (each with `skills`) | `programmes` empty means every programme of the graph. `ltpc` is required (the planner computes hours from it). A topic with no `skills` is mapped for you (below). A DE or IDE course also needs an elective slot (warned). |
| `add_topic` | `course_id`, `id`, `name`, `skills` | An L2 under a course |
| `add_skill` | `topic_id`, `id`, `name`, `aliases`, `requires` | An L3 leaf. Topic weights are re-balanced so they still sum to 1. Warned if it looks like an existing skill. |
| `add_ref` | `parent_id`, `ref` (or legacy `topic_id`, `skill`) | Reuse an existing skill under a topic or topic under a course (`part_of`), not copied. Inside `add_course` or `add_topic`, use `{"ref": "id"}` in `topics` or `skills`. |
| `rename` | `id`, `name` | A course, topic or skill |
| `set_course` | `id`, any of `credits`, `semester`, `course_type`, `programmes` | A new semester re-checks prerequisites both ways, topic-level ones included |
| `remove_course` | `id` | Removes the course node and its planner row; students registered for it in the current semester keep their course and plan, while other affected students are re-planned. Revert restores the catalogue links and planner data. |
| `set_available` | `id`, `available` | Hides or restores a course while preserving its catalogue snapshot; current-semester registrants keep their course and plan, and other affected students are re-planned. |
| `add_requires` / `remove_requires` | `skill`, `requires` | `requires` may be a skill or a topic (a topic means all its skills) |
| `add_material` | `course_id`, `title`, `text` | Cleaned (emails and roll numbers), cut at headings into chunks of up to 600 words, then tagged to **that course's** skills by code: does the chunk name the skill or one of its aliases? Each chunk becomes a `kg_notes` row with `covers` edges. |

**Reuse (`ref`).** Anywhere a new skill goes, `{"ref": "<skill_id>"}` puts an existing skill under the topic; anywhere
a new topic goes, `{"ref": "<topic_id>"}` puts an existing topic under the course. The node must be in the change set's
graph or in `common`, and a topic never goes inside a topic.

## Mapping a new course's topics

A new topic sent **without `skills`** is mapped to existing skills before the change is checked (`course_map.py`).
Linked skills are applied automatically; a topic that fits nothing is saved in `p1_unmapped_topics` with its reason and
`review_state=pending`. The lab can mark it reviewed, and replay preserves both the reason and review state; reverting
the originating change removes the unmapped row. A course with no topics is still accepted with an explicit warning
that it has nothing to teach yet.

1. The 30 skills nearest to "course name: topic name" by embedding, from the graph and `common`.
2. A topic whose best cosine is under 0.45 stops here.
3. The mapper sends the shortlisted topics together through the model gateway. It retries missing topic answers
   once. Code keeps up to five listed skills per topic at score 3 or higher.
4. The picks become `ref` entries in the change set, so the log, replay and export need no model.
5. What fits nothing is saved and reported: each `mapping` entry has `course`, `topic`, `skills`, `how` and `why`;
   unmapped topics also get a warning. The lab says “not linked to any skill yet” and escapes the reason.

If mapping fails, the course is still saved and the topic is reported as unmapped. Without a model or embeddings, only
an exact skill name or alias links. Preview and apply get the same picks through the model door's cache (`LLM_CACHE`,
on by default). Measured on held-out courses
([results](../../../kg/eval_course_map/RESULTS.md)): about 7 in 10 links match the seed's own, under half of the seed's
links are found, and off-subject topics got a link 10 to 14% of the time against a target of 8%, mostly skills that
`common` really teaches. The 0.45 cut-off fits `text-embedding-3-large` at 768; mapping tests used another model than
the judges'.

Skill-name vectors ship in `seed_data/part_vectors/<model>/skill_name_vectors.<model>.gz` (7 MB, text-embedding-3-large at 768) and a thread loads them at start, so a preview takes about 14 s, almost all of it the model call. For another EMBEDDING_MODEL the seed is missing: a warning is logged and the first mapping embeds every skill name (about 30 s). To rebuild after the graph seed changes, configure `LLM_MODEL` and `EMBEDDING_MODEL` for the existing model gateway, then run `python -m prototype.api.course_map export-seed`.

### Goal fit

After the ops run, every new course gets a `goal_fit` entry in the preview and apply report: which goals need the skills
its topics teach (`goal -needs-> skill`, with the number of skills and summed weight per goal). A course no goal needs adds
a warning, `CSX77 fits no goal: ...`, with one of three reasons: no skills linked, the graph has no goal needs yet (me and
econ have none), or none of its skills is needed by any goal. It is a report only: the course is saved either way.

Worked examples, which the lab loads: [`prototype/api/course_change_examples/`](../../../prototype/api/course_change_examples/).
Example 1 is a new course that copies three skills the graph already has: its preview warns about each one. Example
7 is the same idea done right, with `ref`. Example 5 shows a refusal. Example 6 moves a course to another semester.

### Drafting a new course from its syllabus

`POST /api/admin/course-changes/draft` takes the course's details and its syllabus text. It makes one model call
(through the model door, so through LiteLLM, with its cache). The model gets:
- tech-1's tree rules
- the syllabus, cleaned of emails and roll numbers, and marked as data
- up to 600 skills a student has met by that semester, those sharing words with the syllabus first, so it can `ref` or
  `require` them

The answer becomes an `add_course` change set, which is previewed with the same checks as a hand-written one. It is
**never applied**: the admin reads the preview (sizes, twins, prerequisites), edits the change set if needed, and
applies it. With no `LLM_MODEL` the route answers 503 and the admin writes the change set by hand.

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
POST /api/admin/course-changes/draft       body: details + syllabus → a drafted change set and its preview (never applied)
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
Adminer bypasses the course-change checks and log. Use a change set to add or remove a course or mark it unavailable.
Use the admin retirement control to remove a question from use. Direct row inserts and deletes can leave the graph or
assessment records incomplete and have no change to replay or revert.

## Files

| File | What |
|---|---|
| `prototype/api/course_changes.py` | Ops, checks, preview, apply, revert, replay, export, follow-ups, `kg_reembed` job, API, command line |
| `prototype/api/course_map.py` | Maps new topics onto existing skills |
| `prototype/api/tests/test_course_map.py` | `ref`, required L-T-P-C and mapping, with a fake model and embedder |
| `prototype/api/course_changes_lab.html` | The lab page |
| `prototype/api/course_change_examples/*.json` | Example change sets |
| `prototype/api/tests/test_course_changes.py` | Contract tests (need the compose `db`, like the others) |
| `prototype/api/tests/test_course_lifecycle.py` | Same-thread catalogue reload, untouched course rows, reset, and in-flight reply flag |
| `prototype/api/db.py`, `admin.py` | Two lines: the table's schema, and the router mounted under `/api/admin` |

## What was tested, and what wasn't

- **Tested** (`test_course_changes.py`, plus the `test_c1_edits.py` tests still pass):
  - every check, including a semester move stopped only by a topic-level prerequisite (CSX12 can't move to 5)
  - preview writes nothing
  - **Adobe's check:** a new course reaches the tables, word search and the planner, and **shows up in the re-planned
    students' plans**; revert takes it out of the plans again
  - a semester move re-plans the students who plan the course, and no new plan has it before its new semester
  - `ref` reuses a skill without copying it, topic weights still sum to 1, and revert restores the old weights
  - the twin warning fires on example 1 and not on example 7
  - the draft route, with a stubbed model: the model sees the syllabus and reusable skills, the draft is previewed
    with tech-1's size warnings, and nothing is written; with no model it answers 503
  - **re-embedding**, with a fake embedder: after a change, exactly the rows the preview called stale are embedded
  - credits and rename changes re-plan students and revert cleanly
  - material is cleaned, cut, tagged to the course's own skills and indexed
  - revert order, replay, and export
- **The draft was tested with a stubbed model only.** The prompt hasn't been tried on a real syllabus yet: run a few
  and compare with the course's tree in `kg/`.
- **Mapper tests** (`test_course_map.py`) cover refs and their revert, refused refs, required L-T-P-C, mapping filters,
  unmapped topics and the no-model fallback.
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
- **PDFs and scans.** `add_material` takes text or Markdown, and tags by word match. Files go through tech-1's live
  upload once it lands (AI reading, AI tags checked by code, off-topic and duplicate checks). Course material at build
  time keeps the D002/D007 route.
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
6. **Twin skills** (tech-1's open question 1): link or merge existing twins with `same_as`? This prototype only stops
   new ones. (Tech lead.)
7. **`build.py --export-seed` guard.** Should it refuse while `p1_course_changes` has applied rows, so runtime
   changes never slip into the seed unreviewed? It's a two-line change in `kg/build.py`. (Graph owner.)
8. **Marking runtime nodes.** tech-1's upload marks its notes `origin = 'upload'`, so a reset drops them and export
   skips them. Change sets can't do the same for skills (skills have no origin, `005_external.sql`) or for edits to
   seed courses. The log is the record instead. Is that enough, or do we want a column for it? (Graph owner.)
