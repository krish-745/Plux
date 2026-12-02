# Prototype 2: onboarding, the diagnostic and the first plan (build plan, tech-2, 2026-11-19)

Status: **built on 19 Nov (steps 1–11), except week 1 (7.2), which waits for the planner step.** Section 12 says what the build settled and where the code differs from the plan; section 13 has the first evaluation. The design came from 18–19 Nov (the earlier version of this file, commit `9e50056`).

Read with `ARCHITECTURE.md` (the engine this sits on) and `docs/product/systems.md` 8.6 (the product's onboarding steps, ONB-01 to ONB-21).

---

## 0. Ground rules

- **Prototype 2 is its own core loop.** It imports nothing from `experiments/prototype_1` and is never wired into prototype 1. Onboarding, the diagnostic and the first plan are built inside `experiments/prototype_2`.
- **Everything lives in Postgres,** the graph included. No JSON graph, no SQLite.
- **Only tested answers make a skill Proven** (PS 7, CARD-09). Grades, claims, the programme and the graph may set where a skill starts and what to ask first. They never prove anything.
- **Every profile item records its source and is weighed by its reliability** (PS 2.2). Grades and assessments are strong; what the student says is weak.
- **Raw facts are stored, never computed guesses,** so a rule change recomputes everything and replay stays exact.
- **Same student, same answers, same result,** replay included. Ties are broken by a fixed hash, never at random.

---

## 1. The flow, end to end

```
 Stage A (about 3 minutes, ONB-01)
 ┌───────────────────────────────────────────────────────────────────────────────────────────┐
 │ 1 create student   2 save raw facts       3 diagnostic loop                  4 first plan   │
 │   p2_student         programme, semester    pick question (section 5)          skill map     │
 │                      goals, claims, grades  answer → normal answer path        week 1        │
 │                      hours, constraints     (section 3) + onboarding tag       reveal        │
 │                                             stop rule                                        │
 └───────────────────────────────────────────────────────────────────────────────────────────┘
          │ raw facts                │ answers in p2_answer_log            │ reads Engine.read only
          ▼                          ▼                                      ▼
   starting guess (section 4)  →  skill state on first answer  →  planner input (section 7)
   worked out when needed,
   written only at a skill's first real answer
```

Stage B (ONB-12 to ONB-16: grades, constraints, longer goals, late joiners) adds raw facts later. Because starting guesses are worked out from raw facts when needed, a skill that has no answer yet picks up the new facts at once, with no migration. A skill that already has answers keeps its own state.

---

## 2. Stage A: what is saved

| Fact | Where | Source tag | Used by |
| --- | --- | --- | --- |
| Student | `p2_student` (exists) | | everything |
| Programme, year, semester (ONB-03) | `p2_student_profile` (new) | `you_said` | the programme rule (4.4), the planner |
| Goals, up to three, one marked leading (ONB-04) | `p2_goal` (new) | `you_said` | target skills through `needs` edges; the diagnostic's pool |
| Claims, per subject or skill, with a level (ONB-06, ONB-11) | `p2_claim` (new) | `you_said` | the diagnostic's order (5.2); the starting guess only if the product lead agrees (4.6) |
| Course grades (ONB-13, Stage A or B) | `p2_course_grade` (exists) | `record` or `you_said` (new column) | the starting guess (4.2) |
| Hours a week, session length, constraints (ONB-08, ONB-14) | `p2_student_profile` (new) | `you_said` | the planner only; never mastery |

The graph has `needs` edges for the software engineer and AI engineer goals only. For any other goal, the diagnostic falls back to the programme's current and next-semester courses, and the reveal says the goal has no skill map yet.

---

## 3. One answer: the normal path, with two additions

Onboarding answers take the same path as every later answer (`Engine.on_event`). There is no separate onboarding belief and no double counting.

1. Question difficulty and tags (`item_params`, `KG.tags`), as built.
2. If the skill has no state, its starting guess is worked out (section 4) and saved now, at its first real answer.
3. Ability update (`belief.update`) and the FSRS card (`memory`), as built.
4. Status rules (`mastery`), as built. Proven needs two different questions passed, the cautious estimate ≥ 0.80, and the latest answer not a miss.
5. One log row per skill.

New, small:

- **"I haven't covered this"** (`AnswerEvent.not_covered`): a miss at full weight (time and hints ignored), with the guessing floor c set to 0 for that answer, so a skipped MCQ isn't read as a lucky guess. FSRS grade Again. Never a rapid guess.
- **Context tag** (`AnswerEvent.context`: `onboarding` or `practice`; a new `p2_answer_log.context` column). Reports, the evaluation and the nightly fits can then tell onboarding answers apart. It does not change the maths.

---

## 4. The starting guess (replaces today's `prior.py`)

### 4.1 Why it changes

Today's rule picks one source (the best grade, else the prerequisites' mean, else nothing), with magic numbers (0.5, 0.375, 0.55, 0.002, 1.2). It ignores how deeply a course teaches the skill, throws away the other sources, mixes skills of different difficulty, and forgets twice (a straight line before the first answer, then FSRS after, against `ARCHITECTURE.md` 5.5). None of it learns from data.

### 4.2 The rule: one typical-student start, plus pulls

Work on **relative ability** r = θ − b_ref, so skills of different difficulty can be compared and combined.

**Start (nothing known):** r ~ N(μ_pop, σ_pop²). Then θ₀ = b_ref + μ_pop and var₀ = σ_pop². σ_pop² is also the ceiling on fog everywhere.

**Each source i** gives what r would be from that source alone, a mean mᵢ and fog vᵢ, both worked out from the same start.

**Combine** them as independent pulls on the start (precision-weighted):

```
P   = 1/σ_pop² + Σᵢ (1/vᵢ − 1/σ_pop²)
r₀  = ( μ_pop/σ_pop² + Σᵢ (mᵢ/vᵢ − μ_pop/σ_pop²) ) / P
var₀ = max(1/P, var_floor_prior)
```

`var_floor_prior` is the cap: many correlated weak sources can't add up to more certainty than one strong test gives. For an untested skill it is also the minimum fog the spreading safety rule needs (section 6).

### 4.3 The sources

| Source | mᵢ (relative ability) | vᵢ (fog) | Numbers (all in `p2_config`) |
| --- | --- | --- | --- |
| Course grade g in a course that teaches the skill at depth δ | μ_pop + ρ·σ_pop·z(g), with ρ = ρ_grade·δ | σ_pop²·(1 − ρ²) | ρ_grade; z(g) = (g − ḡ)/s_g from the course's grade spread, else one institute-wide ḡ, s_g |
| Several grades | one pull each, combined with the cap | | |
| An earlier compulsory course, grade unknown (programme rule) | the grade pull with z = z̄_pass, the mean z of students who passed | widened by the spread among passers; the pull is scaled by π_taken | z̄_pass (default from a 90% pass rate, about +0.2), π_taken 0.9 |
| A prerequisite p with a tested state (r_p, v_p) | one-way: μ_pop + ρ·(r_p − μ_pop), with ρ = ρ_pre_down when r_p < μ_pop and ρ_pre_up when above | σ_pop²·(1 − ρ²) + ρ²·v_p | ρ_pre_down > ρ_pre_up: a weak basic says a lot, a strong one little |
| The student's own level, per area, else overall (4.7) | μ_pop + ρ_self·(ℓ − μ_pop) | σ_pop²·(1 − ρ_self²) | n₀, ρ_self_area, ρ_self_all |
| Onboarding spreading (6.1) | from tested dependents and prerequisites | | ρ_spread_up, ρ_spread_down, fade per hop |
| A claim (only after the product lead's yes) | μ_claim[level] | v_claim[level] | per level. Start: confident +0.5 wide, rusty 0, never studied −1.0 narrower |

### 4.4 The programme rule

From the programme, year and semester, every compulsory course of an earlier semester (`kg_courses`, Core, `semester` < current) counts as **probably passed, grade unknown**. It is worked out when needed and never stored as a grade. A course the student marks "not passed" (ONB-03; a backlog) is left out. A real grade, when given, replaces the assumption.

### 4.5 Forgetting before the first answer

Finishing a course is one memory event on the day it ended. A good grade starts the FSRS card at Good or Easy; a weak one at Hard. The card's stability is multiplied by the **course memory multiplier** m_course, because a semester is not one flashcard review. From then on the fog grows as after any answer: var + κ·(1 − R(t)) (`ARCHITECTURE.md` 5.5). The 0.002 per day goes.

- That card is the one the student's first real answer reviews.
- `tuner.py` must leave course-start events out of the FSRS fit. They are not real reviews.
- With several courses, the latest course end date counts.

### 4.6 Starting values, and how they get learned

| Number | Start | Meaning |
| --- | --- | --- |
| μ_pop | 0 | the typical student passes a typical question of the skill half the time |
| σ_pop | 1.0 | how much students differ on a skill |
| ρ_grade | 0.5 | how well a course grade predicts a skill it teaches fully |
| ḡ, s_g | 0.70, 0.15 | grade spread when a course's own spread is unknown |
| ρ_pre_down, ρ_pre_up | 0.6, 0.2 | prerequisite pulls |
| m_course | 1 | a course counts like this many reviews |
| var_floor_prior | 0.35 | about one strong test's worth |

Every number above is a guess with a meaning. A nightly job (`prior_fit.py`, adopt-if-better and versioned like `tuner.py` and `calibrate.py`) refits them to best predict students' **first real answers** from their starting guesses.

### 4.7 The student's own level (build step 7)

Once a student has answered anywhere, their untested skills start near **students like them**, not the typical student. This is the biggest personalisation gain in the starting guess, and it costs about a day once the combiner (step 2) exists.

- **Measure.** For each tested skill j, take the relative ability r_j = θ_j − b_ref,j, weighted by how sure we are (1/var_j).
- **Shrink toward the typical student.** The level is a precision-weighted mean of the r_j and a pseudo-count n₀ of answers at μ_pop:
  `ℓ = (n₀·μ_pop + Σ r_j / var_j) / (n₀ + Σ 1/var_j)`. With few answers, ℓ stays near μ_pop, so two lucky answers don't make a topper.
- **Per area first.** Strong at coding doesn't mean strong at maths. An area is the skill's course group; stream 4's subject or area tag, when it lands, replaces that. The area level is used when the area has tested skills. The overall level is the fallback, with a weaker pull.
- **One more pull in the combiner (4.2).** Mean `μ_pop + ρ_self·(ℓ − μ_pop)`, fog `σ_pop²·(1 − ρ_self²)`, with ρ_self_area > ρ_self_all. Both are versioned in `p2_config` and refit by the nightly job (step 10).
- **Safe by construction.** It only sets a starting point, so it can never make a skill Proven. It is worked out from the log when a skill first needs a state, so replay stays exact. It is never stored.
- **Avoid counting twice.** The level for skill k leaves out k itself and every skill already pulling on k as its own source: its tested prerequisites (4.3) and the skills its spreading comes from (6.1). Each answer then counts once in k's starting guess.

Starting values: n₀ = 5, ρ_self_area = 0.5, ρ_self_all = 0.3. All three are guesses until the nightly fit.

---

## 5. The diagnostic: which question next

### 5.1 The pool

The pool is the goal's target skills (through `needs`), plus their prerequisites up to two hops. For several goals, the leading goal comes first; with none leading, the goals take turns. For a goal with no `needs` edges, the pool is the skills of the current and next semester's courses.

### 5.2 The pick

1. **Skill:** the pool skill with the largest goal-weighted fog, w_goal × var_eff. Ties go to claimed skills first (to catch overclaimers early), then by a fixed hash. At most two questions per skill area (a course), so the whole goal is covered.
2. **Question:** on that skill, a quick format only (mcq, msq, short, numeric), not asked before. It is the one with the most information at the current θ (3PL Fisher information, the `belief.grad_info` already built). Ties are broken by a hash of (student, question).
3. **"I haven't covered this"** is always offered (section 3).

### 5.3 When to stop

The first of these ends the check:
- every pool skill's fog is under the stop bar (0.65);
- the question cap is reached;
- the time cap is reached;
- no question is left.

One question removes at most about a sixth of a skill's fog with these settings. Two questions take a skill from 1.5 to about 1.0, so with a whole goal the cap ends the check, not the fog bar. **The honest promise is a rough map of the goal,** sharpened later through practice and placement questions (ONB-18).

**Default caps: 12 questions or 10 minutes** (ONB-21). **This needs the product lead:** ONB-07 says Stage A keeps "the two adaptive questions", and ONB-19 says never more than three assessment questions in a row outside the Board. The caps are `p2_config` values, so the call changes a number, not the code. Until the product lead decides, we build the 12-question form, which is also the one ONB-20's "find my gaps" needs.

### 5.4 Reuse later

The same picker, with other settings, serves:
- placement questions on first meeting a card (ONB-18: 2–3 questions, one skill);
- "find my gaps" (ONB-20: about 10 questions);
- reviews.

For practice, the target is a 75–80% chance of a right answer, not the most information.

---

## 6. Spreading answers along prerequisites

### 6.1 What we build: the one-way rule (3a), as pulls in the starting guess

During onboarding:
- a right answer on skill k pulls up the prerequisites of k that are **still untested**;
- a wrong answer or "haven't covered" pulls down the **untested** skills built on k.

Each such answer reaches the untested skill as a **down-weighted answer on that skill's own scale**: the same right or wrong, at the question's difficulty relative to its own skill, with weight w × ρ_spread_up (or ρ_spread_down) × `fade^(hops−1)`, stopping at 3 hops, and no learning noise. They are applied to the combined start from section 4, and the fog floor is applied again after them. The reverse directions don't pull. On screen it reads simply: "you passed recursion, so we gave you credit for loops".

Why as pulls in the starting guess:
- **Replay stays exact.** The pulls are worked out from the log when a skill first needs a state, never stored.
- **The safety rules come free.** An untested skill keeps at least `var_floor_prior` of fog, and spreading can never make a skill Proven, because only a skill's own answers count toward Proven.
- **Spreading stops once a skill has its own answer.** From then on each skill moves only on its own answers.
- Only answers tagged `onboarding` spread. Widening this to every answer is a later call, made on the evaluation.

### 6.2 What we keep as an evaluation arm only: the graph model (3b)

Each skill's relative ability is tied to its neighbours by one-way, distance-faded links, updated in closed form after each answer. It is built in the evaluation harness only. It replaces 3a in the product only if it wins in section 9 by enough to be worth being harder to explain.

---

## 7. From the diagnostic to the first plan

The diagnostic hands over one thing: `Engine.read` for every pool skill (status, mastery, cautious, fog, prior source). No planner reads raw answers.

### 7.1 The skill map

Each goal skill is sorted into one group by these rules (all thresholds in `p2_config`):

| Group | Rule | In the plan |
| --- | --- | --- |
| **Proven** | status `proven` (only from real answers) | skipped; reviews when FSRS says due |
| **Probably known** | cautious ≥ 0.70, not proven | a short placement check when the student reaches it (ONB-18). Never skipped untested |
| **Ready to learn** (the frontier) | not known, and every prerequisite Proven or Probably known | week 1 starts here |
| **Locked** | a prerequisite still Ready or Locked | later, in prerequisite order |

The reveal (ONB-10): "You're N skills from {goal}", where N = Ready + Locked. One hand per goal. Claims show as outlines until tested (ONB-06).

### 7.2 Week 1 (the planner step, built when tech-2 gives that step)

- Frontier first, ordered by goal weight, then prerequisite depth, then id.
- Practice at about a 75–80% chance of a right answer (5.4's practice setting).
- Placement checks for the Probably-known skills that sit in front of the frontier.
- The week is sized by hours a week and session length. The [semester planner](SEMESTER_PLANNING.md) uses the student’s curriculum and semester constraints.
- Every item names its reason (frontier, check, review), so the explanation step can word it.

### 7.3 Interface for the planner step

```python
skill_map(conn, student_id, now) -> SkillMap        # groups, each with Views and the reason
first_week(conn, student_id, now) -> WeekPlan       # planner step; reads skill_map only
```

Both write nothing except the saved plan version. Replay of the answers gives the same map and the same week.

---

## 8. Build order (each step: check first, then code, then green)

| # | Step | Check written first | Files |
| --- | --- | --- | --- |
| 1 | Raw-fact tables and `context`, `not_covered` | migration re-runs; replay equals live with both flags | `schema.sql`, `store.py`, `evidence.py` |
| 2 | Combiner with "nothing known" and grades (4.2, 4.3) | one grade reproduces the conditional normal; several grades never beat `var_floor_prior`; depth 0 changes nothing | `prior.py`, `config.py` |
| 3 | Course memory event (4.5) | fog grows with time since the course through FSRS only; tuner excludes course starts | `prior.py`, `memory.py`, `tuner.py` |
| 4 | Programme rule and one-way prerequisites (4.4, 4.3) | a backlog course is left out; a weak prerequisite pulls down more than a strong one pulls up | `prior.py`, `store.py` |
| 5 | Question picker and stop rule (5) | same answers, same questions; caps respected; at most 2 per area; quick formats only | `diagnostic.py` (new) |
| 6 | Spreading 3a (6.1) | never Proven; minimum fog kept; stops once the skill has its own answer; replay equals live | `prior.py`, `diagnostic.py` |
| 7 | The student's own level, per area and overall (4.7) | no tested answers, no pull; a few lucky answers barely move it; an area level wins over the overall one; never proves; replay equals live | `prior.py`, `config.py` |
| 8 | Skill map and reveal (7.1) | groups match the rules on fixed cases; Probably known never skipped | `plan_input.py` (new) |
| 9 | Evaluation harness (9) | runs end to end on the two cohorts, deterministic per seed; includes an arm with and without step 7 | `eval_onboarding.py` (new) |
| 10 | Nightly prior fit (4.6) | adopt-if-better on held-out first answers; a new version, never an edit | `prior_fit.py` (new) |
| 11 | Claims as a pull (4.3) | only after the product lead's yes; never proves; an overclaimer corrected in 2–3 answers | `prior.py` |
| — | Week 1 (7.2) | with the planner step | planner files |

Steps 1–8 make onboarding work end to end up to the skill map, with the student's own level included. Step 9 decides what stays. After each step, `ARCHITECTURE.md` 5.3 is updated to match the code.

---

## 9. How we tell it works

One evaluation harness in `prototype_2`, on Postgres.

**Made-up students** with a known true ability per skill, on prototype 2's scale, answering through the same 3PL curve. Two cohorts: one whose ability follows the prerequisite graph, and one whose doesn't, so spreading can't win only because students were built that way. They include overclaimers, underclaimers and pure guessers.

**Arms, stacked, on the same students, seeds and question budget:**
1. today's `prior.py`, against the new combiner, against strongest-source-only;
2. + the picker;
3. + 3a, or + 3b.

**Measures:**
- accuracy on every goal skill after 0, 4, 8 and 12 questions, split into tested and untested skills;
- honest fog: does "75% sure" come true about 75% of the time;
- right groups: the skill map from the estimates against the map from true ability;
- cost in questions and minutes.

**Hard checks for every arm:**
- no untested skill is Proven;
- no pure guesser is Proven;
- overclaimers and underclaimers are corrected within 2–3 answers;
- same answers give the same result, replay included.

Made-up students show the machinery works, not that real students learn. The real test is a pilot: do onboarding's estimates predict students' next real answers? Those answers are also the data step 10 fits on.

---

## 10. Decided here (defaults), and what still needs a yes

| Item | Default in this plan | Who can change it |
| --- | --- | --- |
| Approaches stack: starting guess, then picker, then spreading | built in that order | tech-2 |
| 3a or 3b | 3a in the product; 3b as an evaluation arm only | the evaluation (9) |
| Spreading on onboarding answers only | yes | the evaluation (9) |
| The student's own level (4.7) | in the product from step 7, per area first; it stays if it predicts first answers better than without it | the evaluation (9) |
| Neural or RL question selection (BOBCAT, NCAT) | rejected: needs large answer logs we don't have | — |
| Claims pull the starting guess | **no**: claims only order the questions, until the product lead says yes | product lead |
| Stage A size: 12 questions or 10 minutes, against ONB-07's two questions and ONB-19's three in a row | 12 / 10 min, as config | product lead |
| "I haven't covered this" outside onboarding | offered in onboarding only | product lead |
| What the reveal shows | "You're N skills from {goal}", N = Ready + Locked | product lead |
| The Proven rule, and FSRS in place of the ladder (D017, D019) | unchanged from `ARCHITECTURE.md` | tech lead and tech-pm |

## 11. What we dropped from the outside analysis (18 Nov), and why

- **"6–12 questions map the whole goal."** One question removes at most about a sixth of a skill's fog here; the cap ends the check, not the fog bar (5.3).
- **A two-way graph model.** Prerequisites work one way (6.1, 6.2).
- **Tying raw abilities.** That drags hard skills toward easy ones; we tie relative abilities (4.2).
- **Two belief systems at once.** We use one engine, and spreading enters only as pulls on untested skills (6.1).
- **Edits to prototype 1's `adapter.py` and `micro.py`.** Out: prototype 2 is independent.
- **Its numbers** ("clears the 20% bar", "3–5× coverage", "< 2 ms"). Claims, not measurements; section 9 measures ours.
- **Its stage 5, the first plan.** It needed planners we don't have. Section 7 defines the hand-off instead.

---

## 12. What the build settled (19 Nov)

| Plan line | In the code | Why |
| --- | --- | --- |
| Fog ceiling σ_pop² against the engine's `var_max` 1.5 | `var_max` is now 1.0 = σ_pop², and the nightly fit keeps them tied | One ceiling everywhere (4.2). A student with an old grade can no longer look foggier than one with nothing |
| Course depth δ "from the graph" | `depth_default` 1.0 for every course | The graph has no teaching depth yet. When stream 4 adds one, it replaces this number |
| Spreading as "extra sources in the combiner" | Down-weighted answers on the untested skill, after the combiner (6.1) | The same one-way rule, but each answer keeps its own difficulty and guessing floor, which a Gaussian pull would lose |
| An area is "the skill's course group" | Two skills share an area when they share any course; the diagnostic counts a skill's first course by id | `kg_skill_canonical` skills can sit in several courses. Stream 4's 26 `area` nodes cover only 131 of 673 topics, so courses are the fuller grouping today |
| Raw facts | Every fact carries `recorded_at`; a starting guess uses only facts recorded by then. A grade with no `recorded_at` counts from the day the course ended | Replay stays exact when Stage B adds a fact after a skill already has answers |
| Course memory (4.5) | The latest graded course that teaches the skill starts the card. An earlier compulsory course with no grade starts none | No end date is known for it |
| The tuner leaves course cards out | Cards whose first logged review was on a course card are dropped from the FSRS fit (`p2_answer_log.fsrs_from_course`) | FSRS's fit assumes a card starts at its first logged review |
| `y`, `weight`, `a`, `b`, `c` in the log | Now `double precision` | Spreading reads them back, and replay must match live to the last bit |
| `prior_mode` | `combined` (live), `strongest` and `legacy` (evaluation arms only) | Section 9's comparisons run on the real engine |

**Files:** `prior.py` (rewritten), `config.py`, `evidence.py`, `engine.py` (`StudentContext`, `read_many`, `ReplayCache`), `store.py` (facts, graph maps), `schema.sql`, `tuner.py`, plus new `diagnostic.py`, `onboarding.py` (Stage A, skill map, reveal), `prior_fit.py` and `eval_onboarding.py`. Tests: `tests/test_prior.py`, `tests/test_onboarding.py`, `tests/test_prior_fit.py`. The suite is 94 tests, all on Postgres.

**Speed on the real graph:** the first pick for a goal takes about 1 s (it loads the graph maps once), each later pick about 0.02 s, and a whole goal's skill map about 0.9 s.

## 13. First evaluation (19 Nov, made-up students only)

`python -m experiments.prototype_2.eval_onboarding --students 24 --skills 300` (seed 7, software engineer goal, 300 of its skills measured, 12 questions). Error is RMSE of relative ability over the measured skills. Lower is better.

| Arm | Graph cohort @0 | @12 | Tested @12 | Free cohort @0 | @12 | Tested @12 |
| --- | --- | --- | --- | --- | --- | --- |
| legacy + random order | 0.905 | 0.926 | 0.984 | 0.818 | 0.857 | 0.750 |
| strongest source + random | 0.891 | 0.890 | 0.870 | 0.794 | 0.793 | 0.712 |
| combined + random | 0.891 | 0.890 | 0.868 | 0.794 | 0.793 | 0.712 |
| + picker | 0.891 | 0.888 | 0.830 | 0.794 | 0.793 | 0.640 |
| + 3a spreading | 0.891 | 0.887 | 0.810 | 0.794 | 0.793 | 0.628 |
| **+ own level (the product)** | 0.891 | **0.859** | **0.771** | 0.794 | **0.780** | **0.613** |
| + 3b (instead of 3a) | 0.891 | 0.886 | 0.830 | 0.794 | 0.794 | 0.640 |

What it says:
- **The old rule gets worse as answers come in.** Its prerequisite pull averages raw θ across skills of different difficulty. The new combiner starts better and never drifts.
- **Combined and strongest-only are equal here,** because these students have at most one graded course per skill. They will differ once students have several grades.
- **The picker helps the skills it asks about** (tested error 0.87 → 0.83 and 0.71 → 0.64). 12 questions over a 1,300-skill goal barely move whole-goal error, as section 5.3 said.
- **3a helps a little on the graph cohort and not on the free one,** which is what an honest graph method should do. 3b is no better than 3a, so 3a stays.
- **The student's own level is the biggest gain,** on both cohorts (whole goal 0.888 → 0.859, tested 0.810 → 0.771).
- **The 75% band holds about 70–72% of true values,** so the fog is slightly too narrow. The nightly fit (σ_pop) is where that gets corrected.
- **Hard checks pass in every arm:** no untested skill Proven, no guesser Proven, replay equals live. The overclaimer check is mostly empty, because the 12 questions rarely land on the overclaimed weak skills. It needs a targeted case before it means anything.

## 14. Open after the build

| Item | Who |
| --- | --- |
| **The reveal reads "You're 1297 skills from Software engineer."** The goal has 1,906 `needs` skills with weights 0.2 to 1.0. Default to propose: count only skills with weight ≥ 0.6, or one per topic | Product lead, with tech-1 (graph) |
| Stage A size (5.3), claims pulling (4.3), "haven't covered" outside onboarding | Product lead (unchanged from section 10) |
| A targeted overclaimer case in the evaluation (claim, then ask that skill) | tech-2 |
| Week 1 (7.2) | The planner step |

