# Prototype 2: onboarding, the starting guess and the diagnostic (design, tech-2, 2026-11-19)

Status: **design only, nothing here is built.** It records what tech-2 and the agent worked out on 18–19 Nov, so the next steps start from it. Each part is built step by step, after more research, when tech-2 says so.

Read with `ARCHITECTURE.md` (the engine this sits on) and `docs/product/systems.md` 8.6 (the product's onboarding steps, ONB-01 to ONB-21).

## 0. Ground rules

- **Prototype 2 is its own core loop**, built independently of prototype 1. It imports nothing from `experiments/prototype_1` and is never wired into prototype 1's loop. The triggers, question choice, planners, orchestrator and explanation are built inside `experiments/prototype_2`. (A wiring of prototype 2 under prototype 1's orchestrator was built on 18 Nov and deleted the same day, together with `adapter.py`.)
- **Everything lives in Postgres**, the graph included. No JSON graph, no SQLite.
- **Mastery comes from tested evidence** (PS 7, CARD-09). Grades, claims and the graph may set where a skill starts and what to ask first; only real answers can make a skill Proven.
- **PS 2.2:** every profile item records its source and is weighed by its reliability (grades and assessments strong, self-declared skills weak).

## 1. The approaches, ranked

They stack; they are not alternatives. Only 3 has two competing versions.

| Rank | Approach | What it does | When |
| --- | --- | --- | --- |
| 1 | Starting guess + "I haven't covered this" + onboarding answers as normal events | Where each skill starts, and how each answer counts | First (the foundation) |
| 2 | Adaptive question picking | Which question to ask next | With or right after 1 |
| 3 | Spreading answers along prerequisites (3a one-way rule, or 3b graph model) | One answer informs related skills | After 1 and 2; 3a vs 3b as a bake-off |
| 4 | Decision-weighted picking | Prefer questions whose answer could change the plan | Once a planner exists |
| 5 | Frontier-first week 1, practice at about 75–80% success | Where learning starts, at the right difficulty | With the planner step |

Rejected: neural or RL question selection (BOBCAT, NCAT and similar). They need large answer logs to train, which we do not have; same reason as the skipped zero-shot Neural IRT (`ARCHITECTURE.md` 12).

### Scope of each

- **1:** the starting guesses are onboarding only. The answer path is every answer's path; onboarding reuses it. Whether "I haven't covered this" stays available outside onboarding is a product call.
- **2:** built for the onboarding diagnostic, then reused with other settings for every later check: placement questions on first meeting a skill (ONB-18), "find my gaps" (ONB-20) and reviews. For practice the target is about 75–80% chance of a right answer, not maximum information.
- **3:** onboarding only to start (it sets better starting points; afterwards each skill moves only on its own answers). Widen to every answer only if the evaluation shows it helps.

## 2. The external analysis (pasted 18 Nov): what we keep and what we drop

Keep: the evidence hierarchy (PS 2.2), the "I haven't covered this" button scored as a miss with no guessing, onboarding answers going into the normal answer log (no double counting, which prototype 1.1 has), and rejecting neural CAT.

Drop or correct:
1. **"6–12 questions map the whole goal."** One question removes at most about a sixth of a skill's uncertainty with our settings (a = 1, 3PL); two questions take a skill from 1.5 to about 1.0, nowhere near its 0.65 stopping bar, so that rule would never fire before the cap. The honest promise is a rough map of the goal, sharpened later during practice.
2. **Its graph model is two-way.** Prerequisites work one way. Passing an advanced skill says a lot about its basics; passing a basic skill says little about the advanced one. Fix in 3b.
3. **It ties raw abilities**, dragging hard skills toward easy ones. Tie ability relative to each skill's typical difficulty instead. Fix in 3b.
4. **Two belief systems at once** (a joint graph model during the diagnostic, then prototype 2's engine for tested skills and a stored adjustment for untested ones). The tested skill's state then ignores its neighbours. Exact replay is possible but costs more than the analysis says.
5. **It edits `adapter.py` and prototype 1's `micro.py`.** Out: prototype 2 is independent.
6. **Its numbers** ("easily clears the 20% bar", "3–5× coverage", "< 2 ms") are claims, not measurements.
7. **Its stage 5 (the first plan)** needs planners prototype 2 does not have yet.

## 3. Approach 1 in full: from a new student to their first answers

### 3.1 Ready before any student (exists)

1. Postgres with stream 4's graph (`pg_setup.sh`): courses, skills, questions, `tests`, `requires` and goal `needs` edges.
2. Prototype 2's tables and versioned starting settings: config v1, FSRS-6 stock weights v1, question difficulties frozen from stream 4's 1–10 rating.
3. Duplicate skills merged (`kg_skill_canonical`).
4. Each skill's reference difficulty `b_ref` (the median of its questions, else its course's).

### 3.2 Onboarding

1. **Create the student** (exists).
2. **Save raw facts with their source, never computed guesses**, so a rule change can recompute everything exactly and replay stays exact:
   - courses passed, with grade and date (exists: `p2_course_grade`);
   - programme, year and semester, from which earlier compulsory courses are taken as probably passed, grade unknown (new);
   - claims, each with its level and the source "you said" (new table; ONB-06, ONB-11);
   - goals, which pick the target skills through `needs` edges (the graph has them for the software engineer and AI engineer goals only);
   - hours per week and constraints, kept for the planner; they never touch mastery.
3. **Work out a skill's starting guess only when it is needed** (its first answer, or a read). A read writes nothing; the starting guess is saved at the skill's first real answer (exists).
4. **Answers:** right, wrong, or **"I haven't covered this"** (new): a miss at full weight with the guessing floor c set to 0.
5. **Every answer takes the normal path:** question difficulty and tags; starting guess if the skill has no state; ability update; FSRS card started (wrong or "haven't covered" means a review soon, a fast right on a hard question means later); status rules (Proven needs two different questions passed and the cautious estimate above the bar); one log row, tagged `onboarding` (new tag).

### 3.3 New to build for approach 1

A claims table; the programme-and-semester rule; the new starting-guess sources (section 4); the "haven't covered" flag on an answer; the `onboarding` tag on log rows; tests (starting-guess combining, an overclaimer corrected within one or two answers, claims never proving anything, replay equals live).

## 4. The starting guess, redesigned (replaces today's hardcoded `prior.py`)

### 4.1 What is wrong today

`prior.py` and `config.py`:
- grade: θ₀ = logit(0.5·g + 0.375) + b_ref, so an F student gets 37.5% on a typical question and an A student 87.5%, a straight line in between;
- fog: 0.55 + 0.002 per day since the course, capped at 1.5;
- prerequisites: the mean of their raw θ, fog 1.2;
- nothing: b_ref, fog 1.5;
- only the strongest source is used (grade, else prerequisites, else nothing), and only the best grade.

Problems: magic numbers with no checkable meaning (0.5, 0.375, 0.55, 0.002, 1.2, 1.5); course depth ignored; other grades and the prerequisites thrown away when a grade exists; two forgetting rules (a straight line before the first answer, FSRS after, against `ARCHITECTURE.md` 5.5's "forgetting is counted once, through FSRS"); the prerequisite mean mixes skills of different difficulty; and none of it ever learns from data.

### 4.2 The new idea: a starting point plus pulls

Every skill starts from **the typical student**. Every available source then **pulls** the marble by its own reliability, combined the standard Bayesian way (precision-weighted). The order of trust comes out of the maths, not an if-else. A cap stops many correlated weak sources from adding up to fake certainty: no combination may shrink the fog below what one strong test would.

| Source | Pull | Its numbers (all versioned in `p2_config`) |
| --- | --- | --- |
| Nothing known (the start) | θ₀ = b_ref + μ_pop, fog σ_pop² (also the fog ceiling everywhere) | μ_pop, σ_pop |
| Course grade | θ₀ = b_ref + μ_pop + (ρ_grade·depth)·σ_pop·z(g); fog σ_pop²·(1 − (ρ_grade·depth)²) | ρ_grade; depth from the graph; z(g) from the course's grade spread, else one letter-grade table |
| Several grades | Each is one pull; combined, with the cap | the cap |
| Earlier compulsory course, grade unknown | The grade pull with z = the mean z of students who passed (about +0.2 when 90% pass), fog widened by the spread among passers, pull times the chance the course was really passed | pass rate per course (default one value), chance taken (default 0.9) |
| Prerequisites | Relative ability (θ − b_ref) of each prerequisite, weighted by how sure we are of it, one-way: gentle pull up, firm pull down (simple form: the weakest prerequisite sets a ceiling) | ρ_pre_up, ρ_pre_down |
| Claim (if the product lead agrees claims may pull) | Mean and spread of true relative ability per claim level | per level; start: confident +0.5 wide, rusty 0, never studied −1.0 narrower |

**Forgetting before the first answer:** finishing a course is one memory event on the day it ended. A good grade gives a high FSRS stability, a weak one low. The fog then grows as after any answer, var + κ·(1 − R(t)) (`ARCHITECTURE.md` 5.5). The 0.002 per day goes. One new number, a **course memory multiplier** (a course counts like this many reviews), because FSRS was built for flashcards and a semester is not one review.

**Starting values until there is data:** σ_pop 1.0, μ_pop 0, ρ_grade 0.5, course memory multiplier 1. Still guesses, but fewer, each with a meaning, and all to be fitted.

**Learning them:** a nightly job re-fits μ_pop, σ_pop, ρ_grade, ρ_pre_up, ρ_pre_down, the claim levels and the course memory multiplier to best predict students' first real answers from their starting guesses. Adopt-if-better and versioned, as `tuner.py` does for FSRS and `calibrate.py` for question difficulty.

**Later, the biggest gain:** the student's own general level. Once a student has answered anywhere, their untested skills start near their level instead of the typical student's (two layers: the student's general ability plus how this skill differs from it).

**Build order:** combining plus "nothing known" and grades first; then grade unknown and prerequisites; claims after the product lead's yes; the student's own level as its own step.

## 5. Approach 2: adaptive question picking

The next question goes to the goal skill we are least sure about, at the difficulty that tells us the most. Quick formats only (mcq, msq, short, numeric), at most two questions per skill area so the whole goal is covered, a hard cap of 12 questions or 10 minutes. Same student and same answers always give the same questions (ties broken by a fixed hash). No graph needed.

## 6. Approach 3: spreading answers along prerequisites

Both versions keep two safety rules: **an untested skill always keeps a minimum fog**, and **spreading never makes a skill Proven**.

### 3a: a one-way rule (simple)

A right answer gives part credit to the skill's prerequisites. A wrong answer, or "haven't covered", lowers the skills built on it. Easy to explain on screen ("you passed recursion, so we gave you credit for loops"). Math Academy and ALEKS work this way.

### 3b: the graph model, with the two fixes

Each skill is a marble on a ruler (where we think the student is) inside a fog cloud (how unsure we are), measured **relative to the skill's own step** (its typical question difficulty), not on the raw ruler. Linked skills are tied by **one-way stretchy strings** along `requires`:
- an advanced skill going up pulls its basics up; a basic skill going down pulls the advanced ones down;
- the reverse directions pull only weakly;
- the pull fades with distance (strong one hop away, almost nothing four hops away).

Before any question, starting guesses (section 4) set the marbles and the strings settle them. After each answer the tested marble moves and its cloud shrinks, and the strings pass part of the news to linked skills in one small closed-form step: deterministic, no training, no LLM.

Elegant (one picture for grades, claims, answers and prerequisites; each answer informs many skills) but harder to explain (a skill moved because the web pulled it) and more settings to tune: string strength, fade with distance, forward against backward strength, the minimum fog for untested skills, and the claim fog.

## 7. How we tell which approach is better

One evaluation harness in `prototype_2`, on Postgres.

- **Made-up students with a known true ability per skill**, on prototype 2's scale, answering through the same 3PL curve the engine assumes. Two cohorts: ability that follows the prerequisite graph, and ability that does not (so graph spreading cannot win only because the students were built the same way).
- **Arms, stacked:** starting guess only → +1 → +2 → +3a or +3b → +4. Same students, seeds and 12-question budget. Starting guesses: today's `prior.py` against section 4, and combining against strongest-only.
- **Measures:**
  - accuracy on every goal skill after 0, 4, 8 and 12 questions, split into tested and untested skills;
  - honest uncertainty (does "75% sure" come true about 75% of the time);
  - right decisions (each goal skill sorted into skip, learn or locked, compared with the sorting from true ability);
  - cost (questions and minutes).
- **Hard checks for every arm:** zero untested skills Proven; zero pure guessers Proven; an overclaimer and an underclaimer corrected within two or three answers; same answers, same result, replay included.
- **For the starting guess on its own:** which version better predicts students' first real answers, and whether its fog is honest.

Made-up students only show the machinery works, not that students learn. The real test is a pilot where onboarding's estimates predict students' next real answers; those answers are also the data section 4's nightly fit needs.

## 8. Open decisions

| Decision | Who |
| --- | --- |
| May a claim pull the starting guess at all, or only decide what to test first? | Product lead |
| Is "I haven't covered this" offered outside onboarding? | Product lead |
| What the reveal screen shows ("You're N skills from your goal") | Product lead |
| The Proven rule and FSRS replacing the ladder (D017, D019) | Tech lead and tech-pm |
| 3a or 3b | The evaluation in section 7 |
| Spreading on onboarding only, or on every answer | The evaluation in section 7 |
