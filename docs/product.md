<!-- prd:01 -->
# Funda: product definition

**Version** 0.2, 2026-11-11. **Owner** product lead. **Targets** the full Adobe problem statement (`docs/PS.md`); submission 2026-12-06.

This is the first written definition of what we are building. It sets the north star, the core loop, the three students we build for, every surface and system, and how the work splits into wings. It says what the product must do. How to build it belongs to each wing's owner.

Markers used throughout:

- **[prototype]** already exists in the design prototype (`funda-product`, `src/base`).
- **[new]** defined here for the first time.
- **[untested]** a claim or number nobody has checked yet. Each one says how we would check it.

Internal document. Anything copied from here into a judge-facing deliverable needs the humanizer pass and `scripts/anonymity-check.sh`. Say "the institute", never its name. Course codes here are illustrative.

---

<!-- /prd:01 -->

## Read this when

This file is the index: north star, principles, vocabulary, the loop and what we're not doing. The rest lives in `docs/product/`, one file per topic, with section numbers unchanged, so "product.md 8.5" still means section 8.5. Edit only inside the `prd` markers; `scripts/product-full.sh` prints the whole PRD in order.

| Sections | File | Read it when | Requirement IDs |
| --- | --- | --- | --- |
| §1 The problem, §4.6, Appendix B | `docs/product/why.md` | You need the reasoning or history behind a choice, or are writing the pitch | none |
| §4.1–4.5 | `docs/product/loop.md` | You build or test anything in the session, week or semester gear | LOOP 19 |
| §5 | `docs/product/explore-converge.md` | You work on the planner, the trial hand, checkpoints or the Fork | EXP 15, FORK 9 |
| §6 | `docs/product/students.md` | You need the three students: demo beats, fixtures, persona evals | STU 15 |
| §7 | `docs/product/surfaces.md` | You build or review any screen: desk, Plan, Board, You, the Professor and dock, Admin | HOME 9, PLAN 6, BRD 18, YOU 6, PROF 11, ADM 6 |
| §8 | `docs/product/systems.md` | You touch cards and proof, points, pace, outside steps, plan changes (8.5), onboarding or the calendar | CARD 14, PTS 14, PACE 5, OUT 6, CHG 6, TIER 4, ADP 11, STR 5, ONB 21, CAL 7 |
| §9 | `docs/product/wings.md` | You need who owns what in the product, or the shared records (9.1) | REC 4, WNG 24 |
| §10.1–10.3 | `docs/product/scope.md` | You decide what's in the MVP (10.2) or what waits | SCP 14, MVP 13 |
| §11, §12 | `docs/product/demo-and-rubric.md` | You work on the demo script or check rubric coverage | DEMO 9, NFR 5 |
| §13, §14, §15 | `docs/product/measures-risks-decisions.md` | You write an eval (13 measures), weigh a risk, or settle an open decision | M 13 |
| Appendix A | `docs/product/journeys.md` | You build the knowledge base, the card catalogue or journey content | none |

**Requirement IDs.** Every must-line has a stable ID for tasks, evals and commits to cite: `**PREFIX-NN**` at the line start, or an `ID` column in tables. This index holds PRN 8 (principles) and NOT 6 (not doing).

<!-- prd:02 -->
## 1. The product in one page

<!-- /prd:02 -->

<!-- prd:04 -->
### What Funda is

Funda is a buddy that knows two things a general chatbot does not: **your institute** (its courses, rules, calendar and past papers) and **what you have actually proven you can do**. It keeps one living plan between those two, and changes that plan when the evidence changes.

### The thesis: proof is the currency

Everything in Funda runs on one currency, **proof**. The plan is built from what you have proven. Study sessions exist to produce proof. The plan adapts when proof arrives or fails to. Readiness for a goal is the weighted sum of proof. Points are earned only by proof.

The prototype already states it: *"Proven means shown, not clicked."* The PS states the same distinction: "the student completed the course" versus "the student demonstrated the required level of proficiency".

### What Funda is not

- **Not a content library.** Adobe said in the doubt session that this is not a course app. Funda teaches enough to get you over the first hill of a skill, then points you to the best outside source and checks you when you return.
- **Not a civil-services app, a coding-practice site or a degree-audit tool.** It is the layer that ties a student's degree, skills and goal together inside one institute.
- **Not a chatbot with a sidebar.** Conversation is available everywhere, but the plan, the cards and the board are the product.

### North star

> Every student always knows the one next thing to do toward the life they want, and can prove they are getting there.

**North-star measure:** readiness gained per student per week on their open journeys (section 13). [untested]

---

<!-- /prd:04 -->

<!-- prd:05 -->
## 2. Principles

1. **PRN-01** **Proof over claims.** Nothing counts as known until it is shown. Claims, ticks and completed courses are recorded, labelled weak, and invited to become proof.
2. **PRN-02** **The institute is the ground.** Every course, rule, resource, place or person Funda recommends exists in the knowledge base and is named by its code or title. When the knowledge base does not cover something, Funda says so and gives the partial route it does have.
3. **PRN-03** **The agent proposes, code checks, the student decides.** The Professor can change the plan, but every change passes the rule checks first and anything significant waits for the student's yes.
4. **PRN-04** **Explore first, converge on evidence.** Holding several goals early is normal and supported. Funda's job is to make exploring cheap and converging well-informed, never to force a choice.
5. **PRN-05** **One next step.** Home never shows a list of ten things. It shows the best step for the time the student has right now.
6. **PRN-06** **Help is free.** Hints, walk-throughs and full answers are never locked or priced. Using them lowers the strength of the evidence, and that is the only cost.
7. **PRN-07** **Show the model.** The student can see everything Funda believes about them, where each belief came from, and can correct or delete it.
8. **PRN-08** **No guilt.** No shaming copy, no manufactured urgency, no punishment for a missed day. Motivation comes from visible progress on something the student chose.

---

## 3. Vocabulary

These words mean one thing each. The brain had no glossary for them before this document.

| Word | Meaning |
| --- | --- |
| **Goal** | What the student wants after graduating, in their words. May be vague at first. |
| **Journey** | The path to one goal. A student may hold up to three journeys while exploring. [prototype: two journeys exist, "SDE-ready" and "Founder-ready"] |
| **Branch** | A named group of cards inside a journey with its own reason, for example "Data structures: round one of almost every interview". Can be archived, cut and restored. [prototype] |
| **Trunk** | The degree itself: semesters, courses, credits and institute rules. Shared by all journeys. Always checked by code. |
| **Sprint** | A short branch with a deadline: a mid-sem, an online assessment, an interview. Opened when needed, stashed when done. [new] |
| **Skill card** | One provable skill. The unit of everything. [prototype] |
| **The bar** | The plain statement on a card of what proves it, for example "70% on a timed medium set". [prototype] |
| **Deeper card** | An optional stretch card beyond what the goal needs, bought with points. [prototype] |
| **Course token** | A course on the trunk. Not collectible. Shows credits, semester and which cards it feeds. |
| **Step** | One doable piece of the plan, sized in minutes. Either a board session or outside work. |
| **Check** | Any moment the student is assessed. Produces evidence. |
| **Evidence** | One recorded fact about what the student did, with a source and a strength (strong, medium, weak). |
| **Proof state** | Where a card stands: Not started, You said so, Practising, Proven, Review due. [prototype] |
| **Readiness** | Weighted share of a journey's cards that are proven. [prototype] |
| **Change** | One versioned edit to the plan, with its reason, cost and who decided. |
| **Checkpoint** | A scheduled or triggered moment where the student reviews their journeys and may converge. [new] |
| **The Fork** | The screen shown at a checkpoint that lays out each journey's evidence side by side. [new] |
| **The Professor** | The agent and its avatar. One voice everywhere. [prototype] |
| **The Board** | The live teaching surface where the Professor teaches a card and the student is checked. [prototype] |
| **The desk** | Home. Where the Professor's work for the student is waiting. [new framing] |
| **Wing** | One workstream with one owner (section 9). |

---

<!-- /prd:05 -->

<!-- prd:06 -->
## 4. The core loop

The PS names six stages: Assess, Personalise, Learn, Practise, Adapt, Demonstrate Mastery. For the student we compress them into four verbs:

> **Plan → Do → Prove → Adapt**

The loop turns at three speeds. All three must work for the MVP, because each one feeds the next.

| Gear | Turns every | Student's question | What comes out |
| --- | --- | --- | --- | --- |
| **Session** | 5 to 30 minutes | "What do I do right now?" | Evidence on one card |
| **Week** | 7 days | "Am I on track, and what changed?" | A handful of plan changes |
| **Semester** | about 16 weeks | "Is this still the right goal, and what do I register for?" | A journey decision and next semester's trunk |

<!-- /prd:06 -->

<!-- prd:15 -->
### 10.4 Not doing

- **NOT-01** A computer-controlling tutor for desktop software. It cannot run in an offline web app.
- **NOT-02** Live web search at run time. The PS forbids it.
- **NOT-03** Selling anything.
- **NOT-04** Leaderboards that rank students against each other.
- **NOT-05** Naming conditions, personality types or diagnoses.
- **NOT-06** Passing invented data off as real. Synthetic profiles and paths are labelled as synthetic. Traceability is scored, and Adobe asked us to work with integrity.

---

<!-- /prd:15 -->
