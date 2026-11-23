# Prototype 2: state and mastery engine (tech-2, 2026-11-17)

Replaces prototype 1's hard-coded belief buckets, Elo proof number and review ladder with one Bayesian IRT ability per topic, coupled with FSRS-6 memory. Status: built (2026-11-17), see `README.md`; section 11 lists what the build settled. Every input and all state live in Postgres.

FSRS-6 starts on its stock weights and is tuned later on real answers. Simulator results (T020, E6) are not used to choose between designs; tests here check behaviour, not scores.

## 1. What it replaces

| Today (prototype 1) | Prototype 2 |
| --- | --- |
| `normalizer.py`: signal-type weights, `exp()` penalties, scores as 0 to 1 | Evidence step: each answer becomes right/wrong plus a weight |
| Beta belief buckets plus the HMM `p_mastery` | One ability per topic: a mean θ and an uncertainty σ² |
| Elo `elo_theta` plus the V7 gate or bar + Elo | One Proven rule on the cautious ability, plus CARD-09 |
| `calibrate()` item difficulty (0 for everything) | Question difficulty from Postgres (`kg_questions.difficulty`) |
| `FORGET_RATE` 0.002/day and the 1, 3, 7 … ladder | FSRS-6 memory per topic (D, S, R), which sets review dates and widens σ² as you forget |

## 2. State per (student, topic)

```
mastery:  theta, var                     # how good you are, and how unsure we are
memory:   fsrs_S, fsrs_D, last_review_at # FSRS-6 stability, difficulty, last review day
proof:    passed_items[], last_was_miss, n_answers
status:   new | practising | proven | due
due_at, updated_at, engine_version
```

## 3. Data in Postgres

Read (stream 4's KG):
- `kg_questions`: `difficulty` (1 to 10) and `format` (MCQ, multi-select, numeric, open).
- `tests` edges, question to topic, with weights.
- `requires` edges, for prerequisites.
- Topics, mapped to their courses.

Written (new tables, stream 5):

| Table | Holds |
| --- | --- |
| `p2_topic_state` | The block in section 2, one row per student and topic |
| `p2_answer_log` | Append-only, one row per answer: question, topic, right/wrong, hints, time, attempt, weight; θ and σ² before and after; R at that moment; the FSRS grade; due date before and after. This is T028's log. |
| `p2_fsrs_params` | Versioned sets of the 21 FSRS-6 weights; one is marked active. Starts with the stock defaults. |
| `p2_config` | Versioned constants (section 7), so every result traces to the settings it ran with |

## 4. Modules (`experiments/prototype_2/`)

```
item_params.py   question -> (a, b, c)
evidence.py      one event -> list of observations (topic, y, weight)
prior.py         starting theta, var for a topic
belief.py        the ability update (weighted 3PL, one step)
memory.py        FSRS-6 wrapper (reuses engine/fsrs.py)
mastery.py       status rules: Proven, Due, back to Practising
engine.py        on_answer(), read_state(): the only public entry points
tuner.py         batch re-fit of FSRS weights with the adopt-if-better check
store.py         Postgres reads and writes
```

## 5. How each part works

### 5.1 Question parameters (`item_params.py`)
- Difficulty: the question's b in the active question version (section 12). Its starting value is b = (difficulty − 5.5) / 1.5, so ranks 1 to 10 become about −3 to +3.
- Guessing floor c by format: MCQ 0.25, multi-select 0.10, numeric or open 0.02.
- Discrimination a: 1.0 for all to start.
- Topic reference difficulty b_ref: the median b of the topic's questions; with none, the course median, then the overall median (0).

### 5.2 Evidence (`evidence.py`)
- Each answer becomes y = 1 (right) or 0 (wrong). No in-between scores.
- Weight w = 0.7^hints × time factor × tag weight. The time factor is 1, dropping gently when the answer took much longer than expected. The tag weight is the question-to-topic weight from the KG.
- Rapid guess (very fast and wrong): w = 0, dropped.
- Only the first attempt counts. Retries are practice and do not change ability.
- A question tagged to three topics gives three observations, one per topic.
- Total scores (exam, assignment, project): k right out of n becomes k right and n − k wrong answers at the paper's median difficulty, each weighted by 1/n × the paper's weight.
- Module completion is never evidence.

Hints lower the weight w, never a. Lowering a flattens the curve, so a strong student's hinted right answer would move θ more than an unhinted one.

### 5.3 Starting point (`prior.py`)
Replaced on 19 Nov by the starting guess in `ONBOARDING.md` 4: a typical-student start (θ₀ = b_ref + μ_pop, var₀ = σ_pop² = 1.0) plus precision-weighted pulls from grades, earlier compulsory courses, tested prerequisites (one-way) and the student's own level, then onboarding spreading. A finished course starts the skill's FSRS card, so forgetting before the first answer is counted through FSRS only. The old rule (below) is kept as `prior_mode = "legacy"` for the evaluation only.
- Course grade g: θ₀ = logit(0.5g + 0.375) + b_ref. var₀ = 0.55, growing by 0.002 per day since the course, capped at 1.5.
- No grade, but prerequisites have estimates: θ₀ = mean θ of the prerequisites, var₀ = 1.2.
- Nothing known: θ₀ = b_ref, var₀ = 1.5.

### 5.4 Ability update (`belief.py`)

For one observation (y, w) on a question (a, b, c):

```
var  = min(1.5, var_eff + 0.045)                       # process noise: you may have learned
L    = sigmoid(a (theta - b));  P = c + (1 - c) L       # chance of a right answer
grad = w a (y - P) (1 - c) L (1 - L) / (P (1 - P))
info = w a² (1 - c)² L² (1 - L)² / (P (1 - P))
var  = 1 / (1/var + info)
theta = theta + var * grad          # repeat these 4 lines 2-3 times (Newton), fixed count
```

`var_eff` is the uncertainty with forgetting added in (5.5). Forgetting is counted once, through FSRS; there is no separate per-day noise term.

### 5.5 Memory (`memory.py`, FSRS-6)
- The card starts at the topic's first assessed answer.
- The first answer each day on a topic is an FSRS review; later answers that day only update ability.
- Grade: wrong is Again; right with hints or slow is Hard; right is Good; right, fast, on a question harder than θ is Easy.
- Recall: R(t) = (1 + factor · t / S)^(−decay), with decay = w20 from the active weights (FSRS-6, not the FSRS-5 constants 19/81 and 0.5).
- Coupling, worked out when read and never stored: var_eff = min(1.5, var + 1.0 × (1 − R(t))). Forgetting makes us less sure; it does not lower θ.
- Next review: the FSRS interval at desired retention 0.90 sets `due_at`.

### 5.6 Status (`mastery.py`)

```
new  -> practising        first answer
practising -> proven      sigmoid(a_ref (theta - 0.674 sqrt(var_eff) - b_ref)) >= 0.80
                          AND >= 2 different questions passed AND latest answer not a miss
proven -> due             today >= due_at
due -> proven             review passed: FSRS updates S, new due_at
due -> practising         review failed
```

Proven stays Proven until a due review fails. Time alone never removes Proven; it only makes the topic due.

### 5.7 Tuning (`tuner.py`)
- A batch job (for example nightly) once `p2_answer_log` has enough reviews; never on each answer.
- Fits the 21 FSRS-6 weights on pooled answers, then the per-student scale (`engine/personal.py`).
- A new set goes live only if it predicts held-out answers better than the active set (`engine/fsrs.py` `adopt_if_better`); it becomes a new active row in `p2_fsrs_params`.
- Later: question difficulty b can be nudged from real answers the same way, slowly and in batches.

## 6. One answer, start to finish

1. Load the topic states for the question's topics and the question's (a, b, c) from Postgres.
2. Turn the event into observations (y, w per topic).
3. For each topic: work out var_eff from FSRS, add process noise, run the ability update, apply the FSRS review if it is the first answer today, then the status rules.
4. Write the new state and one log row per topic, in one transaction.
5. Return the new state and status changes to the orchestrator.

Reading a topic without a new answer (screen, planner) works out var_eff, cautious mastery and whether it is due from the stored state and today's date. Nothing is written.

## 7. Starting constants (all in `p2_config`, none fitted yet)

| Constant | Value | Why |
| --- | --- | --- |
| Difficulty mapping | (d − 5.5) / 1.5 | Spreads ranks 1 to 10 over ±3 |
| a | 1.0 | No data to fit it |
| c | 0.25 / 0.10 / 0.02 | Chance of guessing right, by format |
| Hint factor | 0.7 per hint | Hints slow proof, never block it |
| Process noise | 0.045 per answer | Lets it follow a learning student |
| Prior widening | 0.002 per day, cap 1.5 | An old grade counts less |
| Forgetting coupling κ | 1.0 | Full forgetting brings var back near the cap |
| Proven bar | 0.80 at the 75% cautious edge | Close to D017's 0.85 |
| Desired retention | 0.90 | FSRS default |
| Starting-guess uncertainty `item_var0` | 1.0 | An AI-rated difficulty is a guess, so early answers can move it (section 12) |
| Calibration Newton steps `item_newton_steps` | 5 | Enough to settle on a question's difficulty; a fixed count keeps runs deterministic |
| Largest move per run `item_max_shift` | 1.5 | A speed limit for bad nights: a quarter of the −3 to +3 scale (section 12) |

## 8. Tests (all on Postgres)

- Behaviour: a hinted student still reaches Proven; a pure guesser never does; a 0.9 grade needs fewer answers than no grade; forgetting never removes Proven by itself; the same log always gives the same state.
- Replay: rebuilding every state from `p2_answer_log` alone matches the stored states (closes T028).

## 9. Build order

1. Tables and `store.py`, with a Postgres test fixture.
2. `item_params`, `evidence`, `prior`.
3. `belief` and `mastery`, with behaviour tests.
4. `memory` (FSRS-6 coupling) and due dates.
5. `engine.on_answer` and the replay test.
6. `tuner`, last.

## 10. Needs a yes from others

- The new Proven rule and FSRS replacing the ladder change D017 and settle D019: the tech lead and tech-pm.
- What the screen shows (one mastery number and how sure we are): the product lead.

## 11. What the build settled

- **A "topic" is a canonical leaf skill.** Mastery is tracked on skills (kg/SCHEMA.md). Duplicate skills share one state through `kg_skill_canonical`.
- **Total scores never count as FSRS reviews and never prove a skill.** They move ability only. Proof needs passes on real questions (CARD-09).
- **The new var is read at the new ability.** The Newton steps end with var = 1 / (1/var + info) at the posterior mode (Laplace). With one step, theta matches the textbook update exactly.
- **MCQ guessing floor is 1 / number of options** when the options are stored, else 0.25.
- **No foreign keys into kg_* tables.** A graph reload must never delete student state. The engine checks ids itself.
- **Each log row records the config version, FSRS version and student scale it ran with,** so `replay` rebuilds every state exactly, even after the tuner changes the weights.
- **Events must arrive in time order** per skill, and an event id already logged is ignored.

## 12. Question calibration (built 2026-11-18)

Every question needs a difficulty b. Two jobs: a starting guess, and slow correction from real answers.

**Starting guess (seed).** Stream 4's model rating (`kg_questions.difficulty`, 1 to 10) becomes b = (rank − 5.5) / 1.5 the first time the engine sees a question, and is written to `p2_item_seed`. It never changes after that: the rank is relative and shifts whenever stream 4 adds questions, and a graph reload must not undo calibration.

**Not built: zero-shot Neural IRT (an embedding model plus a trained predictor for new questions).** Reasons:
- Nothing to train it on: true difficulty only comes from real answers, and we have none. Trained on the model ratings, it would just copy them.
- Text cannot show discrimination (a); only answers can.
- The PS requires `EMBEDDING_MODEL` to be swappable; a predictor trained on one model's vectors breaks on another.
- Stream 4's model rating already is the zero-shot starting guess.

**Slow correction (`calibrate.py`, nightly batch).** Each answer is a match between a student and a question.
1. A question starts from its difficulty in the active version (or its seed) with uncertainty `item_var0`.
2. Every answer logged since the last run counts, with the student's logged ability and uncertainty. The student's uncertainty lowers what the answer says about the question: a_eff = a / sqrt(1 + π a² var / 8).
3. Fixed Newton steps on b: our 3PL likelihood times a Gaussian prior around the old b. Unsure questions move a lot, sure ones barely, never more than `item_max_shift` per run. No time noise: a question does not change, only our knowledge of it.
4. Anchor: all questions shift by one amount so the bank's mean (b − seed) is zero. Questions move against each other, never all together, so mastery keeps its meaning.
5. The result is a new numbered version (`p2_item_version`, `p2_item_param`: every question's b, uncertainty and answer count) and becomes active. The engine reads the active version when it starts; each log row records `item_version`, so `replay` stays exact.

**Why one run moves a question by at most `item_max_shift` (1.5).** A speed limit for bad nights. Some batches will hold odd data: a handful of answers from students whose ability is badly misjudged, a class sharing an answer key, or a wrong answer key. Uncapped, one such night could fling a question from medium to impossible for every student the next day. If a question really is that far off, the evidence keeps coming and it gets there over a few nights; if it was a fluke, the damage is capped and normal answers pull it back. The uncertainty already slows small-data questions, so the cap rarely bites. 1.5 is a quarter of the −3 to +3 scale: a judgement, not a measured value, kept in `p2_config` to tune after the pilot.

**Changed from the proposal (Glicko-2):** our scale and 3PL formula instead of chess ratings (one scale for students and questions, no conversions); versions recorded in the log (exact replays); an anchor (no drift); no volatility for questions. a and c are not calibrated.

**Early on:** with few students, most questions get a handful of answers and stay near their seed. That is intended.
