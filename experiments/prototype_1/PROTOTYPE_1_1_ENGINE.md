# Prototype 1.1: the engine, end to end

How prototype 1.1 (branch `wbs/2.5-prototype-1-1`, read at `89391be` on 18 Nov) uses stream 5's engine. This covers everything from the moment a student answers to the moment a new plan version is saved, plus the parts of `prototype/api/` that feed the engine or read from it.

Scope: the engine (`experiments/prototype_1/`) and its seam (`prototype/api/engine.py`). The Professor, retrieval (RAG) and the UI appear only where they touch the engine.

---

## 1. The big picture

```
                 Postgres (kg_* tables, p1_* tables)            SQLite engine.sqlite (WAL)
                 ───────────────────────────────────            ──────────────────────────
 onboarding ──► diagnostic.py (3PL check, 8 items max)          students
                    │ graded answers                            evidence_log      ◄── the truth
                    ▼                                           student_skill_state  (cache, rebuilt by replay)
 web app  ──► main.py ──► engine.World (one per process, RLock) plan_versions     ◄── every plan, with its delta
                    │         │                                 admin_log
                    │         ├─ pg_graph.make_world()  ── builds KnowledgeGraph from Postgres (R8)
                    │         ├─ P1Store(Store)         ── event log + replay + caches
                    │         └─ Buddy(store, REAL_RULES, llm=None)
                    │                 │
                    │   submit_block / submit_mock / simulate_week / command / admin_*
                    │                 ▼
                    │   normalise ► update belief (V7) ► triggers ► macro (CP-SAT) / micro (week)
                    │            ► verify ► PlanDelta ► save version ► template narration
                    ▼
               explain.py / professor.py ── the model words the delta later (never on the re-plan path)
```

Three rules hold the design together:

1. **The model never decides.** `Buddy` is built with `llm=None` (`engine.py`), so a re-plan never waits on a model. Plans, grades and proof come from code. The model words the change afterwards, and every number it writes is checked against the delta (`narrate.check`).
2. **The event log is the truth.** Belief states are a cache. Any admin edit, flag or profile change replays the log from priors (`Store.replay`).
3. **One compose step builds every plan.** A live event, an admin edit and a replay all go through `Buddy._compose`, so they agree by construction. Only three things carry over from the last version: the semester plan (when a micro trigger leaves it alone), T2 remediation paths, and the student's T4 decisions.

---

## 2. Configuration in force

| Switch | Value in prototype 1.1 | Where |
| --- | --- | --- |
| Preset | `d017` (`P1_PRESET`, default `d017`) | `prototype/api/config.py`, `settings.PRESETS` |
| Belief variant | `V7_floor_decay`, installed for the whole process | `engine.BELIEF_VARIANT`, `kt_variants.installed` |
| Graph source | Postgres (`P1_KG_FROM_PG=1`, default) or stream 4 files on disk | `pg_graph.make_world` / `real_run.make_world` |
| Rules | `REAL_RULES`: `max_credits_per_sem=None`, `max_total_credits_per_sem=28`, `max_contact_hours_per_sem=32`, `t3_unlock="routine"`, `academic_share=0.60` | `rules.py`, `ordinance.real_rules` |
| Remediation method | `ra4kt` (the `Buddy` default) | `orchestrator.Buddy.__init__` |
| Calibration | `Calibration()` defaults (frozen; no seed-time `calibrate()` call) | `engine.World.__init__` |
| Onboarding | v1 (`P1_ONBOARDING_V`, v2 only once it beats v1 on E1) | `config.py` |
| Students | all 63 synthetic profiles in `evals/students` (visible profile only; the hidden truth is never read) | `engine._read_profile` |

The `d017` preset (D017, from T020):

| Rule | `baseline` | `d017` (live) |
| --- | --- | --- |
| `proof_rule` | P(mastered) ≥ 0.85, ≥ 3 assessments, 25th percentile ≥ 0.70 | `bar_elo`: ≥ 3 assessments, ≥ 2 passed items that are different, no current miss, sigmoid(Elo θ) ≥ 0.85 |
| `struggle_rule` | 2 misses in a row, or y < 0.50 while P(L) < 0.60 | `wheel_spin`: ≥ 10 tries and never 3 right in a row |
| `review_ladder` | none | 1, 3, 7, 14, 30, 60, 120 days |
| `replan` | after every answer | once per block (all answers on one topic in a sitting) |

---

## 3. The seam: `prototype/api/engine.py`

`World` is a process singleton (`world()`), and every engine call runs under one `threading.RLock`.

**Start-up** (`World.__init__`):
1. `settings.use(preset)`, then `kt_variants.installed(V7)` held open in an `ExitStack` for the life of the process.
2. `programmes.install()` monkey-patches `macro.requirements`, `macro.solve_macro`, `verify.verify_plan` and `micro.build_week`. Each student is planned against their own programme's courses in one merged CSE + ME graph. `build_week` is wrapped with `keep_active`, which drops reading-only blocks from the end while the active share is under 0.60.
3. The graph is built by `pg_graph.make_world()`, and `index_resources` swaps `kg.resources_for` for an indexed version (a latency fix: it took 0.3 s of a 1.4 s submit).
4. `P1Store` opens `prototype/data/engine.sqlite`. `Buddy(store, rules=REAL_RULES, llm=None)`.
5. Profiles are mapped to the graph (`realdata.profile_dict`). If a student past semester 1 has completed courses but none of them map, start-up fails loudly, because the course alias file is missing.
6. If the store has no seed students, `reset()` runs: the engine's `reset_all`, then the `p1_*` tables are emptied, every clock is set to 0, and every student gets `initial_plan`.

**`P1Store` (a subclass of the engine's `Store`)** adds four things:
- **It keeps tables on restart.** The engine's `Store` drops its tables on every build. `P1Store` keeps them if all five exist.
- **A connection per thread** (`_ThreadConn`, SQLite WAL), so the API's workers share one file.
- **Caches** (V8 latency): parsed states and projected `planning_states` are cached per (student, belief-write generation, clock). Every `_write_states` bumps the generation.
- **Held answers (S6):** answers on a flagged, generated question are skipped in replay. A topic with a held answer counts as Proven only if it is also Proven with the held answers counted, so flagging a miss can't earn proof.

**Clock.** There is one simulated clock per student (`p1_clock.now_days` in Postgres). Before every engine call, `_at(sid)` points the shared `store.now_days` at that student's clock. Time moves only through `advance`, `simulate_week`, submits (+0.01 day per answer) and the admin time machine.

**Entry points into the engine:**

| `World` method | Engine call | Trigger / signal |
| --- | --- | --- |
| `add_student(profile, diagnostic)` | `store.add_student`, one `append_event` per check answer (`diagnostic_quiz`, at t = 0.001·k), then `buddy.initial_plan` | `INIT` |
| `submit_block(sid, micro, graded)` | `buddy.process_events` (one re-plan for the block) | signal from `ACTIVITY_SIGNAL`: `quiz_item→diagnostic_quiz`, `active_exercise→active_exercise` |
| `submit_mock(sid, graded)` | `buddy.process_events` with every event as `final_exam` (weight 5.0) | one re-plan for the whole test |
| `simulate_week(sid, quality)` | answers this week's items at p(right) = 0.9 strong, 0.25 weak, 0.6 otherwise (seeded), one `submit_block` per topic run, then `advance(7)` | as above |
| `command(sid, name)` | `reject_course` (T5), `change_goal` (T6), `choose_option` (T4 → A, or B as T6) | T4, T5, T6 |
| `admin_edit_score` | `buddy.admin_edit_score` → `store.admin_edit_and_replay` | T7 |
| `admin_replan`, `admin_set_profile` | `buddy._replan_macro(sid, T7, reason)`. A profile change that can't be planned is rolled back | T7 |
| `admin_set_course`, `admin_retire_question` | edit the in-memory catalogue in every graph in play (`graphs()`) | then T7 re-plan |

Answers are graded on the server (`grading.py`), so `raw_score` is always 100 or 0. Partial credit never reaches the engine in 1.1.

---

## 4. The graph the engine plans on

`pg_graph.make_world(program="cse", also=("me",))` reads the Postgres `kg_*` tables: `kg_courses`, `kg_edges`, `kg_nodes`, `kg_skills`, `kg_topics`, `kg_questions`, `kg_question_sources`, `kg_notes`, `kg_goals` and `kg_programme_slots`. It merges CSE and ME, then hands the result to `realdata.build_seed`, which turns it into the engine's `KnowledgeGraph` seed. Founder and designer goal material comes from files (`goal_graphs.merge_into`, from `kg/<graph>/ext/` and `goals.json`); those skills have no questions, so they become self-study.

`KnowledgeGraph` (`graph.py`) holds:

| Object | Fields that matter to the engine |
| --- | --- |
| Micro-topic (a leaf skill) | `id`, `requires` (prerequisite edges, prereq → dependent DiGraph) |
| `Course` | `code`, `credits`, `semester`, `semester_offered`, `course_type` (Core, Dept_Elective, Open_Elective, Minor), `elective_slot`, `min_cgpa`, `prereqs`, `teaches {micro: depth}`, `weekly_workload_hrs` |
| `Resource` (an item) | `id`, `micro`, `activity` (`quiz_item`, `active_exercise`, reading), `minutes`, `passive`, `format` (mcq, msq, short, numeric, code, long) |
| `Goal` | `targets {micro: required level}`, `weights`, `courses`, `outside_catalogue` (None = not reviewed) |

Helpers: `prereqs(k)` gives every ancestor in topological order, `distance(a, b)` is the hop count on the undirected prerequisite graph (99 if not connected), and `topo_micro()` is the global order.

The minutes per question come from `realdata.question_minutes`: 1.8 minutes per mark, at least 2. Checks ask quick formats first (mcq, msq, short).

---

## 5. Step by step: one block of answers

`Buddy.process_events(events)` in `orchestrator.py`:

```
for each answer:
    store.append_event(ev)            # log it; prev → new belief via the normaliser and update_skill
    triggers.detect_triggers(prev, new, ev, y_eff, goal)
states  = store.planning_states(sid)  # belief projected to the student's clock (V7 decay)
remediation = prune(old remediation) + T2 paths (only for topics not yet proven)
plan = _compose(sid, kept semester plan, remediation, old decisions)
_finish(...)  # verify → diff → save a new version only if the plan changed → narrate
```

### 5.1 Normalise (`normalizer.py`)

Each event becomes `(y_eff, w)`:

- `w = BASE[signal] × (1 + assessment_weight/100)`, with `BASE = {diagnostic_quiz 1.2, active_exercise 1.8, tma_project 3.3, final_exam 5.0}`
- `y_raw = clip(raw_score/100)`
- attempt penalty `exp(-0.15 × (attempts-1))`
- time ratio `r = time / max(1, expected)`; slow penalty `exp(-0.10 × max(0, r-1.5))`
- rapid guess: if `r < 0.15` and `y_raw < 0.5`, then `w ×= 0.30`
- `y_eff = clip(y_raw × attempt_pen × time_pen)`
- `module_completion` gives `(None, 0)`: it marks completion and never grants mastery.

### 5.2 Update belief (`kt_engine.py` with `kt_variants` V7)

Each micro-topic holds a `SkillKTState` with two estimates and their trackers:

- **Grade buckets:** Beta(α, β). Mean `α/(α+β)`, `lcb_25` = the 25th percentile, and a conformal 90% band.
- **HMM mastery:** `p_mastery` = P(L).
- **D017 trackers:** `elo_theta`, `passed_items`, `run`, `ever_run`, `consecutive_misses`, `review_k`, `next_review_day`.

**Prior** (`init_skill`, via `Store.priors`): a topic's grade comes from completed courses that teach it with depth ≥ 0.5, combined by `combine_grades` (V7 keeps `max`).

| Source | τ (strength) | prior mean m₀ | P(L)₀ |
| --- | --- | --- | --- |
| Course grade g | 3.0 | 0.5·g + 0.5·cohort_mean | clip(g, 0.30, 0.80) |
| Self-declared level (from onboarding) | 2.0 | the declared level | 0.55 |
| Nothing | 2.0 | cohort_mean (0.75 if not calibrated) | 0.55 |

Then α = τ·m₀ and β = τ·(1−m₀). A topic with a grade is also marked `module_completed`, which is what T3 looks at.

**Update** (`kt_variants.update_skill`, V7 = `forgetting="floor"`, `project=True`; everything else is the V0 default):

1. **Item difficulty:** `y_adj = sigmoid(logit(y_eff) − d_i)`, where `d_i` comes from `Calibration.item_difficulty`. It is empty in 1.1, so `d_i = 0`.
2. **Decay to a floor** since the last event: `r = 0.5^(dt/60)`. The mean m falls toward the floor 0.30 (`m' = 0.30 + (m − 0.30)·r`, only if m > 0.30). The strength n = α+β falls toward 2.0 (`n' = r·n + (1−r)·2`). P(L) falls toward 0.20 (`r·P + (1−r)·0.20`).
3. **Buckets:** `α = α' + w·y_adj + 0.05`, `β = β' + w·(1−y_adj)`.
4. **HMM posterior,** tempered by `κ = clip(w/3, 0.25, 1.5)`: the likelihoods are Beta(8.0, 1.8) for mastered and Beta(2.2, 4.2) for not mastered, computed in log space. Then `P(L) = post + (1−post)·0.15` (constant transit).
5. **Miss streak:** +1 if `y_eff < 0.50`; reset if `y_eff ≥ 0.70`.
6. **`finish`** (shared by every variant):
   - Elo: `θ ← θ + 0.4·(y_eff − sigmoid(θ + d_i))`.
   - A pass (`y_eff ≥ 0.70`) on a new item is added to `passed_items`. `run` counts consecutive passes. `ever_run` is set once run reaches 3.
   - Gates (`_gates`): `routine_unlocked = P(L) ≥ 0.85 and n ≥ 3`. `proficiency_demonstrated` follows the `bar_elo` rule in section 2.
   - Review ladder: when a topic first becomes Proven, its next review is due in 1 day. Answering on or after the due day moves it up the ladder on a pass and back to rung 0 on a miss. A topic that is no longer Proven loses its review date.

**Read-time projection** (`project_state_at`, V7): the planner sees the same floor decay applied up to the student's clock, without writing it. That is why `planning_states` (projected) and `states` (stored) are separate, and why a strength bar fades while the student is away.

### 5.3 Triggers (`triggers.py`)

Priority order is T7, T6, T5, T2, T3, T1, T4. The highest one found names the version.

| Code | Fires when | Effect |
| --- | --- | --- |
| T1 `FAST_FORWARD_SKIP` | the topic becomes Proven on this answer | the week drops it (derived in compose) |
| T2 `MICRO_STRUGGLE` | `struggling()`: wheel-spin under d017 | adds a remediation path (5.4) unless the topic is already Proven |
| T3 `COMPLETED_UNVERIFIED` | a `module_completion` event on a topic not Proven | dependents wait on a check (derived in compose) |
| T4 `INTEREST_EVIDENCE_DIVERGENCE` | the topic is a goal target, n ≥ 4, and P(grade ≥ required) < 0.20 under the Beta | an A/B offer appears (5.6) |
| T5 `STUDENT_OVERRIDE` | reject a course, or ask for a placement | macro re-solve |
| T6 `GOAL_SWITCH` | change goal, or T4 option B | macro re-solve; skill states carry over |
| T7 `ADMIN_EDIT` | a score, profile, course, rule or question edit | macro re-solve |

T1, T2 and T3 are micro triggers: the semester plan is kept (`_kept_macro`). T4 (offer only), T5, T6 and T7 are macro triggers.

### 5.4 Remediation for T2 (`micro.py`)

`remediation_path(target, method="ra4kt")`:

- **RA4KT selection** (spec A from the notes, not checked against the paper). Take the target's ancestors. Mask the ones with `lcb_25 < 0.70` that are not Proven. Weight each by `exp(−0.7·distance)`. Run 25 projected-gradient steps (η = 0.25, λ_cons = 0.1, λ_coh = 0.001) on the counterfactual levels of the masked topics, so that `f = sigmoid(logit P(L)_target + 2·Σ w·(r − r_orig))` rises. Then keep adding topics by contribution until `f ≥ 0.80`.
- **TSPP order:** a greedy nearest-neighbour walk from the target over the chosen topics, reversed so foundations come first. If that breaks a prerequisite, it falls back to topological order.
- The `baseline` method (every weak ancestor, then the target) is what T4's option A uses.
- A path is dropped (`_prune_remediation`) once the topic is `routine_unlocked` or has no misses.

### 5.5 The semester plan (`macro.py`, CP-SAT)

It runs only on INIT and macro triggers. A boolean `x[c, s]` means course c is in semester s.

**Candidates:** goal courses, courses teaching unmet goal targets, the programme's own requirements, registered courses, and all their prerequisites. A course is excluded with a reason if it is completed, rejected by the student, below its CGPA bar, or `blocked` (a prerequisite that can't run in time).

**Hard rules,** each a named group guarded by an assumption literal:
- `PROGRAMME_CORE_c`: every compulsory course still ahead, in its own semester.
- `PROGRAMME_SLOT_slot`: exactly one course per elective slot still ahead.
- **Registration lock** (not a group, so it can never be relaxed): the current semester's registered courses are fixed until the semester ends.
- At most once per course, offered in that semester only, and prerequisites in an earlier semester.
- `CREDIT_CAP_S`: extra credits beyond the programme (None on real data).
- `TOTAL_CREDIT_CAP_S` ≤ 28 and `CONTACT_HOURS_CAP_S` ≤ 32, with fixed core load counted (ordinance 8.4(b)).
- Open-elective count ≤ `remaining_open_electives`.
- `ONE_PER_SLOT`: also counts a slot course already completed.
- Mutex pairs, and `USER_PLACE_c_Ss` for student requests.

**Objective:** a course's value is `Σ goal.weight × depth` over the unmet targets it teaches, plus 1 if it is a goal course, scaled by 100. The solver maximises `value·(n+1)·10 − (s−s₀)·10 − i`: most coverage first, then earlier semesters, then course-code order. It is deterministic: 1 worker, seed 0, deterministic time limit 5.0.

**Infeasible requests:** programme requirements are kept one by one while they fit. A deletion-filter MUS finds the student requests in conflict, and only those are dropped (`INFEASIBLE_RELAXED`, with `mus` and `dropped_requests`). An institute rule is never dropped.

The output is `MacroResult`: `semesters`, `excluded`, `self_paced` (goal topics no planned course covers, which go to the weekly self-study pool), and a `programme` report.

### 5.6 The week (`micro.build_week`), computed from current state alone

Budget = `weekly_hours_available × 60`. The current semester's courses get `academic_share` (0.60) and the goal gets the rest. Time one side doesn't use flows to the other. Repairs take at most `REPAIR_SHARE` (0.50) of their side.

Fill order:
0. **Reviews** (d017 ladder): a Proven topic whose review day has come gets one short check, ahead of everything else. There are at most 8 a week (`REVIEW_CAP_PER_WEEK`).
1. **Checks:** T3 bridge checks for completed-but-unproven topics. They hold up to 3 quick questions (one per check left), about 5 minutes each, and fit inside their course's share. Nothing may wait on a check that isn't in the week.
2–3. **Repair paths:** T2 remediation and T4 option-A gap paths, in order, within their cap. A path cut short continues next week.
4. **Lessons:** each current course gets an equal slice of the academic share (`COURSE_PATH`, each topic after its unproven prerequisites), then the goal (`GOAL_PATH`: unproven goal targets and their unproven ancestors, foundations first), then leftover repairs.

**T3 holds:** a needed topic whose nearest flagged prerequisite hasn't passed its check is `held`, unless `t3_unlock="routine"` lets it start once that prerequisite is `routine_unlocked`.

Also in the week:
- `self_study`: at most 5 outside-catalogue topics whose prerequisites are at least 0.50 likely known.
- `unverified`: topics due a check that have no question yet.
- `prereqs_first`: reorders so no block comes before its prerequisite.
- Each block is a `bundle` of items, and lessons aim for ≥ 65% active minutes.

### 5.7 Offers, coverage and standing (in compose)

- **T4 offers** (`divergence.py`): for each diverging goal target, unless the student already chose A:
  - **A, close the gap:** the baseline path, until the mean reaches 0.75 or the topic is Proven.
  - **B, pivot:** the other goal with the best fit (mean `lcb_25` over its targets), ranking last any goal that still needs the topic.
  - `details` adds path minutes, an estimate of how many strong results are still needed (simulated 0.9 scores at weight 1.8, up to 30), and the course changes B would cause (a `solve_macro` what-if).
- **Coverage** (`coverage.py`): each goal target is `via_course`, `self_paced` or `no_material`. The level is none, partial, unreviewed or full.
- **Standing** (`ordinance.standing`): `unknown` without a CGPA; `below` or `may_not_continue` under 5.0 (by earlier low semesters); `watch` under 5.5; otherwise `ok`.

### 5.8 Verify, diff, save, narrate (`_finish`)

- **`verify_plan`** checks about 40 rules (`verify.py`). It covers:
  - registration locked;
  - semesters in range, known courses, none twice, offered in that semester, CGPA, not completed, not rejected;
  - credit, total-credit and contact-hour caps;
  - prerequisites earlier; open electives; one per slot; mutex; IDE from another department; every core and slot placed;
  - week topics known and not already Proven (except reviews), resources linked;
  - minutes ≤ budget, active share ≥ 60%;
  - self-study ≤ 5, prerequisites first, T3 holds consistent, offers naming known goals, coverage honest.

  Any violation raises `PlanInvalid`. The old plan stays, and the API returns `PLAN_INVALID`.
- **`diff`** builds a `PlanDelta`: courses added, removed and moved; blocks inserted, pruned and updated; held, released, unverified; options, options withdrawn and decisions; coverage, standing; and the belief change for each topic touched (mean, lcb₂₅ and P(L) before and after, and the 90% band). Any other field that changed goes to `other_changes`, so nothing changes without showing up.
- **Save:** a new version is saved only if the plan differs. The trigger and causing event are stored with it.
- **Narrate:** `narrate(delta, llm=None)` writes the template wording at save time. The model's wording comes later from `prototype/api/explain.py` and `professor.py`, checked against the delta's facts (codes, topic ids and numbers).

---

## 6. Around the engine (`prototype/api/`)

| Module | Role for the engine |
| --- | --- |
| `diagnostic.py` | The onboarding check. It does not set belief; its answers go in as evidence. 3PL-style: `p = c + (1−c)·sigmoid(θ − b)`, `b = (d − 5.5)/2` for graph difficulty 1–10, guess floor 1/n for mcq and 1/(2ⁿ−1) for msq. A grid posterior on [−4, 4] with a Gaussian prior (sd 1.5; mean from the claim: comfortable 0.8, passed 0, a little −0.3, none −0.8). The next item is the most informative, with ties broken by a hash. It stops at 3 answers per subject, or 2 that agree, with at most 4 subjects and 8 items in all. Levels: ≥ 0.70 strong, ≤ 0.40 needs work. |
| `onboarding.py` | Builds the `StudentProfile`. `self_declared_skills` comes from claims, overwritten for checked subjects by the post-check level (strong 0.85, mixed 0.55, needs work 0.25). In v2, grades set the prior and a right answer lifts the topics below it. Then `World.add_student`. Its own note: the check gained 4.1% belief RMSE against a 20% bar, probably because 2–3 `diagnostic_quiz` answers (w = 1.2) barely move the belief. |
| `grading.py` | Server-side keys: set equality for mcq and msq, a tolerance for numeric. Its 0/100 result is the `raw_score`. |
| `mock.py` | Builds an 8-question, 20-minute mock from practised blocks. Submitting it calls `World.submit_mock` (`final_exam`). |
| `flags.py` | A flag on a generated question holds its answers out of evidence until cleared (`P1Store.replay`). |
| `strength.py` | Reads the projected mean into bands: ≥ 0.75 strong, 0.55 holding, 0.35 fading, else refresh. `ready_next` lists goal topics whose prerequisites are known (Proven or `lcb_25 ≥ 0.70`). |
| `simulator.py` | Persona students (steady, away, fast guesser, slow, struggling, strong, crammer, overclaimer) with a hidden ability per topic. `p = 0.25 + 0.75·sigmoid(7(a − dn))`, with learning on practice and exponential forgetting. Their answers go through `submit_block`. |
| `timemachine.py` | Runs throwaway copies of students forward ≤ 60 days and checks the engine against hidden ability: false proven (< 0.5), wheel-spin (≥ 4 tries with no run of 3), a version with no reason, a Proven topic planned again, over hours, guilt words. Presets: not studying, slow, revision, repeats, hints and guesses, strong and honest, overclaimer. |
| `behaviour.py`, `progress.py` | Event capture (`p1_events`, `p1_sessions`) and points or streaks. They don't feed belief yet (Part 4, P0 and P2, are proposals). |
| `programmes.py` | Per-programme views of the merged graph, plus the `keep_active` week wrapper. |

---

## 7. Where 1.1's copy differs from `wbs/5.1-research`

`experiments/prototype_1` has drifted between the two branches (`git diff origin/wbs/2.5-prototype-1-1 HEAD -- experiments/prototype_1`):

| On 5.1 only (yours, not in 1.1) | On 1.1 only (not on 5.1) |
| --- | --- |
| `i502` preset: `struggle_rule="wheel_spin_course"` (wheel-spin counted over a current course's topics), `review_fail="practising"` (a failed due review un-proves the topic and resets Elo and passes), `review_pick="fresh"` | Registration lock: `Buddy.register()` after the first plan, a hard CP-SAT constraint, a `verify` rule, and `reject_course` refusing registered courses |
| `Buddy._unit()` passes course-unit states to `triggers.struggling` | `candidates` always includes registered courses |
| `reject_course` refuses backlog cores too; a rejection never removes a compulsory course | `reject_course` refuses a course in `programme.required` |
| New `review_fail`/`review_pick` keys in both older presets | |
| `fuzz_macro.py`, `kg3_count.py`, `viewer_build.py`, `test_i502.py`, `test_fuzz_macro.py` | |

Merging needs both sides: the registration lock comes from 1.1 and the `i502` rules from 5.1.

Not in 1.1 at all:
- `engine/` (`fsrs.py`, `review.py`, `review_log.py`, `personal.py`, `next_step.py`, `diagnose.py`);
- `experiments/prototype_2/` (IRT + FSRS mastery and calibration on Postgres).

1.1 still stores engine state in SQLite. Its graph comes from Postgres, but beliefs and plans don't.

---

## 8. Known gaps and open items that touch stream 5

From the prototype 1.1 plan docs (`docs/architecture/prototype-1-1-*.md` on that branch):

- **The preset.** Moving 1.1 to `i502` is open for tech-pm. The "3 of 3 right → 0.54" issue under `d017` is a fixed `ELO_K` of 0.4. The proposed fix is a step that shrinks as answers grow (D019 option 3, about half a day in `kt_engine`).
- **The review ladder has no consumer.** It sets `next_review_day`, and step 0 of the week plans the review, but T11 (review due) and the 8-a-week rule as a trigger are not built. Proposed triggers for tech-2: T8 slow but right, T9 drifting away, T10 exam coming, T11 review due.
- **Calibration is empty.** `Calibration()` defaults, so item difficulty is 0 everywhere and `cohort_mean` is 0.75.
- **Numbers marked assumed** (`settings.ASSUMED`): academic share 0.60, 1.8 min/mark, repair share 0.50, lesson active 0.65, γ attempts 0.15, γ time 0.10, V7 floor 0.30 and half-life 60 d (the simulator's own numbers), Elo K 0.4, proof level 0.85.
- **Normaliser asks** (Part 4, P2): personal pace scaling before the slow and rapid cuts, a per-question rapid-guess cut, and `1/k` weight for the k-th repeat of an item. 1.1 bridges these with adapters until stream 5 lands them.
- **Onboarding signal is weak:** `diagnostic_quiz` w = 1.2 moves belief too little to meet E1's bar.
- **One world per programme (C0):** a Mechanical student with a software goal is planned on CSE courses. It stays after core by default and needs about 2 days in `make_world`.
- **FSRS and the per-student scale** stay in shadow: they did not beat the ladder on simulated students (I-505).

---

## 9. File map

| Concern | File (on `wbs/2.5-prototype-1-1`) |
| --- | --- |
| Seam, World, P1Store | `prototype/api/engine.py` |
| Settings and presets | `experiments/prototype_1/settings.py`, `prototype/api/config.py` |
| Belief | `experiments/prototype_1/kt_engine.py`, `kt_variants.py`, `stats.py` |
| Evidence weights | `experiments/prototype_1/normalizer.py` |
| Log and replay | `experiments/prototype_1/event_store.py` |
| Triggers | `experiments/prototype_1/triggers.py` |
| Orchestration and diff | `experiments/prototype_1/orchestrator.py` |
| Semester solver | `experiments/prototype_1/macro.py` |
| Week, remediation | `experiments/prototype_1/micro.py` |
| T4 offers | `experiments/prototype_1/divergence.py` |
| Verify | `experiments/prototype_1/verify.py` |
| Coverage, standing, rules | `coverage.py`, `ordinance.py`, `rules.py` |
| Narration | `experiments/prototype_1/narrate.py` |
| Graph | `experiments/prototype_1/graph.py`, `realdata.py`, `prototype/api/pg_graph.py`, `goal_graphs.py`, `programmes.py` |
