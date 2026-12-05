# Core loop (final)

The learning engine for one learner on one skill, end to end: which question to ask, what each answer changes, when
a skill is proven, when it comes back for review, and what the nightly jobs learn from everyone's answers. It is one
self-contained package: Python 3.11+, psycopg 3 and Postgres tables prefixed `cl_`; it no longer imports `engine/`.

## Decisions it implements (tech-2, 5 Dec 2026)

| Stage | Choice | Evidence |
|---|---|---|
| Opening questions | **Pooled LKT**: weights fitted once on other learners (XES3G5M), so it works on a learner's first day | Real data, 3,613 held-out learners: Brier 0.1284 vs Fast-K 0.1416 (`knowledge_tracing_study/xes3g5m_coldstart/SUMMARY.md`) |
| Later questions | **1PL IRT with a learner prior** takes over a skill when the switch holds (below) | Same benchmark: learner-prior IRT 0.1290, level with LKT; plain IRT 0.1425 |
| Item difficulty | Seeded from the authored 1–10; **recalibrated nightly** from first-try answers into numbered versions | prototype_2 `calibrate.py` maths, vendored in `items.py` with parity tests |
| Mastery | **S2 Signal-Elo**, mastery cut **0.70** (score bar 0.75), certified only by a fresh unaided confirm | `proof_gates_v2` and `core_loop`: 2.0% false proofs, 89.8% of masters caught (simulated) |
| Reviews | **FSRS-7** (official), every answer incl. same-day, retention 0.90, two-strike rule for proven skills; auto-tuned once a night behind three checks | `fsrs7.py`, `fsrs7_tune.py`; DBE-KT22 study beats FSRS-6 and the ladder in every test ([FSRS7_REPORT.md](FSRS7_REPORT.md)) |

## The loop for one (learner, skill)

```
new ──practice──> practising ──(S2 ready + 2 clean passes from 2 families)──> confirm pending
     ──fresh holdout, right first try, no hint──> PROVEN (retained)
PROVEN ──FSRS due──> review ── right ──> retained
                            └─ wrong ──> at_risk ──> one fresh check ── right ──> retained
                                                                   └─ wrong ──> lapsed: practising again,
                                                                                mastery score restarted, card kept
```

- **Practice picker:** aim at a 70% chance of a first-try right answer. Inside 70% ± 20 points, prefer the item with
  the fewest answers so far (it feeds calibration); otherwise the closest to 70%. Unseen items first.
- **LKT → IRT switch** per (learner, skill), all of: the nightly **gate** allows IRT; belief variance ≤ 0.50; ≥ 4
  clean answers on calibrated items; ≥ 3 unseen calibrated items left. If the gate closes again, the skill goes back
  to LKT. Both models predict (logged before the answer) and learn on every answer, whichever is picking.
- **Learner prior:** a skill's IRT belief starts at the learner's ability from their other skills (shrink 1.0,
  variance 1.0, chosen on development learners in the benchmark).
- **Evidence:** only the first try moves LKT, IRT and calibration. Hints lower IRT's weight (0.7 per hint), a reveal
  halves it. S2 uses every signal: hints, retries, reveals, time, difficulty, repeats, forgetting.
- **FSRS-7 card:** starts with a Good when the skill is proven; while proven, every answer (same-day ones too) is
  graded Again / Hard (hint or slower than 1.5× expected) / Good. Practice before the proof does not shape it.
  Reviews are only due on a later day.
- **Review check:** once a day. A review is due when its FSRS due time is before the start of the learner's day, so
  one due at 10:00 is asked the next morning. Both rules are settings (`review_check`, `card_starts`).

## Nightly jobs (`nightly.run_all`)

When: once a night as one batch (`nightly.run_if_due`), at or after 03:00 India time (`nightly_hour`, `nightly_tz`).
The server starts it itself: every request pokes `scheduler.py`, which at most every 15 minutes per process checks
in the background whether tonight's batch is due. A Postgres advisory lock and a `nightly` marker row in
`cl_job_run` make it run once per night across all processes. Cron (`python -m experiments.core_loop_final.nightly
--if-due`) or the base's job queue (`jobs.py`) can run it instead; set `CORE_LOOP_AUTO_NIGHTLY=0` to turn the
server trigger off. Each request builds a fresh `CoreLoop`, so new versions reach students on their next request.

Each job reads the append-only answer log and adopts a new numbered version only when its guard passes. A running
`CoreLoop` keeps the versions it pinned; the next one picks up the new ones.

| Job | What it does | Guard |
|---|---|---|
| `calibrate_items` | Updates each item's difficulty from unaided first-exposure first tries since its watermark; anchors so mean(b − seed) = 0 | Item counts as calibrated from 10 answers; max shift 1.5 per run |
| `refit_fsrs` | FSRS-7 auto-tuner on all cards (`fsrs7_tune.py`) | ≥ 1,000 reviews; on held-out learners must beat current weights and must still forget (recall at 30 days ≥ 0.05 below 1 day); flat-guess comparison reported |
| `refit_lkt` | Refits LKT weights on Funda's own answers | ≥ 5,000 answers; must beat current weights by 0.002 nats on held-out learners |
| `gate` | Opens or closes the LKT → IRT switch | ≥ 500 paired answers on calibrated items in 30 days; IRT's log loss ≤ LKT's |

## API

```python
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import PgStore, connect
from experiments.core_loop_final.core import AnswerEvent, Item

with connect() as conn:                       # DATABASE_URL
    store = PgStore(conn); store.migrate()    # idempotent
    loop = CoreLoop(store)
    loop.register_items([Item("q1", "skill-a", "fam1", "mcq", 4, 6, "practice"), ...])
    d = loop.next_question("learner-1", "skill-a", now)      # Decision(item_id, mode, model, p, reason)
    view = loop.record_answer(AnswerEvent("evt-1", "learner-1", "skill-a", d.item_id, now, d.mode,
                                          first_correct=True, final_correct=True, hints_before_first=0))
    conn.commit()
```

- `next_question` returns `item_id=None` with a reason when there is nothing to ask (proven and not due, bank empty).
- `record_answer` is idempotent on `event_id`; the whole update is one transaction with the learner row locked.
- `due_reviews(learner, now)`, `state(...)`, `states(...)`, and `next_skill(learner, ordered_skills, prerequisites, now)`
  for a planner (due reviews first, then the first unproven skill whose prerequisites are proven or score ≥ 0.60).
- HTTP: `router.py` (`/api/core-loop/...`: items, next, answer, state, reviews, admin/nightly).
- Jobs: `jobs.py` registers `core_loop_nightly` on the base's `prototype/api/jobs.py` queue.

## Files

`config.py` all numbers · `models.py` LKT, learner-prior IRT, learner state · `items.py` difficulty, guess floor,
calibration (vendored from prototype_2) · `mastery.py` S2 Signal-Elo (vendored from proof_gates_v2 and core_loop) ·
`fsrs7.py` FSRS-7 maths · `fsrs7_tune.py` the FSRS-7 auto-tuner · `scheduler.py` starts the nightly batch once a night · `reviews.py` FSRS card and two strikes · `core.py` the state machine (pure) · `store.py` Postgres and in-memory
stores · `engine.py` the API · `nightly.py` jobs · `router.py` HTTP · `jobs.py` queue hook · `schema.sql` tables ·
`data/lkt_weights.json` the pooled LKT weights and where they came from · `sim.py` simulated cohort (research only).

Sub-folders, copied in so the loop runs from this one folder (`tests/test_self_contained.py` keeps it that way):
`fsrs/` FSRS-6 scheduler (from `engine/`) · `planner/` weekly planner, onboarding, semester and calendar (from
`experiments/prototype_2`; its tables renamed `cl_p2_*` so they never clash with `engine2`'s `p2_*`) ·
`degree_rules/` degree ordinances and semester rules (from `experiments/prototype_1`) · `goal_split/` the
academics/goal split (from `experiments/academics_goal_split`). The originals stay where they were. A change
made there does not reach these copies by itself: `tests/test_copies_in_sync.py` fails until it is copied here.

## Tests

```bash
.venv/bin/python -m pytest -q experiments/core_loop_final/tests          # Postgres tests use CORE_LOOP_TEST_DB,
                                                                          # DATABASE_URL, or 127.0.0.1:5434; skip if none
```

Parity tests compare the vendored maths with the research-branch originals and skip where those are absent.

## Integrating into the unified backend

Into `v2-final` (the current target, which already runs an older copy of this loop): [V2_FINAL_INTEGRATION.md](V2_FINAL_INTEGRATION.md).
The earlier analysis for `wbs/6.4-unified-backend` is [INTEGRATION.md](INTEGRATION.md). Making this the live
engine is the tech lead's call (the base's `docs/backend/DECISIONS.md` N5 and F5). It can run in shadow first, since
its `cl_*` tables do not touch `p1_*` or `p2_*`.

## Simulated check (`sim.py`, `results/SIM.md`)

The old core loop's simulated cohort (300 learners on the KG bank, 30 days, 200 scored), run through this package:

| | Old core loop (Fast-K opener) | This package (pooled-LKT opener) |
|---|---|---|
| False proofs [95% CI] | 2.0% [0.8, 3.5] | 2.7% [1.2, 4.5] |
| Masters caught | 89.8% | 89.5% |
| Questions to proof, mean / median | 11.2 / 7 | 10.0 / 6 |
| Skills proven per learner | 2.44 | 2.50 |
| Reviews per proven skill | 3.94 | 5.92 |
| Lapses (200 learners) | 74 | 170 |
| Questions per learner (30 days) | 155.9 | 179.3 |

Proof quality is the same within noise. The first version served a review the moment it fell due and started the
card at the first practice answer; that gave 13.67 reviews per proven skill and 285 lapses. Checking reviews once a
day and starting the card at the proof cut that to 5.92 and 170. It is still above the old loop, and the rest of
the gap is not yet traced. Most lapses (167 of 170) are learners
still above the cut, so they come from the two-strike check failing on a slip, not from forgetting.

## Known limits

- All mastery and review numbers come from simulated learners; cold-start numbers come from real primary-school
  maths (XES3G5M), not Funda students. The LKT weights are replaced only once Funda's own answers beat them.
- Calibration anchors only the items updated that night (prototype_2 anchors the whole bank); the drift this allows is
  small but not measured.
- The two-strike review is known to be lenient (simulated false-retain rate 83–93% in `core_loop`).
- The bank on the research branch is thin (58 skills with about 15 practice items each), so IRT will rarely take over
  until the bank grows.

## Resource recommendations

Learning material (institute notes and external resources) is chosen by `resources.py` and served through
`CoreLoop.recommend`. It is read-only over the kg_* tables; what learners do with it is logged to `cl_resource_event`.

**When** (first match wins):
1. Locked: a proof check (confirm or review confirm) is pending. Nothing is shown, even on request.
2. Proven: nothing is shown unless the learner asks (`on_request`).
3. Lapse: the skill was proven before, has slipped, and it is within the first 3 practice answers of the episode.
4. Stuck: the skill is flagged stuck. The weakest prerequisite (score below 0.60, or no answers yet) gets the material.
5. Scaffold: 2 of the last 3 first tries were missed.
6. Primer: a new skill, or one with no answers yet. Shown as optional.

**What** (ranking within a trigger):
- Not recently completed (completed in the last 14 days goes behind the rest).
- Not shown 3 or more times without being opened (goes behind the rest).
- Institute notes before external resources, then role order for the trigger, then higher KG weight, then shorter first.
- Minute caps per trigger: primer 10, scaffold 8, lapse 8, stuck 15. Longer resources are dropped unless nothing else fits.
- At most 2 results. If the second has the same role as the first, a different role from the next three is moved up.
- Dismissed resources are dropped for good.

**Event log**: `cl_resource_event` holds `shown`, `opened`, `completed` and `dismissed` rows. `shown` is written by
`recommend` with the id `learner:skill:resource:shown:YYYY-MM-DD`, so repeats on the same day do nothing. Other
actions come from the client with an `event_id`; repeating it is a no-op.

**Routes** (prefix `/api/core-loop`):
- `GET /{learner_id}/resources?skill_id=&on_request=false`: the list, each with title, url, section, reason, rank.
- `POST /resource-event`: body `learner_id, skill_id, resource_id, trigger, action (opened|completed|dismissed), at?, event_id?`.
- `GET /{learner_id}/next` also returns `resources` for the skill asked.
- `record_answer` (and the `answer` route) return `resources` for that skill at the answer time.

**Limits**
- The KG has no difficulty field. Only videos have durations, so other resources are never cut by length.
- Prerequisites come from `kg_edges` type `requires` (src = skill, dst = prerequisite). The direction is inferred and
  needs stream-4 confirmation.
- Coverage: 54 of 58 sim-bank skills have material. The count was given, not re-checked against the bank.
- Without a catalogue (`CoreLoop(store)` with no `catalogue=`), recommendations are always empty.

## Weekly planning candidate policies

`CoreLoop.plan_week(..., planning_options=...)` is the bridge entry point. The HTTP route is
`POST /api/core-loop/{learner_id}/weekly-plan`; its `WeeklyPlanIn` accepts a `planning_options` object.
The bridge sends CoreLoop learning evidence to Prototype 2's `weekly._build`, alongside the existing
semester plan, course-to-skill graph, and date-specific academic calendar. The weekly planner retains its
minute budget, due-work reservations, and academic safety locks.

Pass a `PlanningPolicyOptions` payload from `experiments.core_loop_final.planning_policy`. Its flags are
independent: `enable_credit_goal_horizon_scaling` enables the verified credit projection candidate,
`enable_personalized_exam_urgency` lets dated assessments alter the daily split, and
`enable_synergy_scoring` enables task-level overlap priority. `courses` supplies bounded priority signals
to the weekly scheduler's weighted round-robin; it gives every active course an initial turn. An adaptive
`variant` can use exam urgency even when the credit flag is off. The existing
Prototype 2 split remains the default when `planning_options` is omitted.

### Inputs to audit before enabling

Prototype 2 already carries `SemesterConstraints.cpi`, `goal_cpi_target`, `spi_last`, and `semester`;
course catalogue and enrollment records carry course `credits` and grade history. Those records do not
by themselves certify the aggregate `completed_cpi_credits` and `remaining_cpi_credits`, standard CPI
rules, or repeat treatment required by `StudentAcademicProjection`. Set `data_quality="verified"`,
`standard_weighted_cpi_rules=True`, and `repeats_resolved=True` only after checking those facts for the
institution. Leave the projection absent or unverified otherwise; the candidate reports the reason and
uses semester leverage when available.

`WeekOptions.items[]` accepts actual `id`, `kind`, `minutes`, `course_id`, and `due_on` (also `exam_date`)
for weekly commitments. Dated exam commitments can populate `AssessmentSignal.due_on` with verified
quality. Exam `weightage`, topic mastery/confidence, and remaining preparation work are not inferred from
a course name. Career goal `deadline` and verified task/skill overlap also need explicit, sourced inputs.
`CourseSignal` fields (`credits`, mastery/confidence, backlog/repeat, workload, assessments) likewise
need a checked source; missing values remain neutral. `SynergySignal.id` must match the candidate's
canonical task/skill key.

The weekly bridge additionally needs the matching Prototype 2 `weekly.py`, `onboarding.py`, `semester.py`,
`calendar_plan.py`, schema, and knowledge graph data. That planner cutover and its tests have not been
verified in the unified-backend checkout. The current backend decision keeps Prototype 1 live and
Prototype 2 in shadow. These policies have synthetic unit coverage; no policy improvement or student
outcome has been shown. Keep them experimental until the input audit, replay comparisons, and real-student
validation are complete.
