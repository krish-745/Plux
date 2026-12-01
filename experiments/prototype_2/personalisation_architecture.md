# How Prototype 2 personalises the learning loop

On branch `wbs/5.1-research`, Prototype 2 makes three student-specific decisions. It chooses the next diagnostic question, estimates what the student can do and when to review it, and identifies which goal skills are ready to work on. The output for planning is a skill map. A caller can inspect the evidence behind each entry, including uncertainty and the prerequisites blocking progress. The prototype ends before allocating courses, resources or activities to a semester. The product requirements come from [PS §§2.2–2.5 and the evaluation rubric](../../docs/PS.md).

## The path from profile to decision

```mermaid
flowchart TD
    G[Curriculum, goal and question graph] --> P[Starting estimate per canonical skill]
    F[Student facts as known at event time] --> P
    G --> D[Choose a diagnostic question]
    P --> D
    D --> A[Graded onboarding answer]
    A --> E[Normalise evidence per tagged skill]
    X[Practice answer or assessment total] --> E
    E --> U[Update ability, uncertainty, memory and proof]
    P --> U
    U --> L[(Postgres skill states and event log)]
    L --> V[Read current skill views]
    V --> D
    V --> M[Build goal map and identify blocking prerequisites]
    G --> M
    L --> B[Offline item, prior and memory fits]
    B --> P
    B --> U
```

The graph supplies the relationships. The student's facts and observations supply the evidence. Python functions choose and score diagnostic candidates, update estimates and apply proof rules. The live path consumes banked questions and externally supplied correctness or scores. It makes no LLM call for generation, grading or ranking. The same event logic runs in the database-backed engine and during replay. [Runtime](engine.py) · [Graph and persistence adapter](store.py)

## 1. Establish the student's starting point

`Onboarding.save_facts` accepts programme, year, semester, exceptions to assumed course passes, goals with a leading flag, course or skill confidence claims, completed-course grades, weekly hours, session length and additional constraints. It checks goal IDs against the graph. Facts carry recording times and provenance. A grade also has a completion time. A goal sets the target skills to investigate. Time budgets and constraints are available to a planner. They do not change the student's skill estimate. Grade provenance is stored, but the default grade calculation applies the same numeric model across sources. [Onboarding](onboarding.py) · [Storage schema](schema.sql) · [Prior](prior.py)

State is keyed by **student and canonical skill**. A question can test several skills. Multiple tags resolving to the same skill have their weights added. Each skill has a reference difficulty `b_ref`, the median of its question difficulties, falling back to course questions and then zero. This gives ability a local interpretation: how well this student should handle a typical question on this skill. [Graph lookups](store.py) · [Item parameters](item_params.py)

For an unseen skill, the default combined prior starts at population mean zero and variance one **relative to** `b_ref`. It combines the incremental precision of available sources against that common baseline, then adds `b_ref` to get absolute ability. The configurable variance floor of 0.35 limits confidence from indirect evidence. The engine records contributing source labels in `prior_source`. [Prior calculation](prior.py) · [Defaults](config.py)

| Input | How it affects an unseen skill |
| --- | --- |
| Completed course teaching the skill | The standardised grade pulls relative ability up or down. The latest relevant completion also starts a memory card at the completion date, so elapsed time matters at the first diagnostic. |
| Programme and semester | An earlier compulsory course implies a probable pass if it applies to the programme, has no recorded grade and is absent from the student's exceptions. This inference carries uncertainty. |
| Tested prerequisites | A weak prerequisite pulls the estimate down more strongly than a strong prerequisite raises it. |
| Other tested skills | The student's precision-weighted relative ability in the same course area supplies a baseline. If unavailable, the engine uses a broader student baseline. Both shrink toward the population mean. Skills used for prerequisite or spread evidence are excluded from this baseline. |
| Onboarding answers on related skills | A success gives partial credit to untested prerequisites. A miss lowers expectations for dependent skills. Influence defaults to 0.4 times the observation weight at one hop and halves per further hop, up to three. This changes an unseen skill's prior without awarding a pass or writing a neighbour's state. |
| Self-declared skill or course confidence | With the default `claims_pull=False`, a claim breaks diagnostic ranking ties. A confident claim alone cannot grant mastery. An optional configuration enables a prior contribution. |

For example, a student can target software engineering, declare confidence in a course and have a weak grade in it. The goal still defines relevance. The grade informs the starting estimate, the claim can move an otherwise tied skill earlier in diagnosis, and answers determine proof. The pipeline preserves the student's goal while measuring the gap. [Construction of prior inputs](engine.py) · [Diagnostic ranking](diagnostic.py)

## 2. Choose the next diagnostic question

1. Build a pool from each goal's weighted target skills and their prerequisites, up to two hops by default. Each hop halves the inherited goal weight and the strongest path wins. Keep skills with eligible questions. If no goal yields a pool, use skills from compulsory courses in the student's current and next semesters.
2. Rotate through the eligible goal pools, starting with the leading goal. Exclude previously asked questions. Restrict formats to MCQ, MSQ, short and numeric. By default, an area can receive two onboarding questions, and a skill with effective variance below 0.65 is clear enough to skip.
3. Within a pool, rank skills by **goal weight × current effective variance**. Ties favour claimed skills or courses and then a stable student-specific hash. For the selected skill choose the item with greatest three-parameter logistic Fisher information at the student's current ability. A stable hash breaks item ties. The returned `Pick` includes the skill, question, format, goal and a reason showing weight and uncertainty.
4. Submit the result through the regular event path with `context="onboarding"`, then rank again against the updated views. Stop at 12 distinct questions or 600 seconds of **reported answer time**, when all candidate skills are clear, or when no eligible question remains. Missing time contributes zero to this budget.

These defaults bound onboarding. A later practice answer updates the same state, but only onboarding observations spread to priors along graph edges. [Diagnostic](diagnostic.py) · [Onboarding API](onboarding.py) · [Configuration](config.py)

## 3. Turn activity into evidence

`Engine.on_event` accepts a timezone-aware event with an ID and student ID. Both event types produce observations containing a canonical skill, outcome `y`, weight `w` and item parameters. A multi-skill answer updates each skill against the context before that event. [Evidence normalisation](evidence.py) · [Event application](engine.py)

| Input | Contribution to the learner model |
| --- | --- |
| First question attempt | Binary outcome. Base weight is multiplied by the graph's skill-tag weight. Each hint multiplies it by 0.7. Above 1.5 times expected duration a further exponential discount applies, with a floor of 0.3 on the time factor. Missing timing leaves that factor neutral. |
| Retry or rapid wrong click | A retry or a wrong click below 0.15 times expected duration has zero weight. The observation can be logged. Ability stays fixed and the proof count and memory card do not advance. The update can still widen variance through process noise. |
| “I haven't covered this” | On a first attempt this is a miss with base weight one and guessing floor zero. Time and hints do not discount it. In onboarding it can lower the initial estimate of dependent skills. |
| Exam, assignment or project total | Clamp the fractional score to [0, 1]. For each positive skill share, weight it by paper weight × share. Use the supplied paper difficulty or each skill's reference difficulty. A counted total updates ability and the observation count. It supplies neither a distinct passed item nor a memory review. |
| Module completion | There is no completion event in the estimator. A completed-course grade can inform a prior. Demonstrating proficiency requires assessed performance. |

## 4. Update ability, recall and mastery

**Ability.** The item model predicts `P(correct) = c + (1 − c) × sigmoid(a × (theta − b))`. The default discrimination `a` is 1. Initial difficulty `b` is (rank − 5.5) / 1.5 for a ranked item. Guessing floor `c` is 1 / option count for an MCQ with known options (otherwise 0.25), 0.10 for MSQ and 0.02 for open formats. The engine widens uncertainty for forgetting and process noise, then combines a Gaussian prior with the weighted response likelihood. Three bounded Newton iterations update ability, and posterior curvature gives the new variance. Distinct passed question IDs, the latest counted question's miss flag and the counted observation total are stored alongside the estimate. [Ability update](belief.py) · [Item model](item_params.py) · [State transition](engine.py)

**Recall.** FSRS-6 tracks stability in days, difficulty and last review time per student and skill. A graded course can seed the card. Otherwise the first counted individual answer starts it. Only the first eligible answer on a new UTC day advances the card. A miss is Again, a hinted or slow success is Hard, a fast success above current ability is Easy, and other successes are Good. Recall decays with elapsed time and the student's stability scale. A read adds `kappa × (1 − recall)` to variance subject to the ceiling, leaving stored ability intact. A proven skill's review date targets 90% retention by default. [Memory update and intervals](memory.py)

**Proof.** The read model reports mean mastery as the chance of passing the reference item with guessing removed. Cautious mastery evaluates that same probability at `theta − 0.674 × sqrt(effective variance)`. Proof uses the updated variance at the event. [Mastery probabilities](belief.py) · [Transition rules](mastery.py)

| Transition | Trigger |
| --- | --- |
| New → practising | A first counted observation establishes practice history. An untouched skill can already have a strong prior. |
| Practising → proven | Cautious mastery reaches 0.80, at least two distinct questions have been passed, and the last counted individual answer was not a miss. A total can move an already eligible student's estimate across the threshold because the implementation checks the gate after any counted observation. |
| Proven → due | The read time reaches the stored due date. The stored status remains proven until a counted individual answer settles the review. |
| Due → proven or practising | A successful review renews proof and schedules the next review. A miss clears the distinct-pass history, removes the due date and requires fresh proof. A miss before the due date retains proven status. |

## 5. Hand the planner a goal-specific skill map

`Engine.read_many(student, skills, now)` returns a view per skill containing status, ability, effective variance, mean and cautious mastery, recall, due date, observation count, passed items and prior source. It can construct an unseen skill's starting estimate on demand. `Onboarding.skill_maps` reads the goal targets and their immediate prerequisites together. Each target becomes an entry with its graph weight, view and any blocking skill IDs. [Read model](engine.py) · [Map construction](onboarding.py)

| Map group, in decision order | Meaning for the consumer |
| --- | --- |
| Proven | The status is proven or due. The view distinguishes current proof from a review that is due. |
| Probably known | Cautious mastery is at least 0.70. The estimate can unlock a dependent skill while still lacking formal proof. |
| Locked | The target is below the known threshold and at least one immediate prerequisite is neither proven nor probably known. Its IDs appear in `waiting_on`. |
| Ready | The target still needs work and all its immediate prerequisites meet the known criterion. |

The reveal counts **Ready + Locked** goal targets. It is a count of remaining skill gaps, not a readiness percentage or a count of courses. An unmapped goal yields an explicitly unmapped result and a course-fallback message. The programme fallback can supply diagnostic questions, but the reveal itself does not build a course plan.

For example, consider a goal that needs skill B, which requires A. If A is below the known threshold and B still needs work, B is Locked and names A. Once A becomes Probably known, B can become Ready on the next map read. If B later meets the proof gate, it leaves the gap count. When B's review falls due it stays in the Proven map group with a due view. A failed due review reopens the gap if B's updated cautious estimate falls below the known threshold.

## 6. Persist, replay and improve the estimates

Postgres separates curriculum data (`kg_*`) from prototype data (`p2_*`). Profile, goal, claim and course grade records feed time-aware fact lookup. `p2_student` holds the individual memory scale. `p2_topic_state` is the current materialised student–skill state. `p2_answer_log` holds the original event and one decision record per affected skill, including weights, prediction, before/after ability and variance, review grade, status and dates. This is the evidence path for explaining why a view changed. [Schema](schema.sql) · [Database operations](store.py)

The live engine groups updates and log appends in one transaction, checks for an already logged event ID, locks existing student skill rows and rejects an event older than an affected stored state. Replay rebuilds states in event order using the same core, the facts recorded by that time, earlier onboarding evidence, logged student scale and recorded config, item and FSRS versions. Replay still consults the available curriculum graph for tags and prerequisites. Reproducing a historical decision therefore also depends on those relationships. A current-state read applies forgetting as of the supplied time. Historical reconstruction uses the log. [Engine and replay](engine.py)

| Offline job | What changes and when |
| --- | --- |
| [Item calibration](calibrate.py) | A question's initial rank-derived seed is frozen. New observations adjust difficulty using pre-answer ability and uncertainty. The batch limits individual updates and anchors the bank's mean shift against its seeds. It publishes a numbered item version. |
| [Prior fitting](prior_fit.py) | Replays students' first counted skill answers, partitions by student and compares predictive log loss. Defaults require 200 first answers and at least 0.002 improvement on held-out students to adopt a config. |
| [Memory tuning](tuner.py) | With sufficient review history (default 1,000), fits pooled FSRS weights. Adoption requires beating the active weights and review ladder on held-out students. Course-seeded cards are excluded from the fit. Student stability scales are fitted against the selected weights. |

An engine instance loads active config, item version and FSRS weights at construction. A newly constructed engine picks up published versions. These batch modules have runnable entry points. Their existence does not establish that a nightly scheduler is deployed. [Runtime configuration](engine.py) · [Run instructions](README.md)

## 7. Coverage against the problem statement

| PS decision | What Prototype 2 supplies | Work beyond the prototype's output |
| --- | --- | --- |
| Diagnose skills, goals, reliability and constraints (§2.2) | Source-stamped facts, weighted evidence, goal-aware adaptive assessment, uncertainty and prerequisite gaps. | Interpret additional preferences and real-world feasibility constraints when assembling a plan. |
| Select individualised learning activities (§2.3) | Banked diagnostic assessment selection, skill priorities via goal weights, blockers, probable knowledge and evidence of mastery. | Select institute courses by verified KB code, electives, minors, open resources, practice or projects. Allocate milestones and avoid redundant assignments using the skill views. |
| Produce a valid, realistic plan (§2.3) | Programme, semester, weekly budget, session length and constraints are available. Skill prerequisites determine map eligibility. | Validate course prerequisites, offerings, credit limits, eligibility, combinations, calendar and time across semesters. Skill readiness alone does not establish enrolment eligibility. |
| Adapt to performance, interests and overrides (§2.4) | New answers and scores alter estimates. Reads expose review needs and refreshed gaps for recorded goals. A weak grade and a strong interest can coexist in the model. | Turn changes into a revised plan, handle course rejection and module-completion activity, explain trade-offs, and offer feasible alternatives. |
| Demonstrate and explain mastery (§§2.4–2.5) | Item-level proof, recall, due reviews, decision records, diagnostic reasons, prerequisite blockers and a per-goal gap count. | Validate goal-level readiness through appropriate projects, mocks or interviews, retain plan versions and present conversational explanations across sessions. |

The [prototype tests](tests/) exercise the estimator, onboarding, replay and offline updates against a graph-backed Postgres fixture. The [recorded onboarding evaluation](out/onboarding_eval.json) compares diagnostic and prior configurations on 24 synthetic students for the software-engineering goal (seed 7). Its measures concern learner-state estimation. Semester-plan validity and real student outcomes require separate evaluation. [Evaluation driver](eval_onboarding.py) · [Onboarding design and evaluation notes](ONBOARDING.md)
