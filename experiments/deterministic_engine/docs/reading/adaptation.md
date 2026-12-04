# Reading: the adaptation pipeline
_Research notes by tech-2, saved 2026-11-12. Text kept as written; only the tables and maths were reformatted._

## How to read this

These are one person's research notes, not an agreed design. Under "No inherited spec" (CLAUDE.md), nothing below is a Funda feature until the team agrees it. Where the notes differ from what the team has already agreed, the dated decision wins until someone proposes a change (D008):

| These notes say | The team has | Where |
| --- | --- | --- |
| Store state in SQLite, graph in NetworkX | Postgres with Apache AGE | D005, D009 |
| 2–3 programmes, e.g. Chemical and Mechanical; 20–30 skills, 100–300 micro-topics | CSE and AIDS graphs, about 1,500 leaf skills each | `kg/` on `wbs/4.1-skill-graph`, D004 |
| Store only metadata and links; not a content app | Same, but Funda teaches enough to get over the first hill of a skill | `docs/product.md` ("Not a content library") |
| Dual gate: P(L) ≥ 0.85, N ≥ 3, LCB₂₅ ≥ 0.70 | The bar sits on the card; leaf evidence rolls up | D010 (proposed) |
| Doubt-session quotes | The team's own notes on that session | `docs/product/why.md`; `docs/PS.md` beats both |

The named methods (`SoftGrades_KT_Recommended`, RA4KT, TSPP, conformal intervals) and the figures (16 µs replay, under 15 ms re-plan) have no sources or measurements here yet. They are candidates for T010's experiments, each to be compared against the simplest baseline:

| T010 slot | Sections below |
| --- | --- |
| A1 proof-state moves | Stage 1 signals, Stage 2 state engine, dual gate |
| A3 diagnosis in 12 questions or fewer | Feature 2 (cold-start diagnostic) |
| A4 re-planning after an event | Stages 3–5, triggers T1–T7, PlanDelta |
| A6 detecting struggle | T2, attempt and time penalty, rapid-guess rule |
| R1 first plan | Stage 4B (CP-SAT, MUS) |

---

## 1. Six critical clarifications from the Adobe doubt session Q&A

**Planning and routing over content hosting.** The product is a personalised planning and routing buddy, not an LMS or content-hosting app. You do not need to build video players or host textbook chapters; you only store rich catalogue metadata and external links (such as NPTEL or YouTube links that open on click without backend outbound calls).

**LLM-as-grader or LLM-as-planner alone is disqualified.** Adobe explicitly stated: "Personalisation and adaptivity must be algorithmic, and the method should be consistent and, to a reasonable extent, deterministic. Grading the same thing ten times should not give ten different results. Simply passing the data to an LLM and asking it to grade is not acceptable." Your deterministic `SoftGrades_KT_Recommended` engine and constraint solver directly satisfy this requirement.

**Zero web search and 100% seed-catalogue grounding.** Every recommended course, NPTEL/MIT OCW module, practice problem, club, faculty member, and internship milestone must exist in your local seed database. No web search tools or external database calls are permitted at runtime.

**Live judge signal injection via admin panel.** Evaluators will test Adaptation (15%) by injecting live signals during evaluation, such as adding a new course to the catalogue, editing a student's score, changing a rule, or simulating a strong versus weak mid-semester quiz, and verifying that the plan updates on the very next turn.

**Anonymised IIT data with real structural metadata.** To comply with Inter IIT anonymity rules, course codes, club names, and faculty names must use generic/anonymised identifiers (e.g., CS201, Robotics & AI Club, Prof_ML_01) while preserving real credit rules, syllabus mappings, and prerequisite structures.

**Broad competency mapping for non-curriculum goals (UPSC, startups, MS).** For goals outside the curriculum like UPSC or startups, you do not need topic-by-topic external syllabi. Instead, map student strengths to relevant institute electives (e.g., Humanities electives for a UPSC optional subject) and seed-database clubs/incubation cells. If a goal lacks full coverage in the database, return a partial roadmap from available data and explicitly state the coverage boundary.

## 2. Complete feature matrix required for the final product

To satisfy all seven rubric dimensions, your final docker-compose application needs these eight core product features:

| Feature module | PS section | Core capability and algorithmic requirement |
| --- | --- | --- |
| 1. Multi-programme seed knowledge graph | 2.1 | Covers 2–3 programmes in depth (e.g., B.Tech Chemical Eng, Mechanical Eng, CS/Minor) with 20–40 anonymised courses, 100–300 modules/OER lessons, 20–30 skills, 100+ tagged assessment questions, plus clubs, faculty labs, and exam timelines. |
| 2. Cold-start onboarding and short adaptive diagnostic | 2.2, 7 | Collects transcript grades (τ = 4, λ = 0.5), self-declared skills/interests (τ = 2), and constraints. Runs a 5-to-8 question Item-Response/Binary-Search diagnostic over the skill graph to establish baseline P(L) and LCB₂₅. |
| 3. Multi-semester and weekly constrained planner | 2.3 | Generates a semester-by-semester schedule (courses, electives, minors, milestones) and weekly schedule (OER + active practice) respecting credit caps, CGPA cutoffs, prerequisites, mutex pairs, and weekly hours. |
| 4. 6-signal telemetry and mastery engine (`SoftGrades_KT_Recommended`) | 2.4 | Processes assessment scores, exercise performance, attempt counts, time spent, missed-topic streaks, and module completions in O(1) time (16 µs replay) with domain-calibrated 90% conformal intervals. |
| 5. Dual-gate mastery and completion separator | 2.4 | Separates `course_completed` from `proficiency_demonstrated`. Routine module progression requires P(L) ≥ 0.85 ∧ N ≥ 3; content-skipping and skill certification require LCB₂₅ ≥ 0.70 plus capstone/mock-interview clearance. |
| 6. Multi-trigger adaptation and plan diff engine | 2.4, 7 | Dynamically mutates the micro-plan (via RA4KT + TSPP) or macro-plan (via CP-SAT/DAG re-solve) upon quiz failure, mastery skip, interest-evidence divergence, goal switch, course rejection, or admin edit, storing `Plan_Version` diffs. |
| 7. Multi-turn conversational buddy (LiteLLM) | 2.5, 5 | Explains what changed, why specific course codes/OERs were chosen, and what trade-offs exist. Handles side questions, negotiates impossible requests using Minimal Unsatisfiable Subsets, and retains long-term memory. |
| 8. Live admin governance and one-click reset API/UI | 6 | Allows evaluators to edit student grades, inject new courses/rules, inspect SQLite/Postgres via Adminer, trigger immediate plan re-computation, and execute a full state reset between judge test runs. |

## 3. How to structure the knowledge graph for end-to-end adaptation

To adapt plans across both micro-topics (weekly concepts, remedial quizzes) and macro-academics (semester courses, minors, career milestones), structure your NetworkX directed acyclic graph (persisted as JSON/SQLite tables) into 4 node layers and 5 edge types.

### A. The 4 node layers

**Goal and track nodes (`GoalNode`).** E.g., `GOAL_SWE`, `GOAL_DATA_ANALYTICS`, `GOAL_MS_RESEARCH`, `GOAL_UPSC`, `GOAL_STARTUP`. Stores required target competencies, target mastery thresholds, and mandatory capstone gates.

**Macro curriculum and milestone nodes (`MacroNode`).**
- Institute courses: `course_code` (anonymised, e.g., CS201), `title`, `credits`, `semester_offered` (Odd/Even/Both), `course_type` (Core/Dept_Elective/Open_Elective/Minor), `min_cgpa`, `weekly_workload_hrs`.
- Beyond-coursework milestones: `ProjectNode`, `InternshipTimelineNode`, `MockInterviewNode`, `ExamTimelineNode` (GATE/GRE/UPSC), `ClubOrLabNode` (anonymised clubs and faculty research groups).

**Micro-topic / skill nodes (`MicroSkillNode`).** The 20–30 core skills (e.g., `skill_dsa`, `skill_linear_algebra`, `skill_dbms`) broken down into 100–300 granular micro-topics (e.g., `micro_pointers`, `micro_recursion`, `micro_dp_memoization`, `micro_eigenvalues`, `micro_sql_joins`). Each `MicroSkillNode` has a precomputed undirected/directed pedagogical distance matrix D(kcᵢ, kcⱼ) for RA4KT coherence and TSPP remedial path sorting.

**Learning and assessment resource nodes (`ResourceNode`).**
- Open/institute modules: NPTEL, SWAYAM, MIT OCW lectures, course notes (`modality` ∈ {short_video, reading, interactive_lab}, `duration_mins`, `source_url`).
- Active practice and assessments: coding problems, case studies, diagnostic questions (`activity_type` ∈ {active_exercise, quiz_item, project_checkpoint, timed_mock}, `difficulty_d_i`, `expected_time_mins`, `rubric_key`).

### B. The 5 edge types

| Edge | Between | Meaning |
| --- | --- | --- |
| `REQUIRES_PREREQ` | Micro → Micro and Course → Course | Hard prerequisite dependencies. |
| `TEACHES_MICRO` | Course/Resource → Micro | Maps courses and OER modules to the exact micro-topics they cover, weighted by coverage depth. |
| `ASSESSES_MICRO` | Exercise/Quiz → Micro | Connects each question or coding task in your 100+ item bank to its target micro-topic. |
| `CONTRIBUTES_TO_GOAL` | Micro/Macro → Goal | Weighted importance w_goal(k) of each skill or milestone for a specific career goal. |
| `SIMILAR_SUBSTITUTE` | Course/Resource ↔ Course/Resource | Precomputed skill-overlap similarity edges so the planner can swap an elective or OER instantly when a student rejects a recommendation. |

## 4. Complete end-to-end adaptation pipeline architecture

Here is the deterministic 6-stage pipeline that takes any signal from Section 2.4 or the admin panel and adapts the student's plan from end to end.

```
[Incoming Event: Quiz / Exercise / Module Complete / Goal Change / Course Reject / Admin Edit]
                                              │
                                              ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1: Event Sourcing & 6-Signal Telemetry Normalizer                                  │
│ • Appends raw event to SQLite `evidence_log` (supports instant 16 µs Admin replay)       │
│ • Normalizes score, attempt count, and time spent into effective score y_eff & weight w  │
└─────────────────────────────────────────────┬────────────────────────────────────────────┘
                                              │
                                              ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 2: Deterministic State Engine (`SoftGrades_KT_Recommended` + Conformal Wrapper)    │
│ • Updates per-micro-topic & per-skill Beta(α, β), HMM mastery P(L), and LCB_25           │
│ • Computes 90% domain-calibrated conformal interval [y_hat - q_d, y_hat + q_d]           │
│ • Evaluates "Completed Course" flag vs "Demonstrated Proficiency" (Dual Gate)            │
└─────────────────────────────────────────────┬────────────────────────────────────────────┘
                                              │
                                              ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 3: Deterministic Adaptation Trigger Classifier                                     │
│ • Evaluates 7 mathematical conditions:                                                   │
│   [T1] Fast-Forward Skip  [T2] Micro Struggle / Repeated Miss  [T3] Completed != Mastered│
│   [T4] Soft Interest-Evidence Divergence  [T5] Student Override / Impossible Request     │
│   [T6] Mid-Journey Goal Switch            [T7] Live Admin Catalogue / Score Edit         │
└──────────────────────┬─────────────────────────────────────────────┬─────────────────────┘
                       │ (Micro-Level Trigger: T1, T2, T3)           │ (Macro-Level Trigger: T4, T5, T6, T7)
                       ▼                                             ▼
┌─────────────────────────────────────────────┐ ┌──────────────────────────────────────────┐
│ STAGE 4A: Micro-Graph Adapter (RA4KT + TSPP)│ │ STAGE 4B: Macro Multi-Semester Re-Solver │
│ • Prunes mastered intro nodes (if T1)       │ │ • Re-runs CP-SAT / DAG Scheduler over    │
│ • Runs RA4KT + Actionability Mask + TSPP    │ │   remaining semesters & weekly budgets   │
│   over micro-topic subgraph (if T2/T3)      │ │ • Extracts Minimal Unsatisfiable Subset  │
│ • Packs [OER + Active Practice + Checkpoint]│ │   (MUS) if student override is invalid   │
└──────────────────────┬──────────────────────┘ └────────────────────┬─────────────────────┘
                       └──────────────────────┬──────────────────────┘
                                              │
                                              ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: Deterministic Verifier & Plan Version Diff Generator (`Plan_vN -> Plan_vN+1`)   │
│ • `verify_plan()` checks 0 credit, prerequisite, CGPA, time, or redundancy violations    │
│ • Generates structured JSON diff: `{added_nodes, removed_nodes, shifted_semesters, why}` │
└─────────────────────────────────────────────┬────────────────────────────────────────────┘
                                              │
                                              ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6: LiteLLM Context-Bounded Narrator & Trade-Off Explainer                          │
│ • Receives ONLY current state summary + structured Plan Diff + binding constraints       │
│ • Explains what changed, why specific course codes/OERs were chosen, and trade-offs      │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

### Stage 1: encoding all 6 Section 2.4 behavioural signals into deterministic maths

Section 2.4 requires your buddy to adapt to assessment scores, exercise performance, number of attempts, time spent, topics repeatedly missed, and course module completion. Instead of passing these loosely to an LLM, normalise them deterministically in Stage 1 before calling `SoftGrades_KT_Recommended`:

**Assessment scores and exercise performance** (s ∈ [0, 100]): scaled to y_raw = clip(s / 100, 0.01, 0.99) and adjusted for item difficulty dᵢ.

**Number of attempts** (a ≥ 1) **and time spent** (t_spent vs. t_expected): if a student solves an exercise on attempt 4 after spending 3× the expected time, their effective proficiency is lower than a first-try solve. Compute an attempt and time penalty factor:

$$\psi(a, t) = \exp\left(-\gamma_a \max(0, a - 1)\right) \cdot \exp\left(-\gamma_t \max\left(0, \frac{t_{\text{spent}}}{t_{\text{expected}}} - 1.5\right)\right)$$

with γ_a = 0.15, γ_t = 0.10. The effective score fed into `SoftGrades_KT_Recommended` is y_eff = clip(y_raw · ψ(a, t), 0.01, 0.99).

Conversely, if a student submits an incorrect answer in < 15% of t_expected (rapid guessing), down-weight the observation precision w ← 0.3w and log a `rapid_guess_warning`.

**Topics repeatedly missed** (`streak_missed` counter): maintain an integer counter `consecutive_misses[micro_id]` in the student state table. Every time y_eff < 0.50 on a micro-topic, increment `consecutive_misses[micro_id] += 1` (reset to 0 when y_eff ≥ 0.70).

**Course module completion** (`completed_only` vs. `demonstrated_proficiency`): when a student marks a course or video module "Completed" (or enters a pass grade without diagnostic verification), set `module_status = "COMPLETED"`. Do not set `skill_status = "MASTERED"` until the dual gate (P(L) ≥ 0.85 ∧ N ≥ 3 ∧ LCB₂₅ ≥ 0.70) is satisfied by tested assessment/exercise evidence.

### Stages 2 and 3: the 7 adaptation triggers and exact system actions

Every time Stage 2 updates the student's state table, Stage 3 runs a deterministic rule switchboard that maps the state change to an exact graph mutation:

| Trigger and signal (Section 2.4 / Q&A) | Exact trigger condition | Deterministic pipeline action (Stage 4A / 4B) |
| --- | --- | --- |
| **T1: Fast-forward / mastery skip** (student demonstrates mastery early) | P(L_k) ≥ 0.85 ∧ N_k ≥ 3 ∧ LCB₂₅(k) ≥ 0.70 | **Prune and advance:** immediately removes all remaining introductory OER lessons and basic exercises for micro-skill k from the weekly plan. Unlocks the outer fringe (next dependent micro-topics in the DAG) and shifts saved hours to the next bottleneck skill. |
| **T2: Micro-topic struggle / repeated miss** (low quiz score, high attempts/time, or missed streak) | `consecutive_misses[k] >= 2` OR (y_eff < 0.50 ∧ P(L_k) < 0.60) | **RA4KT + TSPP surgical remediation:** runs RA4KT over the student's failed micro-topic history on the local subgraph around k. Identifies the minimal unmastered prerequisite micro-topics, sorts them bottom-up via TSPP, and injects a [preferred-modality OER + active practice set + checkpoint quiz] bundle into the current week's plan. |
| **T3: "Completed" without "demonstrated proficiency"** (module finished or course passed with weak diagnostic) | `module_status == "COMPLETED"` AND (LCB₂₅(k) < 0.70 OR N_k < 3) | **Bridge and verify gate:** refuses to unlock advanced dependent courses/milestones. Keeps the skill flagged as Completed – Proficiency Unverified in the UI and schedules a targeted 15-minute active diagnostic/practice bridge before dependent topics unlock. |
| **T4: Interest–evidence divergence** (stated goal/interest conflicts with grades) | P(grade_k ≥ G_req) < 0.20 after N_k ≥ 4 on a core goal prerequisite (e.g., Linear Algebra for Data Science) | **Soft gap surface + dual-path option:** surfaces the exact confidence interval gap in the UI. Generates two concrete plan adjustments: Option A (close the gap) adds foundational prerequisite OER + practice hours to bring k to ≥ 0.75 before taking the advanced elective; Option B (pivot goal/track) shows an alternative track aligning with the student's highest-performing skills. |
| **T5: Student override / course rejection / impossible request** (user rejects a course or asks for an invalid schedule) | User command mutates `locked_out_courses` or adds custom constraint C_user | **Substitute search or MUS relaxation:** if valid, queries `SIMILAR_SUBSTITUTE` edges in the KG to replace the rejected course with an alternate elective or NPTEL + active project bundle covering the same micro-skills. If infeasible (e.g., exceeds credit cap or misses prerequisite), extracts the Minimal Unsatisfiable Subset (MUS), states the exact rule conflict, and outputs the closest valid plan. |
| **T6: Mid-journey goal change** (student switches e.g. from Core ChE to SWE or UPSC) | `student.goal_id` updated from G_old → G_new | **State-preserving macro re-solve:** retains 100% of the student's `SoftGrades_KT_Recommended` skill states and completed courses (transferable skills like Programming or Statistics automatically carry over). Re-runs the macro CP-SAT/DAG scheduler against G_new's competency vector for the remaining semesters. |
| **T7: Live admin edit / judge signal injection** (admin edits a score, adds a course, or changes a rule) | Admin API/UI writes to `evidence_log`, `courses`, or `academic_rules` | **16 µs replay + delta re-plan:** replays `evidence_log` in 16 µs, re-runs the macro/micro planner against the updated catalogue, increments `plan_version`, and surfaces the updated plan on the very next chat turn or page refresh. |

### Stage 5: plan versioning and structured diffing (PlanDelta)

Section 2.5 requires the system to explain "How their learning plan has changed" and retain "plan versions, past decisions" across sessions.

Never overwrite a plan silently. Store every generated plan in a `plan_versions` table (`version_id, student_id, trigger_type, trigger_event_id, plan_json, created_at`) and compute a deterministic `PlanDelta` object between `v_prev` and `v_curr`:

```json
{
  "plan_version_from": 3,
  "plan_version_to": 4,
  "trigger": "T2_MICRO_STRUGGLE_REPEATED_MISS",
  "trigger_evidence": "Scored 38% (3 attempts, 42 mins) on quiz_recursion_02; consecutive_misses=2",
  "kt_state_change": {
    "skill_dsa.micro_recursion": {"prev_lcb25": 0.61, "new_lcb25": 0.44, "ci_90": [0.38, 0.64]}
  },
  "micro_plan_diff": {
    "deferred": ["mod_dp_intro_video", "ex_dp_knapsack_01"],
    "inserted_by_ra4kt_tspp": [
      {"step": 1, "id": "oer_call_stack_vis", "type": "short_video", "hrs": 1.0},
      {"step": 2, "id": "ex_base_case_tracing", "type": "active_coding", "hrs": 1.5},
      {"step": 3, "id": "quiz_recursion_checkpoint", "type": "diagnostic_quiz", "hrs": 0.5}
    ]
  },
  "macro_semester_diff": "UNCHANGED (Sem 6 CS201 retained; weekly buffer absorbed 3.0 hr remediation)"
}
```

### Stage 6: context-bounded LiteLLM narration and conversation loop

In Section 5 and Section 7 (Engineering 10%), you are graded on context management, token cost, robustness to LLM timeouts, and a clean LLM vs. deterministic split.

How to structure each LiteLLM call: do not dump the entire database into the prompt. Pass a compact ~800-token structured payload containing:

- `student_summary`: branch, year, CGPA, current goal, and constraints.
- `kt_snapshot`: only the active goal skills with their mean, 90% conformal interval, LCB₂₅, and Completed vs. Demonstrated status.
- `latest_plan_delta`: the exact JSON diff from Stage 5.
- `retrieved_catalogue_slice`: only the 5–10 candidate courses/OERs/milestones relevant to the current turn (strictly from the local seed DB).

**Graceful fallback (timeout/rate-limit resilience).** Because Stages 1 through 5 are 100% deterministic Python, if the cloud LLM times out or hits a rate limit during judging, your backend still updates the plan, renders the visual PlanDelta diff in the UI, and returns a clean deterministic template explanation, ensuring zero crashes.

## 5. Concrete recommended build order for your team right now

1. **Lock the seed knowledge graph schema** (`data/seed/`): finalise the JSON/CSV files for 2–3 programmes (e.g., B.Tech Chemical Eng, B.Tech Mechanical Eng, CS Minor/Electives) with anonymised course codes, micro-topic DAG edges, OER bundles, active coding/case-study exercises, and milestone nodes (projects, mock interviews, anonymised clubs/labs), plus the one-click reset script.
2. **Wire Stage 1 and Stage 2** (`SoftGrades_KT_Recommended` + conformal wrapper): connect the 6-signal normalizer (score, attempts, time_spent, consecutive_misses, module_completed) to your SQLite `evidence_log` and `student_state` tables.
3. **Wire Stage 4A** (RA4KT + TSPP micro-adapter) **and Stage 4B** (CP-SAT / DAG macro-adapter): connect the 7 deterministic triggers (T1–T7) so any quiz submission, course rejection, goal switch, or live admin edit produces an updated, verified PlanDelta in under 15 milliseconds.
4. **Build the simulation harness** (`src/simulate_adaptation.py`): script multi-semester journeys for beginner, intermediate, and strong personas (including the Section 7 test: "the same persona's plan after a strong versus a weak mid-semester quiz") so judges can trigger and visually compare adaptations in one click.
