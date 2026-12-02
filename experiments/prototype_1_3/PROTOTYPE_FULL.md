# The prototype, in full (`experiments/prototype_1_3`)

Status on 2026-11-14, branch `wbs/5.1-research`, after commit `70d3b64` plus the uncommitted D017 switches described in sections 17 to 21. Stream 5 (tech-2). This one file replaces `PERSONALISATION_PIPELINE.md` and `PIPELINE_FINAL.md`.

This is the pipeline that takes one student, builds their semester plan and their weekly plan, and changes both as their results come in. Every number below is read from the code, and each section names the file it lives in. For the wider picture this sits in (the `app/` planner, the `engine/` contracts, the five-layer architecture of D009), see `full_pipeline_detailed.md` in this folder. That file was written before the changes listed in section 13 and is older than this one where the two differ. Sections 1 to 16 describe the baseline rules, which are still the default. Sections 17 to 21 describe what a run can switch on with `--preset d017`.

It is an **experiment**, not the product engine. T020 decides which parts of it move into `engine/`.

---

## Contents

1. [The pipeline on one page](#1-the-pipeline-on-one-page)
2. [Data the pipeline reads](#2-data-the-pipeline-reads)
3. [From graph and student files to a seed (`realdata.py`)](#3-from-graph-and-student-files-to-a-seed-realdatapy)
4. [The student's starting belief (`event_store.py`, `kt_engine.py`)](#4-the-students-starting-belief)
5. [The semester plan (`macro.py`)](#5-the-semester-plan-macropy)
6. [The weekly plan (`micro.py`)](#6-the-weekly-plan-micropy)
7. [From an answer to a new belief (`normalizer.py`, `kt_engine.py`, `kt_variants.py`)](#7-from-an-answer-to-a-new-belief)
8. [Triggers: when the plan changes (`triggers.py`)](#8-triggers-when-the-plan-changes-triggerspy)
9. [Repairs, holds and options (`micro.py`, `divergence.py`)](#9-repairs-holds-and-options)
10. [Every plan is checked, saved and explained (`verify.py`, `event_store.py`, `narrate.py`)](#10-every-plan-is-checked-saved-and-explained)
11. [The simulator and the full run (`real_run.py`, `full_run.py`)](#11-the-simulator-and-the-full-run)
12. [Results on the current data](#12-results-on-the-current-data)
13. [What changed on 14 Nov](#13-what-changed-on-14-nov)
14. [Assumptions, data exceptions and open questions](#14-assumptions-data-exceptions-and-open-questions)
15. [How to run it](#15-how-to-run-it)
16. [File map](#16-file-map)
17. [Switchable rules: status of each change](#17-switchable-rules-status-of-each-change)
18. [The three D017 rules as built](#18-the-three-d017-rules-as-built)
19. [Pilot runs](#19-pilot-runs)
20. [Assumed, not measured, and what other streams owe](#20-assumed-not-measured-and-what-other-streams-owe)
21. [Running the 20-minute demo, checks, and what was left undone](#21-running-the-20-minute-demo-checks-and-what-was-left-undone)

---

## 1. The pipeline on one page

```mermaid
flowchart TD
    KG[Knowledge graph<br/>stream 4, kg/cs] --> SEED[Seed builder<br/>realdata.build_seed]
    PROG[program.json<br/>semesters + slots] --> SEED
    STU[Student profile<br/>stream 2] --> PROF[Profile adapter<br/>realdata.profile_dict]
    SEED --> KGOBJ[KnowledgeGraph<br/>graph.py]
    PROF --> PRIOR[Starting belief per topic<br/>event_store.priors + kt_engine.init_skill]
    KGOBJ --> MACRO[Semester plan<br/>macro.solve_macro, CP-SAT]
    PRIOR --> MACRO
    MACRO --> WEEK[Weekly plan<br/>micro.build_week]
    PRIOR --> WEEK
    WEEK --> VERIFY{Verifier<br/>verify.verify_plan}
    VERIFY -- ok --> SAVE[Save version + delta<br/>event_store.save_plan]
    VERIFY -- violation --> REJECT[PlanInvalid: nothing saved]
    SAVE --> EXPLAIN[Explanation<br/>narrate.narrate]
    SAVE --> STUDENT((Student works<br/>through the week))
    STUDENT -- each answer --> EVENT[Evidence event]
    EVENT --> NORM[Normalise<br/>normalizer.normalize_signal]
    NORM --> KT[Belief update<br/>kt_engine / kt_variants]
    KT --> TRIG[Triggers T1-T4<br/>triggers.detect_triggers]
    TRIG --> WEEK
    CMD[Commands: reject a course,<br/>change goal, admin edit] --> MACRO
```

In words:

1. **Data in.** The knowledge graph (courses, leaf topics, prerequisites, questions, notes, goal links) and the programme file (which course runs in which semester, which elective slots exist) become a seed. A student's profile (completed courses, grades, skill claims, hours per week, current semester) becomes a `StudentProfile`.
2. **Starting belief.** Every leaf topic gets a belief: a Beta distribution over the student's grade on it, plus a probability that it is mastered. A passed course or a skill claim raises the starting point but never counts as proof.
3. **Semester plan.** A constraint solver (CP-SAT) places courses in the remaining semesters. For a CSE student every compulsory course goes in its own semester and every elective slot gets exactly one course, picked by goal fit. Institute rules (credit and hour caps, prerequisites) are hard limits.
4. **Weekly plan.** The week gives about 60% of the student's hours to the current semester's courses and the rest to the goal. Topics the student says they know get a short check (up to three separate quick questions). Topics that need work get a lesson (a note, a worked exercise, practice questions).
5. **Check, save, explain.** An independent verifier re-derives every rule. A plan that breaks one is never saved. A valid plan is saved as a new version with a record of what changed and why, and a sentence-level explanation.
6. **Adapt.** Each answer updates the belief on its topic. A clear pass can mark a topic proven (T1), a struggle builds a repair path (T2), a completed-but-unproven topic holds back what depends on it (T3), and evidence that disagrees with the goal produces two options for the student (T4). The week is rebuilt from the new belief. The semester plan changes only on a command (reject a course, change goal, an admin edit).

The same `compose` step builds every plan, whatever caused it, so a live answer, an admin edit and a replay of the log give the same plan.

---

## 2. Data the pipeline reads

### 2.1 The knowledge graph (stream 4)

Pulled with `experiments/kg/pull.sh` into `experiments/kg/base/` (git-ignored). The graph on disk when this was last checked is `4de3343` of `origin/wbs/4.1-knowledge-graphs` (the figures in this file were measured on `1d32a5d`), recorded in `experiments/kg/base/SOURCE.json`. The branch head is `4e1b405`, not tested here. `kglib.GRAPHS` points at `base/cs/`.

The CSE graph (`base/cs/cse/out/graph.json`) holds:

| Item | Count |
| --- | --- |
| Courses | 129 (33 compulsory, 33 departmental electives, 63 interdisciplinary electives) |
| Leaf topics (the unit everything is measured on) | 1,587 |
| Questions | 3,254 in the CSE graph |
| Notes (study material chunks) | 1,586 |
| Goals with topic links | 2 (software engineer, AI engineer) |
| `requires` edges (topic prerequisites) | 1,943 |
| `tests` edges (question to topic) | 4,440 |
| `covers` edges (note to topic) | 2,137 |
| `needs` edges (goal to topic, with a relevance weight) | 2,022 |

Each question node carries `format` (mcq, msq, short, numeric, long, proof, code) and `marks` where it came from a past paper. No question has a time field.

### 2.1b External material (graph `4de3343`, T019, D016)

`base/cs/ext/` holds material from outside the institute: 473 new leaf skills in 12 area files (`ext/courses/area_*.json`), 126 external courses and web sources with 6,537 resources (`ext/resources/*.json`: 3,542 teach, 1,258 discussion, 1,119 practice, 604 video, 14 platform; each links to up to 4 skills with a weight and has a licence and a link), and goal links in `base/cs/goals.json` (software engineer 1,546 skills, AI engineer 1,308). Everything is `proposed`: no person has checked it. `realdata.load_external` reads it. The built `cse/out/graph.json` does not include it.

What the pipeline does with it, and what it does not: [section 6.6](#66-learning-resources-and-self-study) and `EXTERNAL_DATA_NEEDS.md`.

### 2.2 The programme file

`base/cs/cse/program.json` lists the compulsory courses by semester and the elective slots:

| Semester | Compulsory | Slot |
| --- | --- | --- |
| 1 | 6 first-year courses | |
| 2 | 6 first-year courses (IKX01 is new in `1d32a5d`) | |
| 3 | CSX06 to CSX10 | HSS-I |
| 4 | CSX11 to CSX14, CSX16 | IDE-I |
| 5 | CSX19 to CSX22 | IDE-II |
| 6 | CSX25 to CSX27, CSX64 (capstone) | DE-I |
| 7 | CSX65 (summer internship), CSX66 (project I) | DE-II, DE-III, HSS-II, IDE-III |
| 8 | CSX67 (project II) | DE-IV, DE-V, DE-VI |

Slot sizes: DE-I 6, DE-II 5, DE-III 6, DE-IV 5, DE-V 7, DE-VI 4, HSS-I 11, HSS-II 7, IDE-I 16, IDE-II 16, IDE-III 13 options.

### 2.3 Students (stream 2)

`experiments/prototype_1_3/pull_students.sh` copies `evals/students` from `origin/wbs/2.1-synthetic-profiles` (commit `695d104`) into `data/real/students/` (git-ignored). 63 synthetic students: 60 profiles plus 3 named personas. Each has a visible profile (what the app may read) and a hidden truth file (true mastery, used only by the simulator to answer questions and to score).

- Branches: 25 CSE, 13 mechanical, 8 electrical, 5 chemical, 5 civil, 4 engineering physics, 3 economics.
- Goals: founder 15, software engineer 12, AI engineer 9, designer 8, higher studies 8, finance 6, civil services 5. Only software engineer and AI engineer have topic links in the graph.

---

## 3. From graph and student files to a seed (`realdata.py`)

### 3.1 Courses (`build_seed`)

Each graph course becomes a `Course` (`graph.py`):

| Field | How it is set |
| --- | --- |
| `credits` | from the graph (half credits kept, e.g. 4.5) |
| `semester` | the programme semester |
| `semester_offered` | Odd or Even, from the semester |
| `course_type` | Core stays Core; DE, IDE and HSS become `Open_Elective` (so a non-CSE student's elective cap applies to them) |
| `elective_slot` | DE-I to DE-VI, HSS-I/II, IDE-I to III, from `program.json` (`elective_slots`) |
| `weekly_workload_hrs` | L + T + P from the L-T-P-C string; 0 for CSX65 (summer) |
| `prereqs` | only ordinance 8.4(a): every first-year compulsory course before any course of semester 5 or later (IKX01 excepted, section 14). Course-to-course prerequisites from leaf links are switched off (`MIN_PREREQ_LINKS = None`): none are invented. Leaf-level `requires` still order the weekly plan |
| `teaches` | leaf -> depth: 1.0 when the leaf came from the syllabus, 0.8 otherwise |

The seed also carries `programme` (the graph's programme name), which is how the pipeline knows a student is in the programme the catalogue holds (`KnowledgeGraph.follows_programme`).

### 3.2 Study material (`build_seed`)

For each leaf topic:

- **Note** (reading): the note with the strongest `covers` edge. 20 minutes, a default (notes have no length field).
- **Exercise** (active_exercise): a worked question, a longer format (not MCQ or short) where the topic has one. Minutes from section 3.3, at least 10.
- **Quiz items**: every other question that tests the leaf, quick formats (MCQ, MSQ, short) first. Minutes from section 3.3.

Totals in the current seed: 3,918 quiz items, 649 exercises, 319 notes. Of the 1,587 leaves, 932 have no question at all, 128 have one, 88 have two and 439 have three or more.

### 3.3 Question time (`question_minutes`)

The graph has no time per question, so it is estimated and each item says how:

- **from marks**: marks x 1.8 minutes, where the question has marks (past papers). 1.8 is a 100-mark end-semester paper over 3 hours.
- **format median**: the median marks of the question's format x 1.8, where it has none. Medians on the data: MCQ 2, MSQ 2, short 3, numeric 4, proof 4, code 5, long 6. So an MCQ is about 4 minutes, a long question about 11.
- At least 2 minutes.

### 3.4 Goals

A goal is a set of target leaves, each with a required level of 0.70 (`GOAL_LEVEL`) and a weight. For software engineer and AI engineer the targets and weights come from the graph's `needs` edges (`kg_goal_weights`): 1,019 and 1,003 leaves. The other five goals have no topic map, so they have no targets.

### 3.5 The student (`profile_dict`)

| Profile field | From the student file |
| --- | --- |
| `completed_courses` | course codes, mapped to graph codes by `data/real/course_alias.json`; grade point / 10; a course with no grade shown gets 0.5 (a bare pass); an F (grade point under 4) is not completed (ordinance 13.2) |
| `self_declared_skills` | each card claim becomes a claim on every leaf of that card: beginner 0.25, intermediate 0.55, advanced 0.85 |
| `programme` | the programme name |
| `current_semester`, `last_semester` | from the file; the plan covers these |
| `cgpa` | from the file (0.0 with `cgpa_known=False` when not shared) |
| `remaining_open_electives`, `next_sem_credit_headroom` | from the file's constraints |
| `weekly_hours_available` | hours per week; the week's budget is this x 60 minutes |

---

## 4. The student's starting belief

`event_store.priors` builds one `SkillKTState` per leaf with `kt_engine.init_skill`:

| Source | Strength `tau` | Starting mean `m0` | P(mastered) |
| --- | --- | --- | --- |
| A completed course that teaches the leaf at depth 0.5 or more | 3.0 | 0.5 x grade + 0.5 x cohort mean (0.75) | grade, clipped to [0.30, 0.80] |
| A self-declared skill | 2.0 | the claimed level | 0.55 |
| Nothing | 2.0 | cohort mean 0.75 | 0.55 |

The belief is a Beta distribution with `alpha = tau x m0` and `beta = tau x (1 - m0)`. Several courses teaching one leaf are combined by the best grade (`combine_grades`, baseline; variant V4 uses a coverage-weighted mean).

From the Beta, `_gates` derives:

- `predicted_mean = alpha / (alpha + beta)`
- `lcb_25`: the 25th percentile (a cautious lower bound)
- `conformal_ci_90`: the mean +/- 0.18 for STEM topics (0.22 Humanities)
- `routine_unlocked`: P(mastered) >= 0.85 and at least 3 assessments
- `proficiency_demonstrated` (**proven**): routine unlocked and `lcb_25` >= 0.70

A passed course marks its topics `module_completed` but never proven: the student has to show it (section 6.3). Onboarding claims seed the prior and never enter the evidence log.

---

## 5. The semester plan (`macro.py`)

### 5.1 Which courses can be planned (`candidates`)

A course is a candidate when it teaches an unmet goal target, is one of the goal's courses, was asked for by the student, is a prerequisite of a candidate, or **belongs to the student's programme** (section 5.3). Completed courses are skipped. A course is excluded, with the reason kept, when the student rejected it, their CGPA is under its cut-off, or a prerequisite is unknown or cannot be planned.

### 5.2 The model

CP-SAT, one worker, seed 0, at most 5.0 deterministic time units. One boolean `x[course, semester]` per candidate and remaining semester. Every rule is a **named group** guarded by an assumption literal, so a conflict can be named:

| Group | Rule |
| --- | --- |
| `OFFERED_<c>` | a course runs only in its programme semester; a backlog (programme semester already passed) can be retaken in a later semester of the same parity (`allowed_in`) |
| `PREREQ_<p>_BEFORE_<c>` | an unfinished prerequisite is planned in an earlier semester |
| `CREDIT_CAP_S<s>` | extra credits only (not the programme's own courses) within `next_sem_credit_headroom` for the current semester, and `max_credits_per_sem` after it (unset on real data) |
| `TOTAL_CREDIT_CAP_S<s>` | all credits in a semester, compulsory load included, <= 28 (ordinance 8.4(b)) |
| `CONTACT_HOURS_CAP_S<s>` | L + T + P hours a week <= 32 (8.4(b)) |
| `OPEN_ELECTIVE_SLOTS` | electives beyond the programme's own slots <= `remaining_open_electives` |
| `ONE_PER_SLOT_<slot>` | at most one course per elective slot, counting one already completed |
| `PROGRAMME_CORE_<c>` | (CSE) every compulsory course still ahead is planned, in its own semester |
| `PROGRAMME_SLOT_<slot>` | (CSE) every slot still ahead holds exactly one course |
| `MUTEX_<a>_<b>` | two courses that cannot share a semester |
| `USER_PLACE_<c>_S<s>` | a student's request to place a course in a semester |

Compulsory courses not planned by the solver still count toward the credit and hour caps of their home semester (`graph.fixed_load`).

**Objective.** A course's value is the sum, over the goal's unmet targets it teaches, of the target's weight x the course's depth on it, plus 1 if it is one of the goal's courses. The solver maximises `value x (n + 1) x 10 - (semester offset) x 10 - course index`: most goal coverage first, then earlier semesters, then course-code order. So in an elective slot the option that serves the goal best wins, and when no option serves the goal, the first option in code order wins.

### 5.3 Programme requirements (CSE students only)

`requirements(profile, kg)` applies only when the student's programme is the catalogue's (`follows_programme`). From the current semester on:

- **cores**: compulsory courses not completed whose semester is between the current and the last.
- **slots**: slots whose semester is still ahead and that no completed course already fills.
- **backlog_cores** and **missed_slots**: the same for semesters already passed. These are **reported, not forced**: the student may retake them, but the planner does not assume when.

Before solving, `blocked()` checks each requirement: if a prerequisite is neither completed nor able to run in an earlier semester (recursively), the requirement is reported with that reason instead of being forced.

### 5.4 When the rules cannot all be met

If the model is infeasible:

1. **Programme requirements first.** Solve without them, then add them back one at a time, keeping each one that still fits (feasibility checks stop at the first solution). The ones that do not fit are named.
2. **Then student requests.** A deletion filter finds a minimal unsatisfiable set of groups (MUS) and drops one student request in it at a time.
3. An institute rule is never dropped. If only institute rules conflict, the solver raises an error.

The plan carries a `programme` record:

```json
{
  "required": ["CSX06", "CSX07", "..."],
  "slots": {"DE-I": {"course": "CSX29", "pick": "goal fit"},
            "HSS-I": {"course": "HSX03", "pick": "no goal signal: first option"}},
  "not_placed": {"CSX19": "needs CEX01 first, and CEX01 cannot run before semester 5"},
  "backlog_cores": ["IKX01"],
  "missed_slots": []
}
```

A compulsory course cannot be rejected, whether it is still ahead or a backlog from an earlier semester. Three layers enforce this: `Buddy.reject_course` raises; the solver ignores a rejection of a compulsory course (`macro.candidates`), so one written straight into the profile (an admin edit, an import) does not drop it either; and the verifier refuses any plan that leaves one out with the reason `REJECTED_BY_STUDENT` (`verify._programme_violations`). Tested in `tests/test_real_data.py::test_no_path_removes_a_compulsory_course`. Rejecting a slot option swaps in another option of the same slot. If every option of a slot is rejected, the slot is reported as `ALL_OPTIONS_REJECTED`.

### 5.5 Example: S028 (CSE, semester 3, software engineer)

| Sem | Courses | Credits |
| --- | --- | --- |
| 3 | CSX06-CSX10 + HSX03 (HSS-I) | 21 |
| 4 | CSX11-14, CSX16 + CBX01 (IDE-I) | 22 |
| 5 | CSX19-22 + CBX02 (IDE-II) | 21 |
| 6 | CSX25-27, CSX64 + CSX29 (DE-I) | 19 |
| 7 | CSX65, CSX66 + CSX36 (DE-II), CSX46 (DE-III), HSX25 (HSS-II), CBX03 (IDE-III) | 21 |
| 8 | CSX67 + CSX61 (DE-IV), CSX62 (DE-V), CSX59 (DE-VI) | 17 |

The six DE picks are "goal fit". The HSS and IDE picks are "no goal signal: first option", because the software-engineer goal has no topics in those courses.

---

## 6. The weekly plan (`micro.py`)

`build_week` is computed from the current state alone. Its budget is `weekly_hours_available x 60` minutes.

### 6.1 Order of the week (real data, with current courses)

`current_courses` are the courses the semester plan puts in the current semester (only courses with a programme semester count; the mock seed keeps its old order).

1. **Repairs that serve a current course** (T2 remediation, T4 option-A paths whose topic is in a current course or leads to one), up to half of the academic share (`REPAIR_SHARE = 0.5`).
2. **Each current course's slice.** The rest of the academic share (`academic_share`, default 0.60 of the week, an admin rule) is split equally across the current courses. Each course fills its slice with its own topics in the course's order, each topic after its unproven prerequisites (`course_topics`).
3. **The academic share's remainder**, over all current courses, interleaved.
4. **Goal repairs**, up to half of the time left.
5. **Goal lessons**: the goal's unproven targets and their unproven ancestors, foundations first (`needed_micro`).
6. **Leftover time**: repairs, then current courses again.

An earlier-semester topic enters only as an unproven prerequisite of a current course's topic, placed just before it. If the student completed that earlier course, the topic is due a check, not a lesson.

Without current courses (the mock seed), the old order stands: checks, repairs, then the goal's topics.

### 6.2 Blocks

Each topic in the week is a block with a `reason`:

| Reason | What it is |
| --- | --- |
| `BRIDGE_VERIFY` | a check on a topic flagged completed-but-unproven |
| `COURSE_PATH` | a lesson for a current course (the block names the `course`) |
| `GOAL_PATH` | a lesson for the goal |
| `REMEDIATE:<topic>` | a step of a T2 repair path |
| `CLOSE_GAP:<topic>` | a step of a T4 option-A path |

**A lesson** (`bundle`): the note (if the student's preferred modality matches, else the first note), the exercise, and quiz items until the lesson is at least 65% active practice (`LESSON_ACTIVE`). If the topic has too few questions for that, the lesson drops the note. This keeps the week above the 60% active rule the verifier enforces.

**A check** (`bridge`): as many **separate** questions as checks are left (up to 3, `GATE_N`), MCQ and short only (MSQ counts as quick). A topic with no quick question falls back to its other questions. Questions rotate by the number of checks already taken, so a new check asks questions not asked before while there are any. All of them are answered in the same week, so a topic can reach its 3 checks in one sitting.

Every question item carries its `format` and `time_basis` (`marks` or `format median`).

### 6.3 What is left out, and why

- `held`: waits on a check (T3, section 9.2).
- `deferred`: behind a topic being repaired, or no time left this week.
- `no_material`: nothing in the catalogue to schedule.
- `no_check_material`: due a check, but no question exists for it. The topic cannot be confirmed until one is written.
- `unverified`: all completed-but-unproven topics in view.

Blocks are finally reordered so a prerequisite always comes before its dependent (`prereqs_first`).

### 6.4 Example: S028, week 1 (480 minutes)

30 blocks, 81 items. About 287 minutes on CSX06-CSX10 (checks on C basics, number systems and Boolean algebra that the semester 3 courses need, then first lessons in Discrete Mathematics and Optimization Techniques), about 193 minutes on the software-engineer goal. 9 of 14 checks hold 3 separate MCQs; 23 topics are listed as `no_check_material`.

### 6.6 Learning resources and self-study

- **Recommended resources.** Every lesson block (course, goal, repair) carries up to three `recommended` resources for its topic: one to read, one video, one to practise with, best cover weight first (`KnowledgeGraph.learn_from`). A student whose preferred modality is video sees the video first. A discussion thread or a platform link appears only when nothing else exists. Each has its title, link, licence and external course. A resource has no minutes, produces no evidence and takes none of the week's budget; the verifier checks that it names a resource that covers the topic and has a link. Checks carry none: a student confirming something they know does not need a reading list, and a failed check starts a repair, which does.
- **Self-study list.** The goal's external skills have no questions, so they cannot be checked or proven and never enter the blocks (the loop would repeat them every week). Each week the plan lists up to 5 (`self_study`), foundations first, only when the student's CSE prerequisites look known (predicted mean at least 0.50), each with its resources. The list repeats until the data has a completion signal.

---

## 7. From an answer to a new belief

### 7.1 An answer is an event (`schemas.EvidenceEvent`)

student, topic, item, signal type (`diagnostic_quiz`, `active_exercise`, `tma_project`, `final_exam`, `module_completion`), raw score 0-100, attempts, time spent, expected time, day, assessment weight.

### 7.2 Normalise (`normalizer.normalize_signal`)

- `module_completion` returns no score: it marks completion and never grants mastery.
- Weight `w` = base weight x (1 + assessment weight / 100). Base weights: quiz 1.2, exercise 1.8, project 3.3, final exam 5.0.
- `y_eff` = score / 100 x attempt penalty x time penalty. Attempt penalty `exp(-0.15 x (attempts - 1))`. Time penalty `exp(-0.10 x max(0, time ratio - 1.5))`.
- A fast wrong answer (time ratio under 0.15 and score under 50) is probably a guess: its weight x 0.30.

### 7.3 Update (`kt_engine.update_skill`, baseline V0)

1. **Item difficulty**: `y_adj = sigmoid(logit(y_eff) - d_i)`, `d_i` from the frozen calibration (an easy item counts for less).
2. **Forgetting** since the last event: `g = max(0.90, exp(-0.002 x days))`; alpha and beta are scaled by `g`.
3. **Grade buckets**: `alpha += w x y_adj + 0.05`, `beta += w x (1 - y_adj)`.
4. **Mastery (HMM)**: the prior P(mastered) is updated by the likelihood of `y_adj` under Beta(8.0, 1.8) if mastered and Beta(2.2, 4.2) if not, tempered by `kappa = clip(w / 3, 0.25, 1.5)`; then a transit chance of 0.15 to become mastered.
5. **Miss streak**: `y_eff` under 0.50 adds a miss; 0.70 or more resets it.
6. Gates recomputed (section 4).

### 7.4 The belief variants (`kt_variants.py`)

One generic update switched by a `Config`, each a named variant for T010 and T020:

| Variant | What it changes |
| --- | --- |
| V0 baseline | `kt_engine` as above (a test proves equality) |
| V1 powerlaw | power-law forgetting with a stability that grows on passes; alpha, beta and P(mastered) pulled toward a weak prior together |
| V2 powerlaw_project | V1, plus projecting an idle student's belief to today when the planner reads it |
| V3 scaled_transit | the 0.15 transit scaled by the score and weight |
| V4 weighted_prior | coverage-weighted mean of course grades, not the best |
| V5 symmetric | no +0.05 on alpha per event |
| V6 all | V1 to V5 together |
| **V7 floor_decay** | forgetting that lowers the mean toward a retained floor of 0.30 with a 60-day half-life, at every update and when the planner reads the belief |

V7 decay over `dt` idle days: `r = 0.5^(dt / 60)`; mean `m -> 0.30 + (m - 0.30) x r` (only when above 0.30); strength `n -> r x n + (1 - r) x 2.0`; P(mastered) `-> r x p + (1 - r) x 0.20`.

`full_run.py` uses V7 by default (`--engine`). `real_run.py` and the orchestrator itself default to V0.

---

## 8. Triggers: when the plan changes (`triggers.py`)

`detect_triggers` compares the belief before and after an event. Priority when several fire: T7, T6, T5, T2, T3, T1, T4.

| Trigger | Fires when | Effect |
| --- | --- | --- |
| **T1** fast-forward | the topic becomes proven | the topic leaves the week; its dependents may start |
| **T2** struggle | 2 misses in a row, or `y_eff` under 0.50 with P(mastered) under 0.60 | a repair path for the topic (section 9.1) |
| **T3** completed, unverified | a `module_completion` event on a topic not proven | the topic needs a check; its dependents are held (section 9.2) |
| **T4** interest vs evidence | a goal topic with at least 4 results and under 20% chance of reaching the goal's level | two options offered (section 9.3) |
| **T5** student override | the student rejects a course or asks for a placement | the semester plan is solved again |
| **T6** goal switch | the goal changes (or option B is chosen) | the semester plan is solved again; everything learned carries over |
| **T7** admin edit | a score edit (then replay), a new course, a rule change | the affected students are re-planned |

T1 to T4 rebuild only the week. The semester plan is kept as it is. T5 to T7 solve it again.

---

## 9. Repairs, holds and options

### 9.1 T2 repair paths (`micro.remediation_path`)

Two methods:

- **baseline**: every unproven ancestor with `lcb_25` under 0.70, foundations first, then the topic.
- **ra4kt** (default): which prerequisites to repair is chosen by a small optimisation. For each masked ancestor (low `lcb_25`, not proven), a counterfactual level `r_k` is fitted by 25 gradient steps (step 0.25) to raise the predicted chance of passing the target, `f = sigmoid(logit(P_target) + 2.0 x sum(w_k x (r_k - r_orig_k)))`, with `w_k = exp(-0.7 x distance to target)` and small penalties for moving far (0.1) and for distance (0.001). Prerequisites are taken in order of contribution until `f` reaches 0.80. They are then ordered by a greedy nearest-neighbour tour from the target, reversed (TSPP); if that breaks a prerequisite, topological order is used.

A path is pruned once its topics are proven.

### 9.2 T3 holds (`micro.t3_holds`)

A completed-but-unproven topic is **flagged**. A dependent waits until the flagged prerequisite's gate opens. The gate rule is a setting (`t3_unlock`):

- `routine` (default): P(mastered) >= 0.85, at least 3 assessments, and the latest result not a miss.
- `proven`: only proof opens it.
- `bridge_pass`: the latest result is a clear pass (>= 0.70).

The hold passes through ordinary unproven topics and stops at proven ones. Repair paths are exempt (they are prescribed sequences).

### 9.3 T4 options (`divergence.py`)

- **Option A, close the gap**: the unproven weak prerequisites, then the topic, until its estimate reaches 0.75. The plan shows the cost: how many strong results (at 0.90) the belief needs to get there.
- **Option B, pivot**: the other goal the evidence fits best, by mean `lcb_25` over its topics. A goal that also needs the diverging topic is ranked last.

The student's choice is stored; everything else is derived again from the current state.

### 9.4 Coverage (`coverage.py`)

Computed from data alone. For the goal: topics covered by a planned or completed course, topics only self-paced (material but no course), and topics with no material. Level: `full` (a reviewed goal with nothing missing), `partial`, `unreviewed` (nobody has declared it complete) or `none`. Eligibility limits (a CGPA cut-off, a rejected course) never lower the level; their topics move to self-paced study.

### 9.5 CPI standing (`ordinance.standing`)

The plan carries the student's standing against ordinance 12.1(a): `ok`, `watch` (within 0.5 of 5.0), `below`, `may_not_continue`, or `unknown`. It is advice, written in code; the planner never refuses a plan for it.

---

## 10. Every plan is checked, saved and explained

### 10.1 The verifier (`verify.verify_plan`)

Independent of the solver: it imports neither OR-Tools nor the planner, and re-derives every rule from the catalogue and the profile. A plan with any violation raises `PlanInvalid` and is not saved.

Semester plan: semesters in range; known courses; no course twice; each course in its programme semester (backlogs by parity); CGPA cut-offs; not already completed; not rejected; extra-credit cap (programme courses excluded); total credits <= 28 and hours <= 32 per semester, compulsory load included; prerequisites earlier; open-elective cap; at most one course per slot; mutex pairs; and for CSE students every compulsory course present in its semester and every open slot holding exactly one course, unless the plan names the gap with a reason.

Week: known topics and items; a proven topic only as a check; total minutes within the budget; at least 60% active practice; prerequisites before dependents; no lesson that waits on a check (T3); held topics waiting on the right checks; coverage not overstated; T4 options naming real topics and goals.

### 10.2 Storage (`event_store.py`)

SQLite, five tables: `students`, `evidence_log` (the source of truth), `student_skill_state` (a cache), `plan_versions` (full plan JSON and the delta JSON per version), `admin_log`. The calibration is frozen at seed time, so replaying the log gives identical state. An admin score edit rewrites one event and replays.

### 10.3 The delta (`schemas.PlanDelta`, `orchestrator.diff`)

Every saved version records: the trigger and reason; belief changes on the topic; courses added, removed and moved; week blocks inserted, pruned and resized; holds added and released; T4 options new, changed or withdrawn; decisions; coverage and standing when they change; and any other field that changed. No version is saved with nothing to show.

### 10.4 Explanation (`narrate.py`)

A template by default. An LLM through `app/llm` (LiteLLM) only when one is passed in (`--llm`, `llm_openrouter.py`); its text is checked, and any course code, topic id (an id with an underscore) or number it names that is not in the facts sends it back to the template. The coverage statement, the T4 options and the CPI warning are always written in code.

---

## 11. The simulator and the full run

### 11.1 Answering (`real_run.py`)

Each student's hidden truth gives a true mastery per leaf: a card's mastery for its leaves, the student's general ability otherwise, plus noise (sd 0.05). For each item in the week:

- chance of a right answer: `0.2 + 0.75 x Phi((mastery - difficulty) / 0.15)`, with the item's difficulty fixed from its id in [0.3, 0.7];
- learning: the truth moves toward 1.0 by 10% of the gap on a right answer, 4% on a wrong one;
- forgetting (optional): the truth decays toward 0.30 with a half-life (`--forget-h`);
- skipped weeks (optional, `--skip-p`).

Score: on the topics the run assessed, the mean absolute error of the final belief against the final truth, next to the error of the starting belief (the "learned nothing" baseline); how many topics are proven; how many proven topics are truly under 0.6 and 0.8.

### 11.2 The full run (`full_run.py`)

For each chosen student: the closed loop for `--weeks`, then two commands (reject a planned DE, then switch between the two mapped goals) so the semester plan is solved again. It writes, to `data/real/plans/full_run/` (git-ignored):

- `<id>_plans.sqlite`: every version
- `<id>_semester_plan.md`: start and end, slot picks, every semester-plan change
- `<id>_weekly_plans.md`: the week the student faced at the start of each week
- `<id>_versions.md`: one row per version
- `summary.md`

Defaults: S028, S026, S013 (CSE) and N01, S004 (other branches); 6 weeks; seed 0; 10% skipped weeks; 60-day forgetting; V7.

---

## 12. Results on the current data

8 weeks, seed 0, 10% skipped weeks, 60-day forgetting, V7, graph `1d32a5d`:

| Student | Branch, goal | Answers | Versions | Belief error | Starting error | Proven (false < 0.8) | Course share of week |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S028 | CSE, software engineer | 543 | 300 | 0.129 | 0.221 | 0 | about 287 of 480 min |
| S026 | CSE, AI | 291 | 211 | 0.059 | 0.163 | 1 (0) | about 107 of 180 min |
| S013 | CSE, designer (no topic map) | 481 | 244 | 0.056 | 0.126 | 2 (1) | all |
| N01 | mechanical, software engineer | 562 | 306 | 0.059 | 0.109 | 2 (1) | |
| S004 | chemical, software engineer | 432 | 248 | 0.077 | 0.104 | 0 | |

0 invalid plans, 0 slot clashes, 0 courses outside their programme semester.

Across all 63 students, the first plan takes 0.2 seconds or less. 23 of the 25 CSE students have every programme requirement met; N02 (no course history) and S020 (32 compulsory courses missing) have named gaps.

Earlier comparison of the belief variants (12 students, 8 weeks, forgetting and skipped weeks, before the course-first week and the new checks):

| Variant | Belief error | Starting error | Proven |
| --- | --- | --- | --- |
| V0 | 0.189 | 0.166 | 149 |
| V6 | 0.181 | 0.169 | 139 |
| V7 | 0.081 | 0.164 | 0 |

---

## 13. What changed on 14 Nov

| Commit | Change |
| --- | --- |
| `a222e12` | run on the 4.2 graph layout; at most one DE per slot |
| `243dd11` | `full_run.py`: every version saved, with reports |
| `44d1ae3` | courses only in their programme semester; V7 floor-decay belief |
| `13030c1` | every compulsory course and exactly one course per slot (CSE); fast relaxation; IKX01 and CSX65 exceptions |
| `7db2a05` | weekly reports step through the run; commands reject a DE and switch between mapped goals |
| `5309ca8` | the week puts the current semester's courses first (60%), then the goal |
| `60a9676` | repairs count on the side they serve, at most half of it |
| `70d3b64` | a check asks separate MCQ or short questions; question times from marks |

---

## 14. Assumptions, data exceptions and open questions

**Assumptions (ours, labelled in the code):**

- 1.8 minutes per mark; the format medians for questions without marks; 20 minutes per note; an exercise at least 10 minutes.
- 60% of the week for current courses (`academic_share`); repairs at most half of their side (`REPAIR_SHARE`); lessons at least 65% active.
- A backlog can be retaken in a later semester of the same parity.
- V7's floor (0.30) and half-life (60 days) are the simulator's own forgetting numbers, so its error is flattering; they need refitting on real data (T010 A1).

**Data exceptions (graph `1d32a5d`, in `realdata.py`):**

- CSX65 (summer internship, 0-0-12) adds no weekly contact hours; counted, semester 7 is 36 hours, over the 32 cap, for every CSE student.
- IKX01 does not gate the third year (ordinance 8.4(a)): no synthetic student has it on record.
- CSX65's credits (3) do not match L + T + P/2 (6); the ordinance test exempts it.

**Known gaps:**

- 932 of 1,587 topics have no question, so they cannot be checked or proven; 252 topics have only 1-2 quick questions, so later checks repeat one.
- Only 2 of 7 goals have topic maps. Students with the other five still get a week from their current courses, but no goal topics.
- The rules apply to CSE only. Students of other branches are planned against the CSE catalogue; `full_run` now skips them unless `--all-branches` is given.
- S043 completed two DE-II courses in the student data (task T021, tech-pm).
- `pull.sh` defaults to `origin/wbs/4.1-knowledge-graphs` (now `4e1b405`). The tested graph is `4de3343`: `experiments/kg/pull.sh 4de3343`.
- Some proven topics are false (2 of 5 proven in the last run were truly under 0.8).
- The closed loop re-plans after every answer, so an 8-week run of 5 students takes over 10 minutes. `--preset d017` re-plans once per topic block instead (section 17).
- None of this is in `app/` or `engine/` yet; T020 decides what moves.

---

## 15. How to run it

```bash
# data (git-ignored copies)
experiments/kg/pull.sh origin/wbs/4.1-knowledge-graphs   # the graph the tests need
experiments/prototype_1_3/pull_students.sh                  # 63 synthetic students

# tests (repo root; one stream-4 graph test fails on 1d32a5d and is not ours)
.venv/bin/python -m pytest -q experiments engine tests \
  --deselect experiments/kg/base/test_build.py::Rules::test_two_files_with_one_course_id_fail

# a full run with every plan version and reports
.venv/bin/python -m experiments.prototype_1_3.full_run --students S028,S026 --weeks 8

# a cohort comparison of belief variants
.venv/bin/python -m experiments.prototype_1_3.real_run --n 12 --weeks 8 --skip-p 0.1 --forget-h 60 --engine V7_floor_decay

# one version's full plan
sqlite3 experiments/prototype_1_3/data/real/plans/full_run/S028_plans.sqlite \
  "select plan_json from plan_versions where version=7" | python3 -m json.tool
```

---

## 16. File map

| File | Role |
| --- | --- |
| `schemas.py` | `SkillKTState`, `StudentProfile`, `EvidenceEvent`, `Calibration`, `PlanDelta` |
| `graph.py` | `Course`, `Resource`, `Goal`, `KnowledgeGraph` (topic graph, distances, slots, programme), mock seed |
| `realdata.py` | graph and student files to seed and profile; question times; data exceptions |
| `ordinance.py`, `rules.py` | institute rules as numbers with their clause; run-time rules (`academic_share`, `t3_unlock`, caps) |
| `kt_engine.py` | priors, the belief update, gates, calibration |
| `kt_variants.py` | V0 to V7 |
| `EXTERNAL_DATA_NEEDS.md` | what the pipeline needs from the external graph nodes (for stream 4) |
| `normalizer.py` | an event to `(y_eff, w)` |
| `event_store.py` | SQLite log, state cache, replay, plan versions |
| `triggers.py` | T1 to T7 |
| `macro.py` | candidates, programme requirements, the CP-SAT model, relaxation, slot report |
| `micro.py` | repair paths (baseline, RA4KT + TSPP), T3 holds, checks, lessons, the week |
| `divergence.py` | T4 offers, option A paths, option B pivots |
| `coverage.py` | the coverage boundary |
| `verify.py` | the independent verifier |
| `orchestrator.py` | `Buddy`: compose, process an event, commands, admin, the delta |
| `narrate.py` | template or checked LLM explanation |
| `settings.py` | the D017 switches and presets, the list of assumed numbers |
| `llm_openrouter.py` | OpenRouter client with timeout, call cap, preflight and counts; reads `.env` |
| `real_run.py` | the simulator and the cohort run |
| `full_run.py` | the full run with reports |
| `tests/` | unit and real-data tests (`test_settings.py`: the D017 switches, the review in the week, the number check) |

---

## 17. Switchable rules: status of each change

Nothing here changes a default. A run opts in with `--preset d017`. The unit tests and the figures in sections 12 and 13 use `baseline`.

| # | Change | Status | Where |
| --- | --- | --- | --- |
| 1 | Proof rule: two passes on different items, latest not a miss, Elo ≥ 0.85 | **Built, behind `proof_rule: bar_elo`** (D017 pick 1) | `kt_engine._gates`, `settings.py` |
| 2 | Struggle: wheel-spin (10 tries, never 3 right in a row) | **Built, behind `struggle_rule: wheel_spin`** (D017 pick 2) | `triggers.struggling` |
| 3 | Review ladder 1, 3, 7, 14, 30, 60, 120 days | **Built, behind `review_ladder`** (D017 pick 3). Unit-tested; a due review reaches the week and the verifier accepts it; 18 versions of S028's pilot plan carry `reviews_due` | `kt_engine.finish`, `micro.build_week` |
| 4 | Question bank for 932 topics with no question | **Not built.** A need for stream 4, section "Needs" below | none |
| 5 | Re-plan once per block, not per answer | **Built, behind `replan: block`**. `Buddy.process_events` | `orchestrator.py`, `real_run.py` |
| 6 | Other branches planned with CSE rules | **Partly.** `full_run` skips them unless `--all-branches`. Loading each branch's own programme file is **not built** | `full_run.py` |
| 7 | One list of assumed numbers | **Built as a list plus a test**, not as one file the code reads | `settings.ASSUMED`, `tests/test_settings.py` |
| 8 | Check numbers in the explanation; time-out the LLM call | **Built and run live** (section 19.2): a preflight and per-run counts catch a wrong key or slug | `narrate.check`, `llm_openrouter.py` |
| 9 | Pin the reference graph | **Recorded, not changed** (below) | `experiments/kg/base/SOURCE.json` |

Item 1 is the one to watch. D017 picked it on two simulators and it costs about 4 more checks per card than today, so it is still the leads' call. **It is not yet D017's rule in cost.** D017 measured per card, where every answer on the card feeds one Elo. Here Elo is per topic (leaf), starting at 0, so a topic needs 16 straight passes to be proven (measured in the unit test). Most topics get 3 checks a week, so this proves very little. Card-versus-leaf is a question for tech-2 (you) before the preset is judged; nothing was tuned. Also, 128 topics have one question, so they cannot get two distinct passes.

### Corrections to the change list as first written

- **Item 2.** The old struggle rule has a second clause: one weak result while P(mastered) is under 0.60 also fires, and the starting value is 0.55. Swapping only the streak would have left that in. Wheel-spin replaces both clauses.
- **Item 5.** The reason to batch is run time and cost, not A4. A4 found per-event, local-patch and full re-plan gave identical plans.
- **Item 8.** The old course-code pattern (two letters, three digits) could not match real codes (`CSX06`, `HSX03`), and the old topic pattern (`micro_...`) could not match real topic ids (`a_star_search`). On real data the check was a no-op. Both are fixed. Whole numbers up to 10 are let through, because "in 2 weeks" is wording, not a fact.
- **Item 9.** `4de3343` is not the newest graph: the 4.1 branch is at `4e1b405`. The graph on disk is `4de3343` and the 233 tests passed on it. `pull.sh` already defaults to the 4.1 branch, so its default now fetches `4e1b405`, which has not been tested here. To stay on the tested graph run `experiments/kg/pull.sh 4de3343`. The line in section 14 of the old file ("pull.sh still defaults to 4.2-me-graph") is out of date.

## 18. The three D017 rules as built

**Proof (`bar_elo`).** Proven when all of these hold: at least 3 assessments, at least 2 distinct items answered at 0.70 or better, no miss streak, and the topic's Elo ability maps to 0.85 or more. Elo is online, K = 0.4, on the logit scale, starting at 0, with the item's calibrated difficulty. Left out of T020's version: the "one unseen and alone" part of the bar, because the pipeline has no such flag on an item.

**Struggle (`wheel_spin`).** T2 fires when a topic has 10 or more assessments and has never had 3 right in a row. It keeps firing while that stays true, as T2 did before. The repair path is unchanged. Like Elo this is per topic, and T020 counted per card. Ten tries on one topic is rare in a week, so T2 almost never fires in short runs (2 times in S028, none in the others).

**Review (`review_ladder`).** When a topic becomes proven it is due a check 1 day later. Each pass on a due review climbs one step. One miss sets the miss streak to 1, and the proof rule needs a streak of 0, so the topic is un-proven at once and leaves the ladder. That is stricter than T020's "two failed reviews". It is a choice to make, not a bug I fixed. A topic that stops being proven drops out of the ladder. Due reviews go first in the week as one short check each, at most 8 a week (`REVIEW_CAP_PER_WEEK`, a guess), and need the run's clock (`store.now_days`). There is no separate demotion rule.

## 19. Pilot runs

### 19.1 Without a model

`python -m experiments.prototype_1_3.full_run --students S028,S026,S013,N01 --weeks 4 --preset d017 --max-minutes 12`, belief V7, seed 0, 10% skipped weeks, 60-day forgetting, graph `4de3343`. N01 is a mechanical student and was skipped by the CSE-only default.

| Student | Answers | Versions | Belief error | Starting error | Proven (false under 0.8) |
| --- | --- | --- | --- | --- | --- |
| S028 | 289 | 66 | 0.122 | 0.263 | 1 (0) |
| S026 | 157 | 82 | 0.058 | 0.070 | 0 |
| S013 | 283 | 76 | 0.058 | 0.105 | 0 |

0 invalid plans. 3 students and 4 weeks took 114 seconds. The `baseline` smoke ran while the test suite ran and the `d017` one ran alone, so the times are rough:

| 2 weeks, S028 | Versions | Time |
| --- | --- | --- |
| `baseline`, per answer | 105 | 74 s |
| `d017`, per block | 33 | 23 s |

What this does and does not show:

- The batch re-plan cuts versions about three times and run time about three times. That is all it shows.
- At 4 weeks nearly nothing is proven under the stricter rule (1 of 138 assessed topics), so **false-Proven cannot be judged from this run**. That count reflects the per-topic port above, not D017. The earlier figures (false-Proven about 45% to 8%) are T020's, on its own simulators.
- Reviews did come due: 18 saved versions of S028's plan carry a `reviews_due` list. Whether they were answered and climbed the ladder was not checked.
- The belief errors are not comparable with section 12 of the old file: different weeks, students and rules.

### 19.2 The full run with a live model

Three students, 4 weeks each, `--preset d017 --llm --llm-max-calls 400`, belief V7, seed 0, 10% skipped weeks, 60-day forgetting, graph `4de3343`, model `openrouter/anthropic/claude-haiku-4.5`. One process per student, side by side, each with its own output folder. Every saved version got a model call.

**What it cost.** 224 calls for the 224 versions (66, 82, 76), plus one preflight call per process, 0 provider errors. The three processes took 209, 250 and 214 seconds, so about 4 minutes of wall time. Run one after another it would be about 11 minutes. Either fits the 20 minutes; a rerun costs the same again, so the numbers below come from two such runs (the second after a fix) and no more.

**The plans** are the same as the run without a model, to the digit: S028 289 answers, 66 versions, belief error 0.122 (start 0.263), 1 topic proven, 0 false; S026 157 answers, 82 versions, 0.058 (0.070), 0 proven; S013 283 answers, 76 versions, 0.058 (0.105), 0 proven. 0 invalid plans. The model only words the explanation.

**Did the model's wording pass the check?**

| Run | Model text used | Fell back to template | Why it fell back |
| --- | --- | --- | --- |
| First full run | 141 of 218 | 77 | 44 the label `LCB25` (see below), 33 a number not in the facts |
| Second full run (percent and decimal spellings accepted) | 166 of 218 | 52 | 44 `LCB25`, 8 a number not in the facts |
| The same saved model texts, checked again after the `LCB25` fix | **210 of 218** | 8 | 8 numbers not in the facts |

- `LCB25` was the check's fault. The facts hold the field `lcb_25`; the model wrote it as `LCB25`, and the widened course-code pattern took that for a course code. The check now accepts a token that matches a field name with or without the underscore.
- The last row is a re-check of the saved model texts against the saved facts, with no new calls. The text of the 210 is the model's own; the live run itself used the older check, so it reports 166.
- The 8 left are numbers the model wrote that the facts do not contain: 200, 30, 32 and 27, 0.465, 0.804, 95%, 16 and 96. The first row shows the model counting things itself ("32 courses", "30 micro-bundles") and the rest look like rounding or rewriting. The fallback worked as designed: those 8 got the template.
- Reading samples: the model's text is a short plan-update paragraph and uses markdown headings, which a template does not. It names topics and numbers correctly where the check passed. Nobody has read all 210 for tone.
- Output: `experiments/prototype_1_3/data/real/plans/e2e2_S028`, `e2e2_S026`, `e2e2_S013` (git-ignored): the plan versions, the reports, and `<id>_explanations.jsonl` with each explanation, its source, and for a rejected one the model's text. `e2e_*` is the first run.

## 20. Assumed, not measured, and what other streams owe

### Assumed, not measured

`settings.ASSUMED` lists these, and `tests/test_settings.py` fails if the code's value drifts from the list. The code still reads each from where it always did.

| Number | Value | Why it is a guess |
| --- | --- | --- |
| Academic share of the week | 0.60 | a product choice |
| Minutes per mark | 1.8 | a 100-mark, 3-hour paper; no timing data |
| Repair share | 0.50 | not tested |
| Lesson active share | 0.65 | set to clear the verifier's 60% |
| Attempt and time penalties | 0.15, 0.10 | not fitted |
| V7 floor and half-life | 0.30, 60 days | the simulator's own numbers, so V7's error flatters it |
| Elo K and proof level | 0.4, 0.85 | D017; two simulators |
| Review cap per week, LLM timeout, default LLM call cap | 8, 10 s, 25 | not measured |
| Note length | 20 min | the graph has no length |

### Needs from other streams

- **Stream 4 (question bank).** 932 of 1,587 topics have no question, so they can never be checked or proven. Ask for at least 3 quick questions (MCQ or short) per topic, starting with topics in compulsory courses. Produce them offline and have a person review them. Do not generate at run time.
- **Stream 4 (other branches).** A mechanical or electrical programme file in the same shape as `program.json`. Until then the demo is CSE-only.
- **Stream 2.** `rounds.py` still does not export correct-Proven share, reached goal or lapsed days (D017). The scorecard cannot weigh the proof rule fairly until it does.

## 21. Running the 20-minute demo, checks, and what was left undone

### Running it

1. **Key.** Put the key after `OPENROUTER_API_KEY=` in `experiments/prototype_1_3/.env`. The file is git-ignored (`.gitignore` line 2). The template is `.env.example` beside it. To change the model, add `OPENROUTER_MODEL=openrouter/<vendor>/<model>`. The default is `openrouter/anthropic/claude-haiku-4.5`; check the slug on openrouter.ai before relying on it.
2. **Run** from the repo root (with `--llm` a one-call preflight runs first and the run stops if it fails):

```bash
.venv/bin/python -m experiments.prototype_1_3.full_run \
  --students S028 --weeks 4 --preset d017 --llm --llm-max-calls 400 --max-minutes 14 --out <folder>
```

   Run it once per student, in parallel, to finish in about 4 minutes (11 sequentially).

   `--max-minutes` stops starting new weeks when the budget is spent; it cannot stop one in progress. Without `--llm` the explanations are the code's templates and no network call is made. With it, at most `--llm-max-calls` (default 25) explanations use the model, 10 s timeout each; the rest, and any rejected or failed one, fall back to the template. The summary line gives the calls, the errors, and explanations by source (llm, template, rejected, llm_error), so a silent fallback shows. `--max-minutes` is checked between weeks only; a run that stops early says so in the summary.
3. **Read** `experiments/prototype_1_3/data/real/plans/full_run/summary.md` (add `--out` to keep runs apart), then each student's `*_weekly_plans.md`.

Checks that ran: the full command from `PERSONALISATION_PIPELINE.md` section 15 (`experiments engine tests`, one stream-4 test deselected) gave 392 passed, 1 skipped, 3 failed. The 3 failures are stream 4's graph tests in `experiments/kg/base/test_build.py` (`test_courses_build_clean`, `test_me_ids_do_not_reuse_cs_ids`, `test_question_and_note_files_pass_every_rule`) on graph `4de3343`; they do not import this package and I did not look into them. All of `experiments/prototype_1_3` passes after the last edit (236 passed), including the 8 new tests in `test_settings.py`; the wider command was not re-run after the final narration fix.

### Not done, on purpose

- No default was changed. Moving `d017` into `engine/` is T020's call, and the leads' on the +4 checks.
- No question text was written.
- Not every explanation is read by a person. The check stops invented course codes, topic ids and numbers; it does not judge tone or completeness.
- Explanations come from one call per saved version, 66 to 82 per student here. `--llm-max-calls` defaults to 25 (`settings.LLM_MAX_CALLS`); a full run needs it above the version count, as in the command above.
