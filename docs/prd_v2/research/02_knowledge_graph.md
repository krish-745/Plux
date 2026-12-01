# Research 02: knowledge graphs, readiness and the question library

Track 2 of the PRD v2 research. Written 2026-11-19. Proposal only: nothing here is decided, built or committed.

**What I read.** Every graph on every branch, measured from the newest copy of each:

| Branch | Commit | What it holds |
| --- | --- | --- |
| `wbs/4.1-knowledge-graphs` | `cb07478` | The newest graphs: `kg/cs` (CSE, AI&DS, external), `kg/common`, `kg/me`, `kg/econ`, `kg/design`, `kg/founder` |
| `wbs/2.5-prototype-1-1` (MVP 1.x) | `89391be` | How the MVP reads the graph: planner, engine, retrieval, Professor |
| `wbs/5.1-research` | `9e50056` | Mastery model, prototype 2 onboarding, retention, T020 |
| `origin/main` | `77e893f` | D013 to D019, `docs/product/scope.md`, `journeys.md` |
| `wbs/3.1-kb-ingest`, `3.2-site-scraper`, `3.3-source-registry` | branch tips | Chunking, scraping and source rules |

**How the numbers were made.** Figures marked *computed* come from parsing each graph's `out/graph.json`, `out/levels.json`, `out/questions.json` and the `seed/kg.seed.gz` dumps on `wbs/4.1-knowledge-graphs` at `cb07478`. A question is *gradable* when it has a row in `kg_answers`. It is *auto-gradable* when it is also `mcq`, `msq` or `numeric`. A skill is *goal-needed* when a goal has a `needs` edge to it with weight 0.7 or more. Re-running the same parse on a later commit will move these numbers. Figures from decisions and insights cite their file. Anything else is marked [untested].

**What I left out.** The interview transcripts. `CLAUDE.md` says transcripts never go to an agent in a repo session, so this file has no interview pain points.

---

## 1. The short version

1. **We have about 4,400 skills, not 2,000, and most have nothing to practise.** Across all graphs there are 4,444 distinct skills (*computed*). In CSE only 33% of skills have two or more gradable questions, and in ME and Econ only 16 to 17%, all of them first-year skills (*computed*).
2. **CS to SDE and AI is the only route that is close to ready.** For the SDE goal, 86% of goal-needed skills have something to read or watch, and 39% have two gradable questions. Founder and Designer have reading for 84 to 92% of skills and **zero questions**. Higher studies and UPSC have no graph at all.
3. **Merge for practice, not for storage.** Keep every micro-skill as it is, and add a *practice unit*: the smallest run of neighbouring skills inside one topic that holds at least 5 gradable questions. In simulation [untested] this moves the share of SDE goal-needed skills that can ever be proven under D017's rule from 39% to 55%, and for AI from 23% to 42%. It does nothing for the half of CSE topics that have no gradable question at all. Those need new questions or a scope cut.
4. **Three mastery levels (Beginner, Intermediate, Advanced) should hang off the goal's weight**, so a core SDE skill asks for Advanced and a background one only for Beginner. They need a frozen difficulty scale. The stored 1 to 10 value is a decile rank that moves every time a question is added, so it cannot hold a level boundary.
5. **Grow the library offline, in versioned releases, behind nine checks. The live loop only ever picks from a frozen release.** That keeps the core loop deterministic. Model-written questions made live may be used for practice, but they never count as proof.
6. **The answer keys we have are mostly right. About 1 in 11 questions is still unusable as is** (measured on 715 questions, section 5.4). Wrong keys are about 1%. The bigger problem is past-paper questions that need a figure or an earlier part the bank does not store: 11% of past papers, and 22% of past-paper numerics.
7. **We have no timed transcripts in git.** There are 579 YouTube videos with a duration and a one-line summary, plus 5 NPTEL links at course level, licence `proprietary`. The citation policy below is ready to use once the transcripts are found. That is the first question for the person.

---

## 2. What exists today

### 2.1 Inventory per graph (*computed*)

| Graph | Courses (with no topics) | Topics (L2) | Skills (L3) | Questions | Gradable | Auto-gradable | Notes | External resources | Goals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSE programme | 129 (68) | 390 | 1,583 | 3,922 | 3,230 | 2,200 | in graph | 707 skills covered | SDE, AI |
| AI&DS programme | 126 (68) | 367 | 1,512 | 4,015 | 3,323 | 2,282 | in graph | 715 skills covered | SDE, AI |
| ME programme | 111 (64) | 368 | 1,431 | 3,545 | 1,670 (first year only) | 1,208 | 644 skills covered | 174 skills covered | none |
| Econ programme | 108 (60) | 382 | 1,503 | 3,338 | 1,670 (first year only) | 1,208 | 422 skills covered | 174 skills covered | none |
| `kg/cs/ext` (external SDE and AI skills) | 305 external courses | | 448 | 0 | 0 | 0 | 0 | 13,760 (579 YouTube videos) | |
| Founder | 51 external courses | 18 | 69 | 0 | 0 | 0 | 0 | 209 (9 videos) | Founder |
| Design | 39 external courses | 19 | 71 | 0 | 0 | 0 | 0 | 483 (no video) | Designer |

Programme rows include the first year and the IDE/HSS pool from `kg/common`. That is why CSE and AI&DS overlap heavily, and why ME and Econ show the same 1,670 gradable questions: every one of them is a first-year question. **ME's own 1,185 department questions and Econ's own 1,029 have no answer key** (*computed*; the build pause handoff `ops/handoffs/2026-11-17-p11-build-pause.md` on the MVP branch says the same for ME).

The "about 2,000 skills" in the brief is the CS pool: 1,782 in `kg/cs` plus 412 in `kg/common`. The figure that matters for density is per programme: about 1,500.

### 2.2 Where questions come from (*computed*, all graphs)

| Source | Count | Trust today |
| --- | --- | --- |
| Past papers (`pyq`) | 3,268 | The question is authentic. Its answer and solution were written by a model and **no person has checked them** (`kg/SCHEMA.md`, "Answers"). Measured: about 15% of keyed past-paper items are not usable as is, mostly because of missing figures (section 5.4) |
| Model-written from one note (`derived`) | 1,635 | Grounded in one note. Unchecked. The 2026-11-16 meeting insight says generated questions "repeat in substance" |
| Assignments and tutorials | 1,263 | Authentic, answers model-written |
| No source recorded | 587 | Stems and odd rows |

Every `tests`, `covers`, `needs` and `requires` edge has review status `proposed`. Nothing is reviewed (`kg/SCHEMA.md`, "Review and trust labels (dropped for now)"). D004's trust layers were dropped from the schema on 2026-11-13. That drift is still open with D004's owner.

### 2.3 How the MVP uses the graph (MVP 1.x)

- **Goals** link straight to leaf skills with `needs` weights 1.0, 0.7, 0.4 or 0.2. The engine still targets a flat 0.70 for every needed skill, so the weight does not change how well a skill must be known (`experiments/prototype_1/realdata.py`).
- **Questions** are picked in a fixed order: quick formats first, then by id. Difficulty is not used for selection in the engine, only as a filter in `retrieve.questions_for`.
- **Proof** today runs the older "baseline" preset, not D017's "bar + Elo" (`ops/handoffs/2026-11-16-tech-pm-fishbone-loop-review.md`). D019 is open on which rule to use while the bank is thin.
- **Levels.** There are none. The only bands are onboarding claim values 0.25, 0.55 and 0.85 labelled beginner, intermediate and advanced.
- **Prototype 2** (`wbs/5.1-research`) has a per-skill ability with an item difficulty `b = (rank − 5.5) / 1.5`, an evidence weight for hints and time, and FSRS forgetting. None of its constants is fitted yet.

### 2.4 Known data defects worth fixing first

- 438 goal `needs` edges in the cs seed point at skill ids missing from the seed's `kg_skills` table. They exist in the programme `graph.json`, so the seed is incomplete.
- 40 SDE and 44 AI goal-needed ids exist in neither programme graph.
- 94 CSE and 163 ME questions name a topic that no skill covers (`coverage.json`, `me/COVERAGE.md`). These are gaps in the graph, not errors in the questions.
- `kg/goal-kg-architecture.md` is stale. Its resource and gap counts do not match the seed. Treat its gap table as unreliable.
- Topic counts disagree slightly: D018 says 402 L2s and 1,587 L3s for CSE; the built graph has 390 and 1,583 (*computed*).
- Skill size disagrees: D016 says one to two hours per skill, D018 says 20 to 60 minutes. Nothing reconciles them.

---

## 3. Readiness per goal and branch

### 3.1 A readiness scale

Five rungs. A route is at the highest rung where at least 80% of its goal-needed skills pass.

| Rung | Name | Passes when |
| --- | --- | --- |
| R0 | No graph | No goal node or no skills |
| R1 | Structure | Skills, prerequisites and goal weights exist |
| R2 | Material | The skill has a note or a resource to learn from |
| R3 | Practice | The skill's practice unit (section 4) has 2 or more gradable questions, so it can be proven under D017 |
| R4 | Levels | The unit has gradable questions in all three difficulty bands, and some of them are checked by a person or calibrated on answers |

### 3.2 Goal readiness (*computed*, goal-needed skills, weight 0.7 or more)

| Goal | Skills | Material (R2) | 2+ gradable on the skill itself | 2+ gradable in its practice unit (R3) | All 3 bands in its unit (R4 proxy) | Rung |
| --- | --- | --- | --- | --- | --- | --- |
| Software engineer | 276 (47 external) | 86% | 39% | 55% | 25% | R2, nearest R3 |
| AI engineer | 252 (31 external) | 79% | 23% | 42% | 12% | R1, close to R2 |
| Founder | 55 | 87% | 0% | 0% | 0% | R2 for reading, R1 for practice |
| Designer | 57 | 89% | 0% | 0% | 0% | R2 for reading, R1 for practice |
| Higher studies | none | | | | | R0 (`scope.md` puts it out of scope until faculty research data exists) |
| UPSC / civil services | none | | | | | R0 (`scope.md`: needs humanities elective data and licence-cleared sources) |

For the core skills only (weight 1.0), SDE has material for 91% and two gradable questions in the unit for 67%. AI has 84% and 60%.

D019 measured the same thing a different way on 15 Nov: 27% (SDE) and 25% (AI) of goal topics have the two different questions bar + Elo needs. My leaf-level figures (39% and 23%) are close, which suggests the bank grew a little for SDE since then.

### 3.3 Branch against goal

The question bank belongs to the skill, not the student's branch. A Mechanical student studying `bfs` gets the same CSE questions. What the branch changes is the **route**: which courses carry the skill, whether it earns credit, and how much is self-study.

| Branch → goal | Goal-needed skills in the student's own programme tree | Route | Verdict |
| --- | --- | --- | --- |
| CSE or AI&DS → SDE | 228 of 276 (83%) | Mostly core and DE courses | Best fit. Plans are mostly "do your courses well, plus interview practice" |
| CSE or AI&DS → AI | 178 of 252 (71%) | Core, DE, plus external ML | Good fit |
| ME → SDE | 64 of 276 (23%), **all first-year skills** | The ME IDE pool has 3 CS courses (graphics, intro data science, data visualisation), none of DSA, OS or databases | Weak. About three quarters of the plan is outside the timetable, as self-study on external material |
| ME → AI | 57 of 252 (23%), all first-year | Same as above | Weak |
| Any branch → Founder or Designer | 0 internal | All external | Reading list only, no proof possible |
| Chemical → SDE (the PS's own persona) | No Chemical programme graph | | Not buildable. ME is our stand-in for "non-CS branch" |
| Econ → anything | Econ has no goal | | Econ is a graph without a journey. Semesters 5 to 8 are syllabus-only (`econ/COVERAGE.md`) |

The PS persona "Chemical → software" is the one the judges will reach for. ME → SDE is our version of it, and it is the weakest of the routes we declare in scope. **The fix is not more ME data. It is practice questions on the SDE skills that live outside any ME course:** the 47 external SDE skills, plus the CSE course skills that a Mechanical student will never take for credit.

### 3.4 Course-level readiness (for building semester plans)

- **Stub courses.** 68 of 129 CSE courses, 64 of 111 ME and 60 of 108 Econ have no topics (*computed*). Almost all are IDE and HSS electives. The planner can schedule them for credit but cannot teach or test them. A UPSC student's whole plan rests on HSS electives, so this is the main reason UPSC is R0.
- **ME core.** 8 core courses have no material, among them Dynamics, Thermodynamics and Engineering Materials (`me/COVERAGE.md`).
- **Econ.** Material exists only for semesters 3 and 4 (`econ/COVERAGE.md`).
- **The PS's own depth target** is one or two programmes "in depth", for example 20 to 40 courses, 100 to 300 modules, 20 to 30 skills and 100 or more exercises (`docs/PS.md` section 2, the data paragraph). Our graph is very wide (1,500 skills per programme) and thin. The PS asks for depth over breadth.

### 3.5 Appendix A personas, and who to add

The brief now asks that Appendix A be covered at least, plus the personas where we have an edge. Here is each one against the graph (*computed* where marked).

| Persona | What the graph can do today | The cheapest step that makes it real |
| --- | --- | --- |
| A1. Chemical (non-CS) → software | ME stands in. ME → SDE: 64 of 276 goal-needed skills are in ME's own timetable, all first-year. ME's IDE pool has 3 CS courses, and together they cover **1** SDE skill at weight 0.7 or more (*computed*) | Key the CSE questions on the SDE skills a non-CS student must self-study, and add practice to the 47 external SDE skills |
| A2. Higher studies (MS, PhD, GATE) | No goal | GATE's published syllabus maps onto skills we already have, and past GATE papers come with **official answer keys**. That would fix key trust and density at once, for CS and for ME. Licence to check before use [untested] |
| A3. UPSC | No goal. Econ graph exists; HSS electives are stubs | If the optional is Economics, the Econ graph is the base. UPSC also publishes official prelims answer keys. Without HSS syllabi, plan only the weekly study track, not the electives |
| A4. Startup founder | Founder graph: 69 skills, 209 resources, 0 questions | Rubric and scenario tasks (section 5.5) |

**A persona the data says to add: core branch → AI or data.** For a Mechanical student the AI goal fits the timetable far better than SDE. Two of the three CS electives an ME student can take (introduction to data science, and data analysis and visualisation) cover **33** AI-goal skills at weight 0.7 or more, against 1 for SDE (*computed*). With the first year, that is about 90 of 252 AI skills earned for credit (36%), against 64 of 276 SDE skills (23%). It is a common real path for core-branch students [untested; check against the interviews], and it is the one route where our graph gives a non-CS student a credit-bearing plan. Recommend it as the second ICP after CS → SDE/AI, and as the version of Appendix A's "Chemical → software" we demo best.

**Branch-to-goal fit as a number.** The planner can compute, for any profile, the share of the goal's weighted skills that the student's own programme can teach for credit (core, DE and the IDE slots they can still fill). Shown as "Your timetable covers 36% of this goal; the rest is self-study", it explains why two students with the same goal get different plans, which is exactly what judges will probe by editing a profile.

### 3.6 To-dos outside the product, from the graph

The brief wants the agent to suggest work that happens outside Funda. The graph already holds what is needed: 980 `practice` resources (Exercism tracks, problem sets and similar) and 16 `platform` entries in `kg/cs/ext`, each tagged to skills (*computed*). A plan step for a unit with few questions can be "Do these 3 problems on the linked set, then come back and tell me how it went". The student's claim comes back as weak evidence that never proves (prototype 2 already treats claims this way), and the next in-product check confirms it.

### 3.7 Recommended scope for v2

| Route | v2 status | Why |
| --- | --- | --- |
| CSE/AI&DS → SDE, AI | **Lead journeys.** Bring to R3 for every goal-needed unit | Most material, most questions, matches the judges' likely first test |
| ME → SDE, AI | **In scope, as the "non-CS branch" demo.** Bring the external and CSE-course SDE skills to R3 | It is the PS persona. Today it is the weakest route |
| Any → Founder, Designer | **In scope, practice through generated scenario questions and rubric tasks** (section 5.5) | 0 questions today, reading is good |
| ME own courses (exam sprints) | Semesters 1 to 4 only, where answer keys can be made | 79% of ME topics have no gradable question |
| Econ | **Out of v2 journeys**, unless the person wants it for a UPSC economics optional (question 3) | No goal, no answer keys |
| Higher studies, UPSC | Out, as `scope.md` already says, with a one-line honest answer in the product when a student asks | R0 |

---

## 4. Merging skills without losing the micro-skill

### 4.1 The numbers that force the change (*computed*)

| CSE programme | Units | 2+ gradable | 5+ gradable | No gradable question |
| --- | --- | --- | --- | --- |
| Leaf skills (L3) | 1,583 | 33% | 19% | 59% |
| Topics (L2) | 378 | 48% | 38% | 49% |
| Practice units (floor 5, at most 6 skills before a unit closes) | 581 | 68% | 61% | 31% |

AI&DS is a few points better. ME and Econ go from 17% to 39% (2+ gradable) because only first-year material is gradable.

Merging fixes **thin** units. It cannot fix **empty** ones: 49% of CSE topics have no gradable question anywhere in them.

### 4.2 Recommendation: a practice unit between topic and skill

**Keep storage as it is.** Every leaf stays a node, with its id, prerequisites, notes and question tags. D018's three-level tree stays.

**Add a practice unit**, computed by `build.py`, never hand-written:

1. Walk each L2's skills in syllabus order.
2. Close a unit once it holds at least 5 distinct gradable questions, or 6 skills, whichever comes first.
3. A leftover tail under the floor joins the previous unit.
4. A skill shared by `ref` belongs to its home course's unit only.
5. `same_as` duplicates (40 groups, 51 ids in `kg/cs/skill_same.json`) collapse to their canonical skill before grouping.
6. Units are recomputed when the bank grows, and get a stable id from the hash of their member skill ids. A changed unit is a new id, so old evidence is never silently reinterpreted.

**What runs on which level:**

| Level | The student sees | The engine does |
| --- | --- | --- |
| Card (journey level, about 35 in `scope.md` SCP-05) | The goal trail, Board lessons | Progress is the weighted share of its units at the level the goal asks for |
| Practice unit (about 580 per programme [untested]) | "Binary search trees: insert and delete", one bar, one level badge | Proof, level and review schedule live here |
| Micro-skill (about 1,500 per programme) | Expandable list inside a unit, each with a dot: untouched, seen, answered right, answered wrong | Evidence is logged per skill and kept. Lessons, notes and resources still attach here |

So a student can open any unit and see every micro-skill, but the bar that says "proven" sits on a unit big enough to have questions.

**How this differs from what was tried.** D018 replaced tech-1's draft of 536 groups of about 3 skills, which grouped by meaning. This unit groups by **evidence**: it exists to reach a question floor, and it stays inside one L2 so it never crosses a syllabus topic.

**Drift to flag.** D018 point 6 says proof happens on L3 only. This proposal moves proof to the unit. It needs tech-1 and the tech lead (D018's owners), and the product lead for the student view.

### 4.3 Two sharper options and their cost

- **Implicit credit down the prerequisite tree.** This is Math Academy's "fractional implicit repetition" idea: passing a hard question on `dijkstra` also gives partial credit to `bfs` and `priority_queue`, weighted by the `requires` edge. It raises effective density without new questions. Cost: `requires` edges are all `proposed`, unchecked. A wrong edge leaks false credit. Start with credit for review scheduling only (it postpones a review, it never proves).
- **Use the goal's weight to skip proof.** Skills with goal weight 0.2 ("marginal") get no proof requirement at all, only "read". That removes 552 SDE and 527 AI skills from the proof load (*computed* from the `needs` weight counts in `kg/cs/goals.json`). Cost: a judge may ask "why is X not tested?" The answer is the goal's weight, which the student can see.

---

---

Continued in `02b_question_bank_citations.md`: §5 question library, §6 mastery levels, §7 citations, §8 ideas, recommended decisions, requirements, questions and sources.
