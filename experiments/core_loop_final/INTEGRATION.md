# Integrating the core loop into the unified backend

How to move `experiments/core_loop_final` (branch `wbs/5.1-research`) into the unified backend (branch
`wbs/6.4-unified-backend`). The loop itself, its decisions and its API are described in [README.md](README.md). This file
covers only the move.

Facts about the unified backend come from `origin/wbs/6.4-unified-backend` as of 6 Dec 2026. Re-check the line numbers
before editing, because that branch moves fast.

## 1. What comes across

| Part | What it does | Comes across |
| --- | --- | --- |
| Question picking | Pooled LKT opener; learner-prior IRT takes over behind a nightly gate | Phase 1 |
| Mastery | S2 Signal-Elo, cut 0.70, plus one fresh confirm question before a skill is proven | Phase 1 |
| Reviews | FSRS-6, checked once a day, review questions aimed at 90% recall, two-strike rule | Phase 1 |
| Nightly jobs | Item calibration, FSRS refit, LKT refit, model gate | Phase 1 |
| Rapid-guess filter | Answers under max(2 s, 15% of expected time) move no model and do not count towards stuck | Phase 1 |
| Stuck detector | Flags many tries with no progress; redirect to a prerequisite is opt-in | Phase 1 |
| Behaviour summary | Per learner: totals, per skill, repeatedly missed, pace to proof | Phase 1 |
| Resource recommender | When to show notes or videos, and which, from the KG; logs shown, opened, completed, dismissed | Phase 1 |
| Weekly planning bridge | `plan_week`, `answer_and_replan`, `planning_policy.py`, `academics_goal_split` | Phase 2 (section 7) |

The unified backend today has FSRS reviews and a simpler rapid-guess filter inside `engine2`. `engine2` runs in shadow
only. It has no stuck detector, no resource recommender and no confirm question before proof, and only a fixed 60/40
academics/goal split.

## 2. Decisions needed before any code

1. **Live engine.** `docs/backend/DECISIONS.md` N5 keeps `experiments/prototype_1_3` as the live engine, and F5 keeps
   `engine2` in shadow. Making the core loop live is the **tech lead's** call.
2. **Recommended path.** Mount the loop in shadow first (step 6). Compare it with the live engine on real answers for a
   set period. Then switch (step 7). The loop's tables (`cl_*`) do not touch `p1_*`, `p2_*` or `kg_*`, so shadow is
   safe.
3. **Who edits what.** `prototype/api/engine2/*` and `experiments/*` are stream 5 (tech-2). `prototype/api/main.py`,
   the Dockerfile and compose have no explicit owner in `ops/streams.yaml` and are the backend (tech lead). Edits there
   need the tech lead's yes. Showing resources in the app is frontend and design work (product lead).
4. **Where `engine2` goes.** Two shadow engines would double the work on every answer. Decide whether the core loop
   replaces `engine2` or runs beside it for one comparison window.

## 3. Phase 1 steps

Work on a stream 5 branch cut from `origin/wbs/6.4-unified-backend`. Each step ends with a check.

### Step 1. Copy the package

- Copy `experiments/core_loop_final/` as is. Leave out `sim.py` and `tests/test_sim.py`, which need
  `experiments/core_loop` (not on the base), and `results/`, which is evidence rather than runtime.
- `engine/fsrs.py` and `engine/review.py` are byte-identical on both branches. Nothing to copy.
- `experiments/` has no top-level `__init__.py` on the base. Imports still work as a namespace package, as they do for
  `experiments.kg`.

**Check:** in a checkout of the base, `DATABASE_URL=postgresql://funda:funda@127.0.0.1:5433/funda python -m pytest -q
experiments/core_loop_final` passes. The base's compose database is on port **5433**; the research branch used 5434.

### Step 2. Docker image

`prototype/api/Dockerfile` copies each `experiments/` package one by one, and copies only `engine/data`, not the
`engine/` code. Add:

```dockerfile
COPY engine ./engine
COPY experiments/core_loop_final ./experiments/core_loop_final
```

All of `engine/` is needed because `engine/__init__.py` imports `cards`, `check`, `diagnose` and `next_step`, and
`engine/review.py` imports `engine/types.py`. Do not copy `experiments/prototype_2` in phase 1 (see section 7).

**Check:** `docker compose build api`, then `docker compose run --rm api python -c "import
experiments.core_loop_final.engine, experiments.core_loop_final.router"` exits 0.

### Step 3. Tables

The loop creates its own tables with `PgStore(conn).migrate()` (runs `schema.sql`; idempotent: `CREATE ... IF NOT
EXISTS`, `ADD COLUMN IF NOT EXISTS`). Call it once in the lifespan, right after `db.ensure_ready()`
(`prototype/api/main.py`, about line 127), the same way `engine2` runs its `store.migrate`:

```python
from experiments.core_loop_final.store import PgStore, connect as cl_connect
with cl_connect() as conn:
    PgStore(conn).migrate()
```

Do not put `schema.sql` into `kb/migrations/`: that folder belongs to the KG (stream 4).

**Check:** after start-up, `\dt cl_*` lists the loop's tables, including `cl_resource_event`, and a second start-up
changes nothing.

### Step 4. Mount the router and the nightly job

In `prototype/api/main.py`, next to the other `include_router` lines (about 155-198):

```python
from experiments.core_loop_final.router import router as core_loop_router
app.include_router(core_loop_router)  # prefix /api/core-loop
```

`router.py` opens its own connection from `DATABASE_URL`, as the rest of the base does. `jobs.py` is already written
for the base's job queue (`prototype/api/jobs.py`). In the lifespan:

```python
from experiments.core_loop_final import jobs as cl_jobs
cl_jobs.register(jobs)
jobs.enqueue(cl_jobs.KIND, date.today().isoformat())  # the daily key makes it run at most once a day
```

Today the base enqueues jobs only at start-up, and a server that runs for days would miss nights. Re-enqueue from the
existing daily `spoken_cleanup` job, or add a daily tick the same way `idle_sweep` ticks every 60 s.

**Check:** `GET /api/core-loop/{sid}/state` returns 200 for a new student. `POST /api/core-loop/admin/nightly` runs and
reports what it adopted.

### Step 5. Feed it the question bank (new code)

The loop picks only from items given to `CoreLoop.register_items` (or `POST /api/core-loop/items`). The base's bank is
`kg_questions` (`kb/migrations/004_graph.sql`), linked to skills through the `kg_skill_material` view with
`type = 'tests'`. Write one loader, `items_from_kg(conn) -> list[Item]`, in the package, and run it at start-up after
migrate. It is idempotent: `register_items` upserts.

| `Item` field | From |
| --- | --- |
| `id` | `kg_questions.id` |
| `skill_id` | `kg_skill_material.skill` where `item = id` and `type = 'tests'`. A question that tests two skills gives two items. |
| `family` | `stem_id` when set, else the question id. Mastery needs clean right answers from at least 2 families before the confirm question, so questions on one shared stem count once. |
| `format` | `format` (`mcq`, `msq`, `numeric`, `short`, ...) |
| `n_options` | Options count for `mcq` and `msq`, else `None`. Sets the guessing floor. |
| `difficulty` | `difficulty` (1-10) |
| `split` | `holdout` for a fixed share (e.g. 20%, chosen by a hash of the id so it never changes), else `practice`. Holdout items are used only to confirm a proof. A skill with fewer than about 5 items should keep all of them as practice. |
| `expected_ms` | None. `kg_questions` has no time column. The rapid-guess rule then uses its 2 s floor. |

Only `kind = 'question'` rows are items. `kind = 'stem'` rows are shared stems.

**Check:** a test that loads the seeded bank and asserts that every skill the live engine teaches has items, and that
the holdout share is within 15-25%.

### Step 6. Shadow mode: listen to real answers

The live answer route is `POST /api/students/{sid}/blocks/{topic}/answers` (`prototype/api/main.py`, about line 524).
After it grades each answer, it already calls `shadow.record_submit_async(...)` for `engine2` when `ENGINE2_SHADOW=1`
(about line 575). Add the core loop the same way:

- **Flag:** env var `CORE_LOOP_SHADOW`, default `0`.
- **Off the answer path:** enqueue to a one-worker queue like `engine2/shadow.py`, so the student never waits and an
  error never reaches them.
- **Event mapping**, per graded answer:

| `AnswerEvent` field | From the answer route |
| --- | --- |
| `event_id` | A stable id per answer (session, item and attempt), so a retry is a no-op |
| `learner_id` | `sid` |
| `skill_id` | The KG skill of the question (the `tests` link). Do not use `topic` unless it is shown to be a KG skill id. |
| `item_id` | `kg_read.question_id(a.item_id)` |
| `mode` | `practice` (in shadow the live engine picks, so every answer is practice to the loop) |
| `first_correct`, `final_correct` | The grade. The route records one attempt per answer. |
| `hints_before_first` | `a.hints` |
| `active_ms` | `a.seconds * 1000` |

What shadow can measure: the loop's predicted chance against the real outcome, when it would declare a skill proven
against the live engine, rapid-guess and stuck rates on real students, and which resources it would show. What it
cannot: the effect of its own question choice and confirm questions, because it does not pick in shadow.

**Check:** with `CORE_LOOP_SHADOW=1`, one block of answers writes rows to `cl_answer_log`, and the answer route's
response time does not change.

### Step 7. Go live (after the tech lead's yes)

1. **Questions.** In `GET /api/students/{sid}/blocks/{topic}`, take each question from
   `CoreLoop.next_question(sid, skill, now)` instead of the live engine's list. Due reviews come first:
   `CoreLoop.due_reviews(sid, now)`. When `next_question` returns no item, the skill is proven or set aside, so move to
   the next skill (`CoreLoop.next_skill`).
2. **Answers.** Call `CoreLoop.record_answer` on the request path, with the mode the loop asked for (`practice`,
   `confirm`, `review`, `review_confirm`). Its response includes `resources`.
3. **Resources in the app.** Show the `resources` list (at most 2, each with title, link or note pages, and a one-line
   reason). Send `POST /api/core-loop/resource-event` when the student opens, completes or dismisses one. Never show
   resources during a confirm question; the loop already returns none then.
4. **Behaviour.** `GET /api/core-loop/{sid}/behaviour` can feed the admin page beside the existing `behaviour.fold`.

**Check:** an end-to-end test through the block routes: a new student gets a primer, two misses bring a scaffold
resource, a proof needs a confirm question, and a dismissed resource does not return.

### Step 8. Tests and egress

- Run the loop's own suite inside the base (step 1), and the base's suite: `prototype/api/tests` with its compose
  database.
- The loop makes **no** outbound network calls. Resource links are stored and returned, never fetched. The existing
  egress tests (`prototype/api/tests/test_egress*.py`) should pass unchanged.
- Run `scripts/anonymity-check.sh` before any submission push.

## 4. Done when (phase 1)

- [ ] The loop's tests pass inside a checkout of the base, against the compose database.
- [ ] The image builds and imports the package (step 2).
- [ ] `cl_*` tables are created at start-up, and a restart changes nothing.
- [ ] `/api/core-loop/*` routes answer. The nightly job runs once a day.
- [ ] The bank loader registers every taught skill's questions with a stable holdout split.
- [ ] Shadow mode logs real answers without slowing the answer route.
- [ ] After the tech lead's yes: live picking, resources shown in the app, and the end-to-end test passes.

## 5. Risks and open questions

| Risk | What to do |
| --- | --- |
| Topic vs skill ids: the block routes use `topic` (a `micro` name); the loop uses KG skill ids | Confirm the mapping before step 6. If they differ, map through the question's `tests` link. |
| Some KG resource links don't teach the skill (e.g. a physics example for diagonalization, release notes for a Flutter primer) | Raise with stream 4 (tech-1). A title filter (skip "deprecations", "changelog") is a stop-gap. |
| `requires` edge direction (`src` needs `dst`) was inferred, not confirmed | Stream 4 to confirm before stuck redirects use it. |
| `kg_skill_material` on the base is a view over canonical skill aliases, while the research database had a table | Same columns (`skill`, `item`, `type`, `w`), so `catalogue.py` works. Expect more resources per skill. |
| No expected time per question | The rapid-guess rule uses the 2 s floor only. Add expected times per format and difficulty band later. |
| Thin bank (about 15 questions per skill) | IRT rarely takes over. LKT stays the picker, which the gate allows. |
| Two shadow engines | Decide in section 2.4 before step 6. |

## 6. Rollback

Every phase 1 change is additive. Set `CORE_LOOP_SHADOW=0`, or remove the `include_router` line, and the base runs as
before. The `cl_*` tables can stay; nothing else reads them.

## 7. Phase 2: weekly planning

The weekly bridge in this package (`CoreLoop.plan_week`, `answer_and_replan`, `LearningAdapter`,
`planning_policy.py`) and `experiments/academics_goal_split` call `experiments.prototype_2.weekly._build`,
`week_start` and `WeekOptions`. The base's copy of `prototype_2/weekly.py` has none of these, and the image does not
copy `experiments/prototype_2` at all. Those imports sit inside the weekly functions, so phase 1 is unaffected. Only
calling `plan_week` would fail.

To bring it across:

1. Bring the research branch's `experiments/prototype_2/weekly.py`, `calendar_plan.py` and `store.py` changes to the
   base, or move the three functions the bridge needs into this package.
2. Copy `experiments/academics_goal_split`.
3. Add both to the Dockerfile.
4. Decide with the product lead whether its academics/goal split replaces the base's fixed 60/40 split
   (`experiments/prototype_1_3/micro.py`, `ACADEMIC_SHARE`).

**Check:** `experiments/academics_goal_split` tests pass inside the base, and `POST /api/core-loop/{sid}/weekly-plan`
returns a plan.
