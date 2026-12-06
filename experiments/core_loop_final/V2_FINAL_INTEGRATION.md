# Making the final core loop the one learning engine on `v2-final`

For the tech lead, who will do the integration. Written by tech-2 (stream 5).

**The decision.** The core loop in `experiments/core_loop_final/` on `wbs/5.1-research` becomes the learning engine on
`v2-final`, copied as it is. Wherever `v2-final` does the same job with other code, that code is switched off and then
removed. We do not merge the two loops or keep the best parts of each.

Facts about `v2-final` come from `origin/v2-final` at `7c268df4`, read on 6 Dec 2026. Line numbers are approximate
because that branch moves fast, so check them before you edit. Facts about the loop come from `wbs/5.1-research` at
`a06f1ad0` or later.

What the loop does and why: [README.md](README.md). Question picking (IRT only): [IRT_REPORT.md](IRT_REPORT.md).
Reviews (FSRS-7): [FSRS7_REPORT.md](FSRS7_REPORT.md).

---

## 1. What `v2-final` runs today

`v2-final` runs **five pieces of code that each decide something about learning**. Only one of them is our loop, and it
is an old copy.

| # | Code on `v2-final` | What it decides | Live? |
| --- | --- | --- | --- |
| A | `experiments/core_loop_final/` (copy of commit f7533521, 5 Dec), mounted by `prototype/api/core_loop_runtime.py` | Next question, mastery (S2 plus a confirm question), FSRS-6 reviews, nightly jobs. The old copy uses LKT first, then switches to IRT | Mounted. Its routes work, but **no web page calls them** (section 1.1) |
| B | World/KT engine: `prototype/api/engine.py` + `experiments/prototype_1_3/` (`kt_engine.py`, `daily_review.py`, `buddy.py`, `micro.py`, `macro.py`, `normalizer.py`, `triggers.py`) | Mastery from block answers, the daily review ladder, the week plan, the 60/40 split, the semester plan, wheel-spin and resource lists | Yes. **It takes every practice answer from the web app** |
| C | `prototype/api/engine2/`: rapid-fire `loop_router.py` (own picker), `belief.py` (3PL), `mastery.py`, `picker.py`, `shadow.py`, `router.py` (`/engine2/...`) | A second ability model, proof rule and question picker | Partly. Rapid fire and fit band are live. The shadow writer runs only with `ENGINE2_SHADOW=1`. `/engine2/{sid}/next` is mounted but nothing calls it |
| D | Top-level `engine/` (`fsrs.py`, `review.py`, `types.py`, `diagnose.py`, `next_step.py`, ...) | FSRS-6 and a review ladder | Only `fsrs.py`, `review.py` and `types.py`, copied into the image as imports of the old A |
| E | `prototype/api/diagnostic.py` `next_item` | Placement questions in onboarding and rapid fire | Yes |

These are dead in the app (nothing imports them): `experiments/deterministic_engine/`, `experiments/prototype-v1/engine/`
(data only), the `app/qgen/pool.py` picker, and `experiments/core_loop_final/router.py` (not mounted on `v2-final`).

### 1.1 The gap that matters most

The practise page (`prototype/web/app/s/[sid]/practise/[topic]/page.tsx`, about lines 252, 359 and 393) calls
`GET students/{sid}/blocks/{topic}` and `POST students/{sid}/blocks/{topic}/answers`. These are `block()` and `submit()`
in `prototype/api/main.py` (about lines 492 and 543). `submit()` grades the answers, writes `events_v2.record_answer`,
calls `w.submit_block` (engine B) and, if the flag is on, the engine2 shadow (C).

**It never calls the core loop.** The core loop learns only through `POST /api/students/{sid}/attempts/{id}/answer`
(`core_loop_runtime.answer`, about line 452). A grep of `prototype/web` finds no call to `/attempts`, `/learning` or
`/blocks/{topic}/next`. So on `v2-final` today:

- B picks practice questions and judges mastery on every topic the core loop has never seen, which is every topic,
  because the web app never sends it an answer.
- The core loop's overlay (`core_loop_runtime.overlay`) is written correctly, but it has nothing to overlay.

Copying the new folder over does not fix this. Step 4 does.

---

## 2. What changes: one engine for each job

| Job | Owner after integration | What goes |
| --- | --- | --- |
| Pick the next practice, confirm and review question | Core loop: `next_question` (IRT for every question, with calibrated item difficulty) | B's block question choice, C's `picker.py` and rapid-fire picker, the qgen picker |
| Decide mastery ("demonstrated proficiency", not "completed") | Core loop: B1PL (Bayesian 1PL on the picker's IRT scale) with two levels, Proven and Advanced proven, plus a fresh, unaided confirm question | B's `kt_engine` proof rule, C's `mastery.py` and `belief.py` |
| Reviews and forgetting | Core loop: FSRS-7, aiming at 90% recall, plus a two-strike check before a topic is marked lapsed | B's `daily_review.py` ladder and `review_log`, D's `engine/fsrs.py` and `review.py` |
| Rapid guesses | Core loop: `behavior.py` | `prototype_1_3/normalizer.py` |
| Stuck (wheel-spinning) | Core loop: `stuck.py` | `prototype_1_3/triggers.py` wheel-spin, the admin-only stuck flag in `admin.py` |
| Resources (when and which) | Core loop: `resources.py` + `catalogue.py` | `micro.py` `recommended()` |
| Week plan and the academics/goal split | Core loop: `planner/weekly.py` + `goal_split/` via `CoreLoop.plan_week` | `micro.py` `build_week`, `ACADEMIC_SHARE = 0.60` |
| Exam revision plan | Core loop: `revision.py` via `CoreLoop.revision_plan_for` | Nothing (new) |
| Semester plan and degree rules | Core loop: `degree_rules/` + `planner/semester.py` | `prototype_1_3/macro.py`, `verify.py`, `ordinance.py` |
| Nightly item calibration and FSRS refit | Core loop: `nightly.run_all` / `run_if_due` | Nothing else does this |
| Placement in onboarding | Stays with E for now (section 7, decision 3) | Nothing yet |

The host keeps everything that is not a learning decision, including `prototype_1_3`'s `outcomes.py` (planning refusals), `coverage.py` (what the catalogue cannot offer), `academic_rules.py` and `divergence.py` (goal versus evidence offers). `orchestrator.py` (`Buddy`) stays as the plumbing that runs an event end to end, but after steps 4 to 8 every learning and planning decision it makes comes from the loop. Also kept: auth, students and profile, the KG, grading
(`grading.grade`), the `events_v2` audit log, the `behaviour` event log, calendars, chat and the admin pages.

---

## 3. What the new folder has that the `v2-final` copy lacks

17 commits since f7533521. The ones that change behaviour:

| Area | Old copy on `v2-final` | Folder on `wbs/5.1-research` |
| --- | --- | --- |
| Question picking | Pooled LKT for the first answers, a switch rule, then IRT | **IRT for every question.** No LKT, no switch, no gate. Tuned starting settings from DBE-KT22. Calibration anchors the whole bank. Evidence: [IRT_REPORT.md](IRT_REPORT.md) |
| Reviews | FSRS-6 from top-level `engine/`, reviews picked at 70% | **FSRS-7** inside the folder (`fsrs7.py`, `fsrs/`), fed same-day answers, reviews picked at 90% recall, two-strike lapse. Evidence: [FSRS7_REPORT.md](FSRS7_REPORT.md) |
| Mastery | S2 Signal-Elo, bar 0.75, one level | **B1PL** (`mastery_b1pl.py`), two levels: Proven (bar 0.80) and Advanced proven (bar 0.90 on hard questions + 2 hard unaided + 1 timed). Reads lessons opened before answering, answer changes and timed sets as well. Evidence: `experiments/mastery_bench/results/SUMMARY.md` |
| Rapid guesses | None | `behavior.py`: under max(2 s, 15% of expected time) moves no model |
| Stuck | None | `stuck.py`: 5 or more tries, 1 or fewer right in the last 4, score gain under 0.05 |
| Resources | None | `resources.py`, `catalogue.py` (reads `kg_skill_material`, `kg_notes`, `kg_resources`, `kg_edges`) |
| Planning | None | `planner/`, `goal_split/`, `degree_rules/`, `planning_policy.py` |
| Exams | None | `revision.py`, `CoreLoop.save_exam_timetable`, `exam_timetable`, `revision_plan_for` |
| Nightly | `run_all` | `run_all`, plus `run_if_due` with a marker row, and `scheduler.py` (started from `router.py` only) |
| Behaviour summary | None | `summary.py`, `CoreLoop.behaviour` |
| Self-contained | Imports top-level `engine/` | Imports nothing outside itself (`tests/test_self_contained.py`) |

**Things the host uses that no longer exist** (the host breaks without step 3):

- `loop.v.lkt_version`, `loop.v.gate_version` and `loop.v.irt_allowed`. `Versions` now has only `items`, `item_version`,
  `fsrs_weights` and `fsrs_version`.
- `experiments/core_loop_final/data/lkt_weights.json` is deleted, and the Dockerfile copies it by name.
- The old copy's `engine/` imports. The image no longer needs `engine/fsrs.py`, `review.py` or `types.py`.

**Everything else the host calls is unchanged:** `CoreLoop(PgStore(conn))`, `register_items`, `next_question`,
`record_answer` (still returns `certified`; adds `resources`), `states` (same keys; adds `stuck` and `last_at`),
`Item(...)` with the same 8 positional fields, `AnswerEvent(...)`, `Decision`, `clcore.REVIEW_CONFIRM`, `PgStore` and
`nightly.run_all`.

---

## 4. The steps

### Map: every part of the core loop, and the step that brings it in

The folder comes across whole in step 1, so all of this code is on `v2-final` after step 1. The table shows the step
where each part starts being used by the app.

| Part of the core loop | File(s) | Live from |
| --- | --- | --- |
| IRT question picking (practice, confirm, review, review confirm) | `core.py`, `models.py`, `items.py` | Step 4 |
| Nightly item difficulty calibration and FSRS-7 refit | `nightly.py`, `items.py`, `fsrs7.py`, `fsrs/` | Step 3 |
| Mastery from how the student answers: B1PL (right or wrong, hints and their kind, retries, reveals, lessons opened before answering, answer changes, time, difficulty, repeated misses, forgetting), two levels (Proven; Advanced proven), plus the unaided confirm question. S2 stays selectable with `mastery_engine="s2"` | `mastery_b1pl.py`, `mastery.py`, `core.py` | Step 4, with every signal passed (step 4.1) |
| Reviews and forgetting (FSRS-7, 90% recall, two-strike lapse) | `reviews.py`, `fsrs7.py` | Step 4 |
| Student behaviour: rapid guesses | `behavior.py` | Step 4 (needs `active_ms`, and expected times from step 3.5) |
| Student behaviour: summary (totals, per topic, repeatedly missed, pace to proof) | `summary.py`, `CoreLoop.behaviour` | Step 6.6 |
| Stuck (wheel-spinning) | `stuck.py` | Step 6.5 |
| Resource recommender: when and which, with the shown, opened, completed and dismissed log | `resources.py`, `catalogue.py` | Step 6 |
| Which topic next (due reviews first, prerequisites, a stuck topic set aside) | `CoreLoop.next_skill` | Step 4.2 |
| Week plan and the academics/goal split | `planner/`, `goal_split/`, `planning_policy.py` | Step 7 |
| Exam timetable and revision plan | `revision.py` | Step 8.1 |
| Semester plan and degree rules | `degree_rules/`, `planner/semester.py` | Step 8.2 |
| All settings, tuned values and `ENGINE_VERSION` (one place; log rows record the version) | `config.py` | Step 1 |
| Offline tools, not part of the app | `sim.py`, `rapid_check.py`, `fsrs7_tune.py`, `router.py` (reference only) | Not mounted |

Do them in order. Steps 1 to 4 make the loop the live engine. Steps 5 to 8 move the other jobs across and delete the
old code. Each step has a check, so do not start the next step until it passes.

### Step 1. Replace the folder, whole

```bash
git checkout v2-final
git rm -r -q experiments/core_loop_final
git checkout origin/wbs/5.1-research -- experiments/core_loop_final
git rm -q --cached -r experiments/core_loop_final/results   # optional: study outputs, not needed on v2-final
```

Do not edit any file inside the folder on `v2-final`. If something needs to change, tech-2 changes it on
`wbs/5.1-research` and you copy the folder again. That is what "as it is" means, and it keeps one copy of the truth.

**Check:**

```bash
DATABASE_URL=postgresql://funda:funda@127.0.0.1:5433/funda python -m pytest -q experiments/core_loop_final
```

On `wbs/5.1-research` this gives 447 passed and 2 skipped. The skips need the simulated learner from
`experiments/prototype_2`, which `v2-final` may not have. Without `DATABASE_URL` the Postgres tests skip, so set it.

### Step 2. Docker image

The image copies the loop's files by name, so it will not start with the new folder.

`prototype/api/Dockerfile` (about lines 23 to 25): replace the two `core_loop_final` COPY lines and the `engine/` COPY
line with:

```dockerfile
COPY experiments/core_loop_final ./experiments/core_loop_final
```

`prototype/api/Dockerfile.dockerignore` (about lines 7 to 12): replace the `!experiments/core_loop_final/...` lines and
the three `!engine/...` lines with:

```
!experiments/core_loop_final/**
experiments/core_loop_final/tests/**
experiments/core_loop_final/results/**
experiments/core_loop_final/**/__pycache__/**
```

The planner needs its JSON files (`planner/academic_calendar_2026.json`, `ide_permissions.json`, `minor_*.json`) and
both `schema.sql` files. The whole-folder COPY keeps them.

**Check:**

```bash
docker compose build api
docker compose run --rm api python -c "import experiments.core_loop_final.engine, experiments.core_loop_final.planner.weekly, experiments.core_loop_final.revision"
```

### Step 3. Fix the adapter (`prototype/api/core_loop_runtime.py`)

1. **Admin status** (`status()`, about lines 328 and 329). Replace the versions dict with:

   ```python
   versions={"items": loop.v.item_version, "fsrs": loop.v.fsrs_version}
   ```

   Then remove `lkt`, `gate` and `irt_allowed` from wherever the admin page shows them (`main.py`, about line 1699, and
   the admin web page).

2. **Migrate** (`migrate()`, about line 92). The loop's `schema.sql` is safe to run on the old tables: it only adds
   columns and tables, and it drops `NOT NULL` from the old LKT columns (`p_lkt`, `x_lkt`, `lkt_version`,
   `gate_version` in `cl_answer_log`) so new rows can leave them empty. The first run after the swap seeds FSRS-7
   weights as a new `cl_fsrs_params` version. Old FSRS-6 versions stay in the table but are not read. Also run the
   planner schema here (needed from step 7):

   ```python
   from experiments.core_loop_final.planner import store as planner_store
   planner_store.migrate(conn)
   ```

   Its tables are named `cl_p2_*`, so they do not clash with engine2's `p2_*`.

3. **Reset** (`reset_learners`, about line 517). Add the new learner tables to the list: `cl_resource_event`,
   `cl_week_plan`, `cl_week_event`, `cl_week_session_event`, `cl_week_availability`, `cl_exam` and
   `cl_revision_target`. Once step 7 is live, add the learner rows in `cl_p2_*` too.

4. **Nightly.** Keep the host job (`core_loop_nightly`, queued daily at 02:00, with the advisory lock). Two changes:
   - Call `nightly.run_if_due(PgStore(conn))` in place of `run_all`, on an autocommit connection. It takes its own
     lock and writes a marker row, so a retry or a second worker the same night does nothing. Drop the host's
     `pg_advisory_xact_lock` around it, since the two locks would overlap.
   - Queue the job at `LoopConfig.nightly_hour` (03:00 in `nightly_tz`) instead of 02:00. The marker labels each run
     by the night it belongs to, counted from that hour, so a 02:00 run gets labelled with the night before.
   - Set `CORE_LOOP_AUTO_NIGHTLY=0` in the API environment. The loop's own `scheduler.py` only starts from `router.py`,
     which `v2-final` does not mount, but the variable makes sure there is only ever one nightly runner.

5. **Expected time per question.** `bank_items` (about line 140) builds each `Item` with `expected_ms`. If it passes
   `None`, the rapid-guess rule uses the 2-second floor only and the mastery rule ignores time. Pass the authored time
   where the KG has one. Section 8 covers learning it from answers.

**Check:** `prototype/api/tests/test_core_loop_runtime.py` passes, `GET /api/admin/...status` shows no error, and a
second nightly run on the same date returns "already ran".

### Step 4. Send every practice answer through the core loop

This is the step that makes the loop the engine. It is backend plus frontend, so do it with the frontend owner.

**Recommended: the practise page uses the loop's routes.** These routes already exist on `v2-final` and are tested:

| Page action | Route | Adapter function |
| --- | --- | --- |
| Open a topic | `GET /api/students/{sid}/learning` | `learning` |
| Ask for the next question | `POST /api/students/{sid}/blocks/{topic}/next` | `next_question` |
| Ask for a hint | `POST /api/students/{sid}/attempts/{id}/hint` | `attempt_hint` |
| Answer | `POST /api/students/{sid}/attempts/{id}/answer` | `answer` |

The loop picks **one question at a time**, because each answer changes the next pick and the confirm question has to
come after practice. A block of fixed questions cannot do that. `answer()` already re-plans through `w.submit_block`
with the minutes only, so the week plan keeps its pacing data while proof comes from the loop.

On the page, swap the block fetch for a loop: `next` → show → `hint` (optional) → `answer` → show the result →
`next`, until the reply says there is nothing left or the block's minutes are used. The reply carries `mode`
(practice, confirm, review, review_confirm), so the page can say "one check question to confirm this topic".

**Fallback, if the page cannot change in time: feed block answers into the loop on the server.** In `submit()`
(`main.py`, about line 543), after grading, for each answer call `loop.record_answer(AnswerEvent(...))` with
`item_id = f"{topic}::{qid}"` (the id `bank_items` gives), mode `practice`, `hints_before_first`, and `active_ms` from
the seconds. Skip answers that were shown or held, as `answer()` does. In `block()` (about line 492), order the
questions with `loop.next_question` instead of B's choice. This is worse: the loop cannot react between questions,
and confirm questions never happen inside a block, so nothing reaches "proven" unless the confirm goes through the
`/next` route. Use it only as a bridge.

### Step 4.1. Pass every signal the mastery rule reads

The PS asks that mastery come from how the student answers, not only whether the answer was right. The loop reads all
of that from `AnswerEvent`, but the `v2-final` adapter fills it only partly. `answer()` (about line 452) always sends
`attempts=1`, `revealed=False`, no `hint_kinds`, and no final answer after a retry. As a result, the mastery rule never
sees retries, reveals, or whether a hint was a nudge or a worked step. Fix it:

| `AnswerEvent` field | Fill it from |
| --- | --- |
| `hints_before_first` | The hint count stored on `cl_attempt` (already done) |
| `hint_kinds` | The kind of each hint shown, `"nudge"` (first hint) or `"step"` (second, worked step). Store the kinds on `cl_attempt` in `attempt_hint` (about line 422), not only the count |
| `attempts`, `final_correct` | Let the page retry after a wrong first try, and record the first and final results |
| `revealed` | `True` when the student asked to see the answer. Today `answer()` skips a shown answer entirely, so the loop never learns the student gave up. Record it with `first_correct=False`, `revealed=True` instead |
| `active_ms` | The seconds the page sends (already done). The page should count time on the question only, not idle time |
| `answer_changed` | `True` when the student changed the chosen option before submitting |
| `timed` | `True` for answers inside a timed test, mock or mixed (interleaved) set. Advanced proven needs one hard timed pass |
| `resources_before` | Leave it out. The loop counts lessons the student opened or completed on the topic since their last answer, from `/resources/events`. So log every lesson open through that route. A solution the student reveals is `revealed`, not a resource |

**Two levels.** `/state` and every answer reply carry `level`: `null` (not proven), `"proven"` or `"advanced"`,
plus `advanced_at` and `advanced_score`. Proven: the mastery bar 0.80 on a typical question of the topic, 2 clean
answers on 2 families, then a fresh unaided confirm. Advanced proven: bar 0.90 on the topic's hardest third of
questions, 2 different hard questions right unaided, and 1 of them answered timed. Show both on the You page in place
of `engine2/levels.py` (Beginner, Intermediate, Advanced): Proven replaces Intermediate, Advanced proven replaces
Advanced. Code and long answers (`format` in `LoopConfig.long_formats`) get a softer retry discount and no time
signal, so register questions with their real format.

**Check:** a test that sends one answer with a step hint, a retry and a reveal through the HTTP routes, and finds each
in `cl_answer_log`.

### Step 4.2. Let the loop choose the next topic in a session

When a block's topic is proven or nothing is left to ask, ask `loop.next_skill(sid, ordered_skills, prerequisites,
now)` which topic comes next. `ordered_skills` is the week plan's order. The loop puts due reviews first, skips topics
whose prerequisites are not ready, and sets a stuck topic aside for later that day.

### Step 4.3. Turn off the old engine's proof

**Then turn off B's proof.** `overlay()` already makes the loop's verdict win on every topic the loop has seen. Once
all answers reach the loop, it has seen every topic that was practised. Topics that B proved before the switch are
carried (`cl_carry`) until the loop sees clear evidence against them, so no student loses a proven topic on the day
of the switch.

**Check:** an end-to-end test through the HTTP routes for a new student: answers move `mastery_score`, a confirm
question appears, a right unaided confirm makes the topic proven, a review becomes due on the FSRS date, and
`/learning` shows the same state the dashboard shows.

### Step 5. Remove the old engines

Remove them only after step 4 has run for a few days with no rollback. Every removal has the flag in section 6 until
then.

| Remove | How | Notes |
| --- | --- | --- |
| B's proof rule in `kt_engine` | Make `submit_block` record minutes and pacing only; drop its mastery update | Keep B's planner role until steps 7 and 8 replace it |
| B's `daily_review.py` ladder and `review_log` writes | Reviews due come from `CoreLoop.due_reviews` (`views.py`, about lines 172 to 175, already reads the loop) | Keep `review_log` read-only for history |
| C: `engine2/router.py` (`/engine2/...`), `shadow.py`, `engine.py` writer, `picker.py`, `mastery.py`, `belief.py`, `ENGINE2_SHADOW` | Unmount and delete | `pg_graph.py` (about line 25) and `admin.py` (about line 961) import a constant only: move it first |
| C: rapid fire (`loop_router.py`) picker and its `diagnostic_quiz` evidence to B | Rapid fire asks `loop.next_question` and sends each answer to `loop.record_answer` (mode `practice`) | Keep the fit band (R-022): it is a planning view, not a learning decision |
| D: top-level `engine/` | Already out of the image after step 2. Delete `fsrs.py`, `review.py`, `types.py`, `diagnose.py`, `next_step.py`, `personal.py`, `cards.py` once `evals/` and `experiments/` stop importing them | Their importers are all offline evals; check with `grep -rn "from engine\|import engine"` |
| B's belief-update variants `prototype_1_3/kt_variants.py` (imported by `prototype/api/engine.py`, about line 25) | Delete with B's proof rule | |
| The "has the student forgotten?" checks in `prototype_1_3/diagnostic.py`: the lapse check (`engine.py`, about line 24, as `calibration_check`) and the restart check after `RESTART_DAYS` idle (`onboarding.py`, about lines 641 to 680) | Delete. FSRS-7 reviews and the review-confirm question decide forgetting | Placement in onboarding stays for now (section 7, decision 3) |
| `prototype_1_3/normalizer.py`, the wheel-spin trigger in `triggers.py`, the admin stuck flag | Delete; the loop's `stuck` flag replaces them (step 6) | |
| Dead code: `experiments/deterministic_engine/`, `experiments/prototype-v1/engine/`, `app/qgen/pool.py` picker | Delete | Not in the image, so this is housekeeping |
| `P1_LEARNING_ENGINE=d017` fallback | Delete the flag and the old path in `core_loop_runtime` (about lines 20, 85 and 347) | Last of all, after a week with the loop live |

**Check:** `prototype/api/tests` passes, and `grep -rn "kt_engine\|engine2\|daily_review" prototype/api` lists only the
planner files that steps 7 and 8 replace.

### Step 6. Resources, stuck and behaviour

1. Build the loop with the catalogue in `core_loop_runtime._loop()` (about line 99):

   ```python
   from experiments.core_loop_final.catalogue import PgCatalogue, prerequisites
   loop = CoreLoop(PgStore(conn), catalogue=PgCatalogue(conn), prereq_fn=lambda s: prerequisites(conn, s))
   ```

   **First check the ids match.** The loop's `skill_id` on `v2-final` is the topic id, and the catalogue is keyed by
   `kg_skill_material.skill`:

   ```sql
   SELECT count(DISTINCT skill_id) AS topics,
          count(DISTINCT skill_id) FILTER (WHERE skill_id IN (SELECT skill FROM kg_skill_material)) AS with_material
   FROM cl_item WHERE active;
   ```

   If `with_material` is far below `topics`, map topic ids to KG skill ids before you go on.

2. Return `"resources": loop.recommend(sid, topic, now)` from `/blocks/{topic}/next`, and `result["resources"]` from
   `/attempts/{id}/answer`. The list is empty during confirm questions and when the student is doing fine. That is
   deliberate.
3. Add `POST /api/students/{sid}/resources/{resource_id}/event` (`{topic, trigger, action}`; action is `opened`,
   `completed` or `dismissed`) calling `loop.log_resource_action(ResourceEvent(...))` with a stable `event_id`. The
   loop logs `shown` itself.
4. Replace `micro.py` `recommended()` (about line 167) with the loop's list. If the product lead wants a reading list
   on every lesson, call `loop.recommend(sid, topic, now, on_request=True)`.
5. Show `stuck` from `/learning` on the topic. Leave `LoopConfig.stuck_redirect` off; in simulation it raised false
   proofs.
6. Add `GET /api/students/{sid}/learning/behaviour` returning `loop.behaviour(sid, now)` for the admin page.

The product lead and design decide where resources and the stuck message appear.

**Check:** a new student gets a primer, two misses bring a worked example, a confirm question shows none, and a
dismissed resource does not come back.

### Step 7. Week plan and the academics/goal split

1. **Student facts.** The planner reads its own `cl_p2_*` tables. On `v2-final` the facts live in `students.profile_json`
   and `academic_record`. Write one function, `sync_student(conn, sid)`, that calls
   `planner.onboarding.Onboarding(planner.engine.Engine(conn)).save_facts(sid, at, programme=..., year=...,
   semester=..., goals=[(goal_id, True)], grades=[CourseGrade(...)], grade_source="record", hours_per_week=...)`.
   Fields left as `None` are not touched. Call it when onboarding finishes, in `POST /api/students/{sid}/profile`
   (`main.py`, about line 796), and once at start-up for existing students. This is the only real new code in the
   integration.
2. **Calendar.** Pick one source. The simplest is the planner's `planner/academic_calendar_2026.json`, with the host's
   `calendar_student.py` reading the same dates.
3. **Serve the week.** In `views.week` (about line 178), call `loop.plan_week(onboarding, sid, now, event_id=...,
   event=...)` and map it to the shape the page reads:

   | Host field | From the plan |
   | --- | --- |
   | `blocks` (`topic`, `name`, `minutes`) | `blocks` (`skill_id`, `minutes`, `kind`, `mode`, `course_id`, `reason`, `study_date`) |
   | `budget_minutes`, `minutes` | same names |
   | `reviews_due` | `CoreLoop.due_reviews(sid, now)` |
   | `deferred`, `no_material` | same names |
   | new: the split | `split` (`academic_minutes`, `goal_minutes`, `applied_preset`, ...) |
   | new: presets | `scenarios` (PROTECT_CPI, BALANCED, GOAL_SPRINT) |

4. **Re-plan after answers** with `CoreLoop.answer_and_replan(onboarding, answer, ...)` and the answer's `event_id`,
   so a retry does not re-plan twice. Then `answer()` no longer needs `w.submit_block`.
5. Remove `micro.py` `build_week` and `ACADEMIC_SHARE` (`micro.py`, about line 310; `prototype_1_3/rules.py`, about
   line 17) after a full week with no rollback.

The product lead decides on the split presets, and the frontend shows the new week.

**Check:** `experiments/core_loop_final/tests/planner` and `tests/goal_split` pass, and a seeded student's week shows
course and goal blocks. Changing the preset must change the split.

### Step 8. Exams, semester plan and degree rules

1. **Exam revision (new).** Add three host routes that wrap the loop:

   | Route | Calls |
   | --- | --- |
   | `PUT /api/students/{sid}/exams` | `loop.save_exam_timetable(sid, exams, target_grade, now)` |
   | `GET /api/students/{sid}/exams` | `loop.exam_timetable(sid)` |
   | `POST /api/students/{sid}/revision-plan` | `loop.revision_plan_for(sid, now, topics_fn, availability=...)` |

   `router.py` in the folder has working versions of all three (`/{learner_id}/exams`, `/{learner_id}/revision-plan`)
   to copy the request and response shapes from.
2. **Semester plan.** `degree_rules/` with `planner/semester.py` replaces `prototype_1_3/macro.py`, `verify.py` and
   `ordinance.py`. It also covers degree extensions, first-year repeats, withdrawal terms and the EAA exemption from
   the weekly cap. B's orchestrator (`Buddy`) asks `planner.semester.semester_plan(onboarding, sid, at)` instead of
   `macro.solve`. Because B is the app's backbone, run both planners for every seeded student first, list every
   difference, and switch only when both leads have signed the list off. After that, delete `macro.py`, `verify.py`
   and `ordinance.py`.
3. **Until then**, port the EAA rule into `macro.py` (the contact-hour cap, about line 329) and `verify.py` (about line
   96): treat `weekly_workload_hrs` as 0 when `course_type == "EAA"`.

**Check:** every seeded student's new semester plan passes `degree_rules.verify.verify_plan`, and the difference list
is signed off.

---

## 5. Tests

| When | Run |
| --- | --- |
| Every step | `DATABASE_URL=... python -m pytest -q experiments/core_loop_final` and `python -m pytest -q prototype/api/tests` |
| Step 3 | `prototype/api/tests/test_core_loop_runtime.py` |
| Step 4 | The new end-to-end test through the HTTP routes (step 4 check) |
| Step 5 | `prototype/api/tests` with engine2 and the d017 path gone |
| Step 6 | The resource end-to-end test (step 6 check). The egress test stays unchanged, because the loop never fetches a link |
| Step 7 | `tests/planner`, `tests/goal_split`, a week snapshot test for one seeded student |
| Step 8 | The EAA test (`test_eaa_contact_hours_are_outside_the_weekly_cap` in `experiments/prototype_1/tests/test_backlog.py`), the plan comparison |
| Before any submission push | `scripts/anonymity-check.sh` |

## 6. Flags and rollback

Every schema change is additive (new columns with defaults, new `cl_*` and `cl_p2_*` tables, `NOT NULL` dropped), so
turning a flag off needs no migration.

| Flag | Off means | Delete the flag after |
| --- | --- | --- |
| `P1_LEARNING_ENGINE=d017` (exists) | Loop off, B answers | Step 5, a week after step 4 |
| `P1_PRACTISE=blocks` (new, step 4) | Practise page uses the block routes and B again | Step 5 |
| `P1_RESOURCES=old` (new, step 6) | Lessons show `micro.recommended` again | A week after step 6 |
| `P1_WEEK_PLANNER=p1_3` (new, step 7) | `views.week` uses `build_week` and the 60/40 split | A week after step 7 |
| `P1_SEMESTER_PLANNER=p1_3` (new, step 8) | `Buddy` uses `macro.solve` | A week after step 8 |

## 7. Decisions needed before starting

1. **Sign-off.** Steps 1 to 5 change the live learning engine and backend files, so the tech lead signs off. Steps 6
   and 7 change what students see, so the product lead signs off too. Step 8 needs both leads.
2. **Step 4: route or bridge.** I recommend the page uses the loop's routes (one question at a time). The bridge is
   faster but never asks a confirm question inside a block. It needs a frontend owner either way.
3. **Placement (E).** `diagnostic.py` `next_item` still picks onboarding questions, and its result reaches the loop
   only as "carried" topics. The obvious answer is to leave it for this integration. A sharper option: send placement
   answers to `loop.record_answer` too, so the loop's item calibration and mastery start from real answers. The cost
   is one more route change plus a product decision on how long onboarding may be.

## 8. Risks

| Risk | What to do |
| --- | --- |
| The web app does not use the loop today (section 1.1) | Step 4 first. Steps 1 to 3 alone change nothing a student sees |
| Topic ids may not equal KG skill ids | The SQL check in step 6 |
| No expected time per question, so the time signals are weak | Pass authored times in `bank_items` (step 3.5). Tech-2 is testing learning expected time nightly from right answers. It will arrive as a folder update |
| Some KG resource links do not teach their skill | Raise with stream 4; a title filter is a stop-gap |
| `requires` edge direction (`src` needs `dst`) is inferred | Stream 4 confirms before anyone turns on `stuck_redirect` |
| Students' profile in two places during step 7 | `sync_student` on every profile change; the host's tables stay the source of truth |
| Two calendars | Step 7.2 |
| `kg_resources` has `nc` and `attribution` columns the catalogue does not read | Show attribution with external resources; check that `nc` resources may be shown |
| Someone edits the folder on `v2-final` | Don't. Changes go to `wbs/5.1-research` and the folder is copied again (step 1) |
| Mastery settings change later (the bar may move from 0.75 to 0.85 after a simulation check) | Ships as a folder update with a new `ENGINE_VERSION`; log rows record which version judged each answer |

## 9. Done when

- [ ] Steps 1 to 3: the image builds, the new folder is live, its suite and `prototype/api/tests` pass on `v2-final`,
      and admin status shows no error.
- [ ] Step 4: every practice answer from the web app reaches `record_answer` with all its signals (hint kinds,
      retries, reveals, time), confirm questions appear, and the dashboard's proven topics come from the loop.
- [ ] Step 5: engine2's picker and proof, B's proof and review ladder, top-level `engine/`, the dead engines and the
      d017 flag are gone.
- [ ] Step 6: resources come with questions and answers, actions are logged, and stuck and behaviour are visible.
- [ ] Step 7: the week comes from `plan_week` with the split, and `ACADEMIC_SHARE` is gone.
- [ ] Step 8: exam revision routes are live, the EAA rule is ported, and the semester planner is switched after
      sign-off.
