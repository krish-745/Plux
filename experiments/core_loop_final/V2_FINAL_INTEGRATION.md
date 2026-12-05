# Integrating the complete core loop into `v2-final`

How to bring the complete core loop on `wbs/5.1-research` (`experiments/core_loop_final`) into `v2-final`. Wherever
`v2-final` does the same job with other code, this guide replaces that code with the core loop's. The loop itself is
described in [README.md](README.md).

Facts about `v2-final` were read from `origin/v2-final` on 6 Dec 2026. Line numbers are approximate; check them before
editing, because that branch moves fast.

## 0. The starting point

`v2-final` already runs an **older copy of this core loop as its live learning engine**. It is the 5 Dec version
(commit f7533521: FSRS reviews, S2 Signal-Elo mastery with a confirm question, pooled LKT, learner-prior IRT, nightly
jobs, daily review check). It is mounted through `prototype/api/core_loop_runtime.py`, and
`P1_LEARNING_ENGINE=d017` turns it off.

So this work is an upgrade plus four replacements, not a fresh install.

| Job | `v2-final` today | The core loop on `wbs/5.1-research` | Phase |
| --- | --- | --- | --- |
| Next question, mastery, confirm, FSRS reviews, nightly jobs | Core loop, 5 Dec version | Same loop, newer: review questions aimed at 90% recall, so a slip no longer resets FSRS | 1 |
| Rapid guesses | `experiments/prototype_1_3/normalizer.py` (feeds the old engine only); the live core loop has none | Built in: under max(2 s, 15% of expected time) moves no model and does not count towards stuck | 1 |
| Stuck / wheel-spinning | `prototype_1_3/triggers.py` (10 tries) and an admin-only flag in `prototype/api/admin.py` | Built in: 5+ tries, 1 or fewer right in the last 4, score gain under 0.05; shown in every topic view | 1 (detect), 2 (show) |
| Behaviour summary | `prototype/api/behaviour.py` `fold`, admin page only | `CoreLoop.behaviour`: totals, per topic, repeatedly missed, pace to proof | 2 |
| Learning resources | `prototype_1_3/micro.py` `recommended()`: up to 3 per topic by role, always shown, no history | `CoreLoop.recommend`: decides when (new topic, 2 misses in 3, stuck, review slip, on request; never during a confirm) and which (institute notes first, role fit, KG weight, shorter first, dismissed and ignored ones dropped), with a shown/opened/completed/dismissed log | 2 |
| Week planning and the academics/goal split | `prototype_1_3/micro.py` `build_week`, fixed `ACADEMIC_SHARE = 0.60` | `planner/` (weekly planner, calendar, onboarding) and `goal_split/`: a per-day split, PROTECT_CPI / BALANCED / GOAL_SPRINT presets, policy flags, re-plan after answers | 3 |
| Semester planning and degree rules | `prototype_1_3/macro.py`, `verify.py`, `ordinance.py` (CP-SAT); EAA hours count against the weekly cap | `degree_rules/` and `planner/semester.py`: degree extensions, first-year repeats, withdrawal terms, EAA exempt from the cap | 4 |
| FSRS code | Top-level `engine/fsrs.py`, `review.py`, `types.py` copied into the image | Inside the folder (`fsrs/`) | 1 |

The folder is self-contained: it imports nothing from outside itself (`tests/test_self_contained.py`). Copied alone, it
passes its suite: 326 passed, 43 skipped, 0 failed. The skips are checks against originals that live elsewhere in the
research repo.

## 1. Decisions before starting

1. **Phases 1 and 2** change the learning engine that is already live. Tech-2 owns `experiments/*`. The host files
   (`prototype/api/core_loop_runtime.py`, `main.py`, the Dockerfile) are backend: the **tech lead** signs off.
2. **Phase 2** shows resources in the app, so the **product lead** and design decide where they appear.
3. **Phase 3** replaces the week planner and the 60/40 split. The **product lead** decides, and the frontend must show
   the new week.
4. **Phase 4** replaces the semester planner. Both leads decide. Until then, port the one EAA rule (section 6.1).
5. Each phase ships behind its own flag (section 9), so it can be turned off without a redeploy.

## 2. Phase 1: upgrade the live engine in place

The host's contract with the loop is small, and every part of it is unchanged in the new version:

| The host uses | Still the same |
| --- | --- |
| `CoreLoop(PgStore(conn))` | Yes. New constructor options (`catalogue=`, `prereq_fn=`) are optional. |
| `register_items`, `next_question`, `record_answer`, `states`, `loop.v` | Yes, same arguments. `record_answer` adds a `resources` key, which the host ignores until phase 2. |
| `Item(id, skill_id, family, format, n_options, difficulty, split, expected_ms)`, positional | Yes, same 8 fields in the same order. |
| `AnswerEvent(...)` fields | Yes. |
| `Decision.item_id / mode / model / p / reason` | Yes. |
| `states()` keys: `skill_id, status, answers, lapses, mastery_score, review_due_at, review_due_now, pending` | Yes. New keys `stuck` and `last_at` are added. |
| `clcore.REVIEW_CONFIRM`, `PgStore`, `nightly.run_all` | Yes. |
| `schema.sql` run by `core_loop_runtime.migrate` | Yes. The new file only adds: `ADD COLUMN IF NOT EXISTS` (`rapid_guess`, `recent`, `episode_attempts`, `stuck`) and new tables (`cl_resource_event`, `cl_week_*`). Existing rows stay valid. |

### Step 1.1. Replace the folder

Replace `experiments/core_loop_final/` on `v2-final` with the one from `wbs/5.1-research`, whole. Keep `results/` and
`sim.py` out of the image (step 1.2), not out of the repo.

### Step 1.2. Docker image

The image copies a fixed list of the loop's files. The new loop imports files that list does not have (`behavior.py`,
`stuck.py`, `summary.py`, `resources.py`, `catalogue.py`, `planning_policy.py` and the sub-folders), so **the image
would fail to start without this step.**

In `prototype/api/Dockerfile`, replace the two `core_loop_final` COPY lines and the `engine/` line (about lines 23-25)
with:

```dockerfile
COPY experiments/core_loop_final ./experiments/core_loop_final
```

In `prototype/api/Dockerfile.dockerignore`, replace the three `!experiments/core_loop_final/...` lines and the three
`!engine/...` lines with:

```
!experiments/core_loop_final/**
experiments/core_loop_final/tests/**
experiments/core_loop_final/results/**
```

Drop the `engine/` lines only if nothing else in the image imports `engine` (at the time of writing, nothing in
`prototype/api` does).

**Check:** `docker compose build api`, then `docker compose run --rm api python -c "import
experiments.core_loop_final.engine, experiments.core_loop_final.planner.weekly"` exits 0.

### Step 1.3. Reset covers the new tables

`core_loop_runtime.reset_learners` (about line 517) deletes learner rows from `cl_attempt`, `cl_carry`,
`cl_skill_state`, `cl_answer_log` and `cl_learner`. Add the new learner tables: `cl_resource_event`, `cl_week_plan`,
`cl_week_event`, `cl_week_session_event` and `cl_week_availability`.

### Step 1.4. What students will notice

- Review questions are a little easier: picked at 90% predicted recall instead of 70%, so a review checks memory
  without risking a lapse on a hard item.
- Answers faster than 2 seconds (the host passes no expected time per question) move nothing and do not count
  towards stuck.
- The config digest changes, so new log rows record new versions. Nothing to migrate.

**Check:** `prototype/api/tests/test_core_loop_runtime.py` (3 tests) and `python -m pytest -q
experiments/core_loop_final` pass inside `v2-final` against its database
(`DATABASE_URL=postgresql://funda:funda@127.0.0.1:5433/funda`; the research database used port 5434).

## 3. Phase 2: resources, stuck and behaviour in the app

### Step 2.1. Give the loop the resource catalogue

In `core_loop_runtime._loop()` (about line 98), build the loop with the catalogue:

```python
from experiments.core_loop_final.catalogue import PgCatalogue, prerequisites
loop = CoreLoop(PgStore(conn), catalogue=PgCatalogue(conn), prereq_fn=lambda s: prerequisites(conn, s))
```

`PgCatalogue` reads `kg_skill_material` (a view on `v2-final`), `kg_notes`, `kg_resources` and `kg_edges`, read
only. The columns it reads all exist on `v2-final`.

**Check first:** the loop's `skill_id` on `v2-final` is the topic (`micro`) id. The catalogue is keyed by
`kg_skill_material.skill`. Confirm they are the same ids:

```sql
SELECT count(DISTINCT skill_id) AS topics,
       count(DISTINCT skill_id) FILTER (WHERE skill_id IN (SELECT skill FROM kg_skill_material)) AS with_material
FROM cl_skill_state;
```

If `with_material` is far below `topics`, map topic ids to KG skill ids before going on.

### Step 2.2. Return resources with each question and answer

- `POST /api/students/{sid}/blocks/{topic}/next`: add `"resources": loop.recommend(sid, topic, now)`.
- `POST /api/students/{sid}/attempts/{id}/answer`: add `"resources": result["resources"]` from `record_answer`.
- The loop returns an empty list during confirm and review-confirm questions, and when the student is doing fine.
  That is by design.

### Step 2.3. Log what the student does with a resource

Add `POST /api/students/{sid}/resources/{resource_id}/event` with body `{topic, trigger, action}`, where `action` is
`opened`, `completed` or `dismissed`. It calls `loop.log_resource_action(ResourceEvent(...))` with a stable
`event_id`, so a retry is a no-op. The loop logs `shown` itself. A dismissed resource never comes back. One shown 3
times and never opened drops down the list.

### Step 2.4. Replace the old resource list

`prototype_1_3/micro.py` adds `recommended(micro, kg, profile)` to every lesson bundle (about line 167). Replace that
with the loop's answer: the frontend should show `resources` from step 2.2, not `recommended` from the plan. Then
delete the `recommended` call. If the product lead wants a reading list on every lesson anyway, call
`loop.recommend(sid, topic, now, on_request=True)` there; it ranks the same way.

### Step 2.5. Stuck and behaviour

- `GET /api/students/{sid}/learning` already returns the loop's topic views; each now carries `stuck`. Show it on the
  topic (for example, "try the prerequisite first"), and use the stuck resources from step 2.2.
- Moving a stuck student to a prerequisite automatically is off (`LoopConfig.stuck_redirect=False`). Turn it on only
  after real data shows it helps; in simulation it raised false proofs.
- Add `GET /api/students/{sid}/learning/behaviour` returning `loop.behaviour(sid, now)`, and show it beside
  `behaviour.fold` on the admin page.
- Once the loop owns proof, `prototype_1_3`'s wheel-spin trigger and the admin stuck flag duplicate it. Retire them
  or point them at the loop's `stuck` flag.

**Check:** an end-to-end test through the host routes: a new student gets a primer, two misses bring a worked-example
resource, a confirm question shows none, and a dismissed resource does not return.

## 4. Phase 3: replace the week planner and the 60/40 split

### What changes

Today `views.week` (`prototype/api/views.py`, about line 178) shows a week built by `prototype_1_3/micro.py`
`build_week`, with a fixed 60% for courses. After this phase, the week comes from `CoreLoop.plan_week`. It uses
`planner/weekly.py` and `goal_split/` for a per-day split, presets and policy flags, and it re-plans after answers
with `CoreLoop.answer_and_replan`.

### Step 3.1. Planner tables

Run the planner's schema at start-up next to the loop's, in `core_loop_runtime.migrate`:

```python
from experiments.core_loop_final.planner import store as planner_store
planner_store.migrate(conn)
```

Its tables are named `cl_p2_*`, so they do not clash with `engine2`'s `p2_*` tables (`engine2` changes
`p2_course_grade` differently).

### Step 3.2. Student facts: the one real piece of new code

The planner reads profile, semester, course grades and goal from its own tables (`cl_p2_student`,
`cl_p2_student_profile`, `cl_p2_course_grade`, `cl_p2_goal`, `cl_p2_minor*`). On `v2-final` these live in the
`students` table (`profile_json`: programme, cgpa, goal, completed courses) and `academic_record`. Write one sync
function, `sync_student(conn, sid)`, that writes them with
`planner.onboarding.Onboarding(planner.engine.Engine(conn)).save_facts(sid, at, programme=..., year=..., semester=...,
goals=[(goal_id, True)], grades=[CourseGrade(...)], grade_source="record", hours_per_week=...)`. Fields left `None`
are not touched, so a partial update is safe. The planner's `Engine` reads the knowledge graph from `kg_courses`,
`kg_edges`, `kg_goals`, `kg_programme_slots`, `kg_questions`, `kg_skill_canonical` and `kg_skills`, which all exist on
`v2-final`. Call `sync_student`:

- when onboarding finishes,
- in `POST /api/students/{sid}/profile` (`main.py`, about line 796),
- once at start-up for existing students.

`v2-final` has no minor field, so leave minor empty until the product adds one.

### Step 3.3. Calendar

The planner reads `planner/academic_calendar_2026.json`. The host uses `p1_calendar_settings.anchor_date` and
`calendar_student.py`. Pick one source of truth. The simplest is to keep the planner's file and make
`calendar_student` read the same dates.

### Step 3.4. Serve the new week

In `views.week`, call `loop.plan_week(onboarding, sid, now, event_id=..., event=...)` and map its result onto the
shape the frontend already reads, so the screens do not change in the first step:

| Host week field | From the plan |
| --- | --- |
| `blocks` (`topic`, `name`, `minutes`) | `blocks` (`skill_id`, `minutes`, `kind`, `mode`, `course_id`, `reason`, `study_date`) |
| `budget_minutes`, `minutes` | `budget_minutes`, `minutes` |
| `reviews_due` | `CoreLoop.due_reviews(sid, now)` |
| `deferred`, `no_material` | `deferred`, `no_material` |
| (new) academics/goal split | `split` (`academic_minutes`, `goal_minutes`, `applied_preset`, ...) |
| (new) presets to choose from | `scenarios` (PROTECT_CPI, BALANCED, GOAL_SPRINT) |

### Step 3.5. Re-plan after answers

The answers route calls `engine.submit_block`, which re-plans through `prototype_1_3` `buddy.process_events`. Route the
re-plan through `CoreLoop.answer_and_replan` instead, with the same `event_id` as the answer, so a retry does not
re-plan twice.

### Step 3.6. Retire the old split

Once the new week is live, `ACADEMIC_SHARE` (`micro.py` about line 310, `prototype_1_3/rules.py` about line 17) is no
longer read for the week. Remove it once the flag has been on for a full week without a rollback.

**Check:** `experiments/core_loop_final/tests/goal_split` and `tests/planner` pass inside `v2-final`. A seeded
student's week shows both course and goal blocks, and changing the preset changes the split.

## 5. Phase 4: replace semester planning and the degree rules

### 5.1. Now: port the EAA rule

`v2-final`'s `prototype_1_3/macro.py` (contact-hour cap, about line 329) and `verify.py` (about line 96) count
extra-academic activity (EAA) hours against the weekly cap. The ordinances exempt them, and so does the core loop. Add
the same condition in both places: treat a course's `weekly_workload_hrs` as 0 when its `course_type` is `"EAA"`.
Add the EAA test from `experiments/prototype_1/tests/test_backlog.py`
(`test_eaa_contact_hours_are_outside_the_weekly_cap`).

### 5.2. Then: switch the semester planner

`degree_rules/` (with `planner/semester.py`) is a newer and larger rule set than `prototype_1_3/macro.py`. It covers
approved degree extensions, first-year repeats, withdrawal terms and the EAA exemption. Switching means the
`prototype_1_3` orchestrator (`Buddy`) asks `planner.semester.semester_plan(onboarding, sid, at)` for the term plan
instead of `macro.solve`. The
`prototype_1_3` planner is the app's backbone, so do this as its own task: same inputs, compare the two planners'
plans for every seeded student, and switch behind a flag only when the differences are understood and approved.

**Check:** for every seeded student, the new semester plan passes `degree_rules.verify.verify_plan`, and every
difference from the old plan is listed and signed off.

## 6. Tests to run at each phase

| Phase | Tests |
| --- | --- |
| All | `python -m pytest -q experiments/core_loop_final` (self-contained suite) and `prototype/api/tests` |
| 1 | `prototype/api/tests/test_core_loop_runtime.py` |
| 2 | The end-to-end resource test in step 2.5; egress tests unchanged, since the loop never fetches a resource link |
| 3 | Planner and goal-split suites; a week snapshot test for one seeded student |
| 4 | The EAA test; the plan comparison in 5.2 |

Run `scripts/anonymity-check.sh` before any submission push.

## 7. Done when

- [ ] Phase 1: the image builds, the new loop is live, and the 3 runtime tests and the folder suite pass on `v2-final`.
- [ ] Phase 2: resources come with questions and answers, resource actions are logged, the old `recommended` list is
      gone, and stuck and behaviour are visible.
- [ ] Phase 3: the week comes from `plan_week` with the academics/goal split, re-plans after answers, and
      `ACADEMIC_SHARE` is retired.
- [ ] Phase 4: the EAA rule is ported now; the semester planner is switched after the plan comparison is signed off.

## 8. Risks

| Risk | What to do |
| --- | --- |
| Topic ids may not equal KG skill ids | The SQL check in step 2.1, before showing resources |
| Some KG resource links do not teach their skill (e.g. a physics example for diagonalization, release notes as a Flutter primer) | Raise with stream 4 (tech-1); a title filter is a stop-gap |
| `requires` edge direction (`src` needs `dst`) is inferred | Stream 4 to confirm before turning on `stuck_redirect` |
| No expected time per question | Rapid guesses use the 2 s floor only; add expected times per format later |
| Profile in two places during phase 3 | `sync_student` on every profile change; the host's tables stay the source of truth |
| Two calendars | Step 3.3 |
| `kg_resources` has `nc` (non-commercial) and `attribution` columns the catalogue does not read | Show `attribution` with external resources; check that `nc` resources may be shown |
| Copies drift from originals in the research repo | `tests/test_copies_in_sync.py` fails on drift there; on `v2-final` the folder is the only copy |

## 9. Flags and rollback

| Flag | Off means |
| --- | --- |
| `P1_LEARNING_ENGINE=d017` (exists) | The core loop is off; the old ladder answers |
| `P1_RESOURCES=old` (new, phase 2) | Lessons show `micro.recommended` again; the loop still logs nothing it did not show |
| `P1_WEEK_PLANNER=p1_3` (new, phase 3) | `views.week` uses `micro.build_week` and the 60/40 split again |
| `P1_SEMESTER_PLANNER=p1_3` (new, phase 4) | `Buddy` uses `macro.solve` again |

Every schema change is additive (new columns with defaults, new `cl_*` and `cl_p2_*` tables), so turning a flag off
needs no migration.
