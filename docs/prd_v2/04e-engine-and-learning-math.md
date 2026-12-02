---
part: 04e
title: The engine and the learning math
owner: tech-2 (stream 5), tech-lead (architecture)
read_when: "You build or tune belief, evidence weights, proof, levels, practice units, reviews, item selection, triggers or plan ordering"
depends_on: "04-system.md §4.2 (ENG ids); 03-experience.md MOD; 03e DAT-04, DSY-06; research/03a_engine_math.md; research/02_knowledge_graph.md §4; research/02b §5 and §6; D017, D018, D019"
status: "Written 2026-11-21 under the product lead's delegation. Every constant is a starting guess unless a source is named; the tech lead decides Q-ENGINE and Q-UNIT"
---

# 4e. The engine and the learning math

`04` §4.2 lists what the engine must do (ENG-01 to ENG-08). This part says how: the model, every constant and where it comes from, how each piece fails, and the eval that proves it. **No model call anywhere in this part.** Everything is a pure function of the event log and a versioned config, so the same log always gives the same state (v0.2 NFR-05, M-06).

## 1. One model, two branches (Q-ENGINE, Q-UNIT)

The PRD had two engines in it: MVP 1.1 runs prototype 1 (Beta buckets, a hidden-Markov mastery, Elo, preset `d017`); `research/03a` specifies prototype 2 (one ability θ per skill on a logit scale with a variance, a weighted 3PL update, FSRS-6). They are not two ideas. **Elo is the fixed-variance case of the same update**: Elo moves θ by K·(y − P); prototype 2 moves it by about var·a·(y − P) / (1 + var·a²·P(1 − P)), so its step shrinks as evidence piles up, which is what a decaying K does by hand.

| | Branch A: Q-ENGINE yes (recommended) | Branch B: Q-ENGINE no |
| --- | --- | --- |
| Belief | Prototype 2: θ, var per skill (and per unit, §3), 3PL, Newton update | Prototype 1 `kt_engine.py` as built |
| Proof rule that ships | **D019 option 3 (R-025) on day one, in both branches**: CARD-09 bar + Elo ≥ 0.85 with fast K, K_n = 0.4·(2 / (1 + 0.15·n) + 0.5), so K = 1.0 at n = 0 and 0.52 at n = 10 (`experiments/t020/e12_proof.py`, arm c) | Same |
| Prototype 2's own rule (cautious bound ≥ 0.80 at z = 0.674, 2 different passes, last not a miss; `mastery.py`) | Runs **in shadow** on the same events from S1. Becomes the rule only when the e12 harness, re-run with it as arm d, shows false Proven ≤ 5% and checks per proof ≤ arm c's 8.8 to 10.4 on both cohorts. T020's numbers were measured on arm c, not on this rule, so they don't transfer [untested] | Not built |
| Reviews | Fixed ladder (D017, agreed). FSRS-6 logs its recall estimate alongside, never schedules | Same ladder |
| Cost of the branch | About 1.5 days of stream 5 to wire prototype 2 behind `engine.py`, plus the shadow table | None |

**The bank switch (QB-04, D019).** When 60% of the deep goals' units hold 3 or more machine-checked quick items, the rule goes back to plain bar + Elo (steady K = 0.4). The release report prints that share; the switch is a config version, so old proofs keep the rule they were made under.

**Why A.** One ability scale gives levels, percentile difficulty and item selection for free (§4, §6); exact replay already exists (T028); and the shadow run lets the switch be decided by an eval, not a debate.

## 2. Belief per skill

**State** (`SkillState`, prototype 2 `mastery.py`): θ, var, b_ref, passed item ids, last-was-miss, n answers, status, due date, prior source. Constants from `experiments/prototype_2/config.py` (none fitted yet):

| Constant | Value | Meaning |
| --- | --- | --- |
| `process_noise` | 0.045 | Added to var before every answer, so belief can move again after a long run |
| `newton_steps`, `max_step` | 3, 2.0 | Update iterations; largest θ change from one answer |
| `a_default` | 1.0 | Discrimination until calibrated |
| Guessing floor c | MCQ 1/options (else 0.25), MSQ 0.10, numeric and open 0.02 | `item_params.py` |
| b before calibration | b = (rank − 5.5) / 1.5, where rank is the stored 1 to 10 comparative difficulty (`kg/SCHEMA.md`, "Question difficulty"); once the raw 4 to 16 score is stored (R-264's release), b = (raw − 10) / 2 [untested] | Until a calibrated b exists (§6) |
| `forget_kappa` | 1.0 | var_eff = var + κ·(1 − R): forgetting widens doubt, never lowers θ |
| `var_max` | 1.5 | Prior variance cap |

**Prior.** A new skill starts at the student's general level, not the cohort mean: θ0 = the precision-weighted mean of their proven skills' θ in the same course family, var 1.2 (`var_prereq`), else θ = b_ref and var 1.5 (ONBOARDING §4's "biggest gain", design only on `wbs/5.1-research`) [untested]. A grade entered by the student pulls θ0 by `logit(0.5·g + 0.375) + b_ref` with var 0.55 (`config.py`). Claims never move θ (PRN-01); they only pick the first question (§4).

**One-way prerequisite spread** (research/03a §2.4): passing an item on a skill lowers var on its direct `requires` prerequisites by 10% and never moves their θ [untested]. It is gated by G-EDGE (`03e` §4) and off until it passes.

## 3. Practice units (Q-UNIT)

If Q-UNIT is yes, proof, level and review live on the **practice unit** (`research/02` §4.2): the smallest run of neighbouring skills in one L2, in syllabus order, that holds 5 distinct gradable questions, closed at 6 skills, a short tail joining the unit before it, `same_as` collapsed first, a `ref` skill in its home course only. Unit id = sha256 of its sorted member ids, so a changed unit is a new id and old evidence is never reread under a new meaning.

**How skill evidence becomes unit proof.** A unit is one more `SkillState`, keyed by unit id, with b_ref = the median b of its gradable items. Every answer updates **both** the skill state of each tagged skill (at its `tests` weight, DAT-04) and the unit state of each unit those skills sit in (at the same weight, once per unit). The proof rule (§1) runs on the unit state; "two different questions passed" counts distinct items across the unit's members. Skill states drive the micro-skill dots and the walk-back (DAT-03); unit states drive the proof word and the level.

If Q-UNIT is no, the same code runs with every unit equal to one skill. Nothing else changes, so the decision can come late.

**Failure.** A unit whose members span two meanings (a "graph terminology" skill grouped with "Dijkstra") proves the easy half on evidence from the hard half. Check: a unit is flagged in admin when its members' θ spread exceeds 1.5 logits after 10 answers [untested].

## 4. Evidence weight

Every answer writes one evidence row per tagged skill. Its weight is a product of factors, each logged separately so the "why" view can name it:

w = w_source × w_mode × 0.7^hints × f_time × f_conf × t_skill

| Factor | Values | Source |
| --- | --- | --- |
| w_source | Bank item at `machine-checked` or better 1.0; family variant (`04f` §2) 1.0 after its family has 10 answers, 0.5 before; generated item not yet calibrated 0.5; live question written in conversation 0.3 and **never proof** | `research/02b` §5.1, `research/03a` §2.10 [untested values] |
| w_mode (MOD-10) | M1, M2, M3, M4, M10, M11: 1.0. M9 teach-back: 0.5, never proof alone. M5 to M8 rubric-graded: 0.3 and never proof alone until the grader agrees with people at κ ≥ 0.6 on 50 labels, then 0.6 (§9). Swipe self-report: 0 (schedules a review only). Outside claim (DAT-10): 0 | `03` MOD-10, `research/03a` §2.9 [untested values] |
| 0.7^hints | Per hint rung used | Built (`evidence.py`) |
| f_time | 1 when time / expected ≤ 1.5; then falls by 0.10 per unit of ratio, floor 0.3; a wrong answer under 0.15 × expected is a random click, w = 0 | Built (`config.py`) |
| f_conf (R-031) | Right and sure 1.0; right and not sure 0.6; wrong and not sure 1.0; wrong and sure 1.0 plus a misconception flag and a review in 1 day | `research/03a` §2.5 [0.6 untested] |
| t_skill | The item's `tests` weight for that skill (weights sum to 1), so one answer never gives several full points (DAT-04) | `03e` DAT-04 |

Only the first attempt on an item counts toward proof. A question saved in the student's Notebook with its answer visible is excluded as their proof item for that skill (Q-NB-PROOF).

## 5. Proof words and levels

**Proof words** (MOD-08) are a function of the unit state, never stored text: Not started (no counted evidence), In progress (counted, rule not met), Proven (rule met), Shaky (Proven and due, or the last review slipped).

**Levels** (MOD-01, MOD-03). Bands come from the item's raw 4 to 16 rubric score, frozen per bank version: easy 4 to 7, medium 8 to 11, hard 12 to 16 (`research/02b` §6.3) [untested cuts]. Once an item is `calibrated`, its band is its b's tercile within the unit at release time, frozen until the next release.

| Level | Holds when | Asked by goal weight |
| --- | --- | --- |
| Beginner | 2 different passes at easy band or above, hints allowed (w > 0) | 0.4 |
| Intermediate | The proof rule in force (§1). **Equal to Proven**, so readiness keeps its meaning | 0.7 |
| Advanced | Intermediate, plus 2 different passes at hard band, at least one timed (M3, M4) or interleaved in a mixed set, inside the review window | 1.0 |

Weight 0.2 skills are read only (DAT-02). A unit that lacks two items in a band shows "not checkable yet" for that level (MOD-06), never the level. A failed review drops one level (MOD-05); prototype 2 clears passes on a failed due review, so Intermediate drops to In progress and Advanced drops to Intermediate.

**Readiness** for a goal = Σ over testable units of goal weight × [unit at the goal's asked level] ÷ Σ goal weight over testable units; read-only and untestable units show beside it as "{n} read, not tested" (DAT-02).

## 6. Item difficulty and percentile

- **Before any answer:** b from the frozen raw score, then from G7's model-examinee panel when it exists (`04f` §4). Asking a model "how hard is this?" directly correlates near zero with real difficulty (r −0.14 to 0.14), while simulated classrooms fit with IRT reach r 0.75 to 0.82 (arXiv 2601.09953); so the panel's pass pattern seeds b, never a model's rating.
- **From use:** a nightly Newton batch per item (5 steps, max shift 1.5 per batch, the bank mean anchored), item prior var 1.0 (`calibrate.py`). An item is `calibrated` at 30 counted answers [untested].
- **Percentile within the skill** (MOD-02, ENG-01): the item's rank of b among the unit's calibrated items, 0 to 100, shown only when the unit has 5 or more calibrated items. Student percentiles are not shown (Q-PCT).
- **Item health** (QB-06, DSY-09): share correct above 0.95 or below 0.05 after 30 answers, or a negative point-biserial, puts the item in the admin queue; 2 student reports quarantine it (KG-12).

## 7. Which question next

`select.pick(student, unit, intent, now) -> item_id`. Target chance P = c + (1 − c)·σ(a(θ − b)) by intent (`research/03a` §2.3), all [untested] and swept in `06` §6.7:

| Intent | Target P |
| --- | --- |
| Diagnose, placement, test-out | (1 + c) / 2, the most information |
| Learn | 0.80 |
| Practise | 0.75 |
| Review | 0.85, on an item that is not one of the unit's proof items |
| Stretch to the next level | 0.60 at the next band |
| Mock | The exam blueprint, not the student |

**Hard filters first:** the item's bank version is the loaded one; trust `machine-checked` or better for any intent that can prove; not `needs_figure` (R-039); not seen by this student in 14 days; not their Notebook-saved item. **Then** the smallest |P − target|. **Ties** break on sha256(student, unit, item, bank version). The same function serves onboarding, test-outs, practice, reviews and the Daily Deck.

**Failure.** An empty candidate set returns `none` with a reason (`no_items`, `all_seen`, `all_untrusted`), which the caller turns into DAT-02's honest card or DAT-10's outside step. It never relaxes a filter silently.

## 8. Reviews, struggle and triggers

- **Reviews (D017, agreed):** the fixed ladder 1, 3, 7, 14, 30, 60, 120 days, at most 8 a week. A pass moves up a rung, a miss moves down two [untested; D017 fixes the rungs, not the step down]. FSRS-6 (21 parameters) runs in shadow and logs its recall R per review. **Why the ladder schedules:** D017 agreed it and it is easy to explain. FSRS's edge is not a given: on the open srs-benchmark a moving-average baseline beats FSRS-6 on log loss (0.337 against 0.346; github.com/open-spaced-repetition/srs-benchmark). **Bucket recall** is the empirical pass rate of reviews at a rung across students, which tracked hidden recall within 0.013 to 0.021 in simulation (I-505). Switch only after 1,000 real reviews show FSRS-6 with lower log loss than the ladder's bucket recall on a held-out quarter (`tune_min_reviews`, `tune_held_out_share`).
- **Implicit review credit** (`research/02` §4.3, Math Academy's FIRe): a pass on a skill postpones a due review on its direct prerequisites by one rung at most. It never proves. Off until G-EDGE passes.
- **Struggle (D017):** wheel-spin, 10 tries on a unit without 3 right in a row.
- **Triggers** (ENG-04, ENG-07), each a pure check that writes a `p2_trigger_log` row with its inputs:

| Trigger | Rule | Constants |
| --- | --- | --- |
| Surprise / drift | One-sided CUSUM on residuals over the unit's answers: S ← max(0, S + (P − y) − k); fires a 3-item mini-check when S > h | k = 0.1, h = 1.5 [untested] |
| Forgetting | Bucket recall of the unit's rung < 0.85 for a goal unit the plan uses this week | `research/03a` §2.4, I-505 |
| Long gap | 21 days with no answer in the area [untested] | |
| Slow but right (T8) | Log time residual (van der Linden's lognormal: log t − (β_item − τ_student)) above 1.5 SD on 3 of the last 5 right answers | [untested] |
| Drifting away (T9) | Drop-off risk (`research/03a` §2.7) above 0.6 two days running | [untested] |
| Exam coming (T10) | A real exam date for a course in the plan within 21 days (EXM-02) | |
| Review due (T11) | A ladder due date reached | D017 |

A planned pause or an exam week declared in the calendar suppresses forgetting, gap and drift (`research/03a` §2.14).

## 9. Open answers (M5 to M8)

**Changed 2026-12-02 (product lead, `10b` P2; the organisers rule out LLM-only grading).** A model never scores an open answer. Each task carries a reference list: the facts a good answer states, the planted items to find, or the measurable parts of the artefact. The `grade_open` call only **classifies** the student's text against that list, under a fixed schema; **code** scores the matches and applies the threshold. The same answer graded 10 times must give one score. Where a task has nothing checkable, the student gets rubric feedback logged as practice with weight 0, and the skill is proven by a separate code-scored task or a person's review. The matcher is trusted only after κ ≥ 0.6 against 50 person-labelled answers per modality (`06` §6.3). Evidence weight is §4's w_mode (R-391).

## 10. Plan ordering (DSY-06)

CP-SAT keeps every hard rule (semesters, credits, prerequisites, offerings, hours) [built]. Inside a feasible week, cards are ordered by a value score computed in code:

value(card) = need × gap × (1 + 0.5·opens) × urgency × due

- need: the goal's `needs` weight of the card's units (max over units). For ME and Econ with no goal: the share of later-semester skills it feeds (DAT-01).
- gap: 1 − (share of the card's units at the asked level).
- opens: direct `requires` dependents of the card's unproven units, weighted by their goal need, divided by the largest value on the plan, so 0 to 1. Weight 0.5 [untested]; 0 until G-EDGE passes.
- urgency: 1 + max(0, 1 − days to the nearest real date that needs it ÷ 28) (`research/03a` §2.12).
- due: 1.3 when a review is due on the card, else 1 [untested].
- In exam mode (DAT-08), skills inside a topic are ordered by their marks-based `part_of` weight.
- Ties break on card id. The value and each factor are stored with the plan so the change card can name what moved (CHG-03).

## 10b. Pace, behaviour signals and data health (ENG-05, ENG-06, DSY-09)

- **Bite length (ENG-05):** starts at 5 minutes; after each session L ← clamp(0.8·L + 0.2·median finished-bite minutes over the last 5 sessions, 3, 12); two abandoned bites in a row take 1 minute off and switch to a worked example first; three finished sessions with time left add 1 (`research/03a` §2.6) [untested]. Engagement in 6.9 million edX sessions fell for videos past about 6 minutes (Guo, Kim and Rubin 2014).
- **Behaviour signals (ENG-06),** each over the last 14 days, used to size steps and pick modalities, never shown as a label: regularity (active days ÷ planned days); help-seeking (hints per counted item); guessing (share of wrong answers under the rapid-click line); claim bias (mean of claimed level minus tested level on units with both).
- **Drop-off risk (T9):** risk = σ(−3 + 0.4·days since last answer − 1.0·(sessions this week ÷ their usual) + 1.5·abandoned-bite share + 1.0·accuracy drop + 0.8·streak broken in 3 days + 0.3·declined changes) [untested weights; MOOC stop prediction from activity features reached AUC 0.88 to 0.95, Taylor, Veeramachaneni and O'Reilly 2014, secondary reading]. Interventions cheapest first, each logged: a smaller first bite, a freeze, a modality switch, a when-then prompt, a check-in in talk.
- **Edge doubt (DSY-09):** for a direct `requires` edge A → B, compare the first-attempt pass rate on B's items between students Proven on A and students not. With 30 or more students on each side, a gap under 0.05 puts the edge in the admin queue [untested].
- **Season-aware planning (ENG-08)** is `03` OUT-12, P1, and outside this part.

## 11. Failure modes, in one table

| Failure | What the student sees | Guard |
| --- | --- | --- |
| A wrong key proves a unit | A false Proven | Trust gate (`04f`), item health queue, and G3 on every past-paper key |
| A thin unit never proves | Not started forever | "not checkable yet" plus DAT-02 and DAT-10 moves; the generation queue (DSY-07) aims at it |
| Guessing on MCQs | Fast false progress | Guessing floor c, the rapid-click rule, confidence tap |
| A wrong `requires` edge | Credit or walk-back pointing at the wrong skill | G-EDGE gate; edge doubt in the admin queue (DSY-09) |
| A config edit changes past states | History rewritten | Every answer row stores the config and bank version; replay uses them |
| Engine slower than a turn | Plux waits | Per-answer update and status under 5 ms [untested]; a submit with a re-plan 0.4 s (I-503 A29) |

## 12. Evals (each runs in `make check`; bars in `06` §6.9)

| Mechanism | Eval | Bar |
| --- | --- | --- |
| Whole engine | Replay: rebuild every state table from the logs alone and compare | Exact match (T028) |
| Proof rule, both arms | e12 harness on sim-1 and sim1b, 3 seeds, arm c against the shadow arm d | False Proven ≤ 5% (M-27); checks per proof reported |
| Calibration | Predicted P against hidden truth on 120 dev students | MAE ≤ 0.15 (M-26); Brier reported |
| Units | Every goal-needed skill in exactly one unit; ids stable when the bank is unchanged | 100% |
| Evidence weights | Metamorphic: right-not-sure moves θ less than right-sure; a hint lowers w; a 3-skill item writes weights summing to 1 | All pass |
| Levels | Intermediate equals Proven on every replayed log; Advanced never without a timed or interleaved pass | 100% |
| Selection | Same state, same pick; stronger student gets a harder item; never a seen-in-14-days or untrusted item for proof | 100% |
| Triggers | A 30-day jump fires a mini-check; a declared pause doesn't; CUSUM fires on a simulated student whose true θ drops by 1.5 | All pass |
| Plan order | Two cards equal but for opens: the higher one comes first; no dependent before its prerequisite (DSY-08) | 100% |
| Open answers | Grader agreement with people per modality | κ ≥ 0.6 before weight 0.6 |
| Pace and signals | Two abandons shorten the next bite; a planned pause doesn't raise risk; a seeded flat edge reaches the queue | All pass |
