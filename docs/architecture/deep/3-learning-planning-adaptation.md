# Architecture deep v1, part 3: student model, planning, tutor, adaptation (§6–§9)

Part of [architecture_deep_v1.md](../architecture_deep_v1.md). D009 is the authority for this part: the engine's function names, the shared records, the events and who decides what. The tables and states below are the draft's proposals. Streams 5 and 6 map them onto D009 and T007 or drop them.

## 6. Student data: goals, evidence, mastery, privacy

### 6.1 Profile

A profile holds **official facts**, **self-reported signals**, **derived observations** and **demonstrated skills**. Each item records its origin and reliability, because the PS requires the source of every item and says self-declared skills are weak until evidence backs them.

| Proposed table | Purpose | D009 record |
|---|---|---|
| `students` | Programme, year, semester, account | — |
| `student_academics` | CGPA, completed courses, source, verified, effective date | Fact |
| `student_goals` | Journeys, dates, priority, goal-skill map version | Fact |
| `student_preferences` | Minutes/week, exclusions, format | Fact (constraints read back to the student) |
| `student_memory_items` | Value, source, confidence, forgettable, contested | Fact |
| `student_skill_state` | Per leaf skill: state, last check, review due | Derived by `update_mastery` |
| `student_evidence`, `assessment_attempts` | Immutable attempts, hints, grading method, weights | **Evidence** |
| `goal_skill_requirements` | Goal → approved leaf skills, required level | Curated KG |

**Memory:** forgetting a preference removes it from active use. It never erases immutable Evidence or rule history. A contested inference leads to review or a test-out (YOU-04).

### 6.2 Mastery is derived by code, not by the LLM

Evidence is recorded per **leaf skill** and rolled up to **cards** (D009 §4, T007 default). The draft's states (`unassessed → claimed → practising → provisionally_proven → proven → due_for_review`) are a proposal for T007. The thresholds come from **EXP A1** (default: the PRD bar, gated by a mastery probability), review timing from **EXP A2** (FSRS-style) and the diagnostic from **EXP A3** (Elo-adaptive). T010 reports on 17 Nov. Two onboarding questions are a diagnostic, not proof.

```mermaid
flowchart TD
    CLAIM["Self-claim"] -->|"weak signal"| STATE["Skill state"]
    ANSWER["Attempt"] --> GRADE["Keyed grader / rubric (EXP M1)"]
    PROJECT["Project / milestone"] --> VERIFY["Verification policy"]
    GRADE --> EVID["Evidence (append-only)"]
    VERIFY --> EVID
    EVID --> CALC["update_mastery (EXP A1)"]
    CALC --> STATE
    STATE --> GAP["Goal gap + readiness"]
    GAP --> EV["events: mastery_changed / review_due"]
    EV --> ADAPT["adapt → Change records"]
    ADAPT --> NEXT["next_step on the Desk"]
    NEXT --> ANSWER
```

**Grading (D009 §5, BRD-12/13):** on the Board, the component's own code computes the correct answer. Keyed questions (MCQ, numeric with tolerance, structured tasks, sandboxed code tests if supported) are graded by code only. For open answers the LLM **proposes** a rubric grade; code runs a stability check, and low confidence means **no update**. The student can contest. Guided attempts and hint use are recorded, and they don't count as independent proof. Answer keys and rubrics never reach student-facing retrieval.

**Readiness:** a transparent calculation (approved goal skills covered over required, how fresh the evidence is, unknowns shown). `forecast` gives readiness by date (Monte Carlo over the mastery model, D009 §4). No LLM-made "placement probability".

## 7. Planning: academic validity + skill path + time

Two linked layers:

1. **Skill path:** goal → required leaf skills → minus proven skills → graph prerequisites (reviewed edges only; proposed edges are advice) → candidate activities.
2. **Academic plan:** catalogue, offerings, CGPA and minor rules, electives, credits, course prerequisites, semester sequence, exclusions → `plan(student)` → `check(plan)`.

```mermaid
flowchart TD
    GOAL["Journeys + dates"] --> MAP["Goal → skill requirements"]
    MAP --> GAP["Minus proven skills"]
    GAP --> GRAPH["Reviewed prerequisites"]
    GRAPH --> ACT["Eligible courses, notes, exercises, projects"]
    FACTS["Official catalogue + rules + calendar"] --> SOLVER["plan(): CP-SAT over pruned candidates (EXP R1)"]
    ACT --> SOLVER
    STUD["CGPA, credits, hours, preferences"] --> SOLVER
    SOLVER --> VAL["check(plan): independent validator"]
    VAL -->|"valid"| OPT["Rank objective + trade-offs"]
    VAL -->|"infeasible"| ALT["Minimal conflict set + verified repair"]
    OPT --> SNAP["Immutable plan version"]
    ALT --> SNAP
    SNAP --> TODAY["next_step"]
```

- **Hard constraints** (no LLM can waive them): official prerequisites, credits per semester, offerings, CGPA eligibility, programme requirements, elective slots, exclusions, available time, deadlines.
- **Soft constraints:** goal coverage, shortest useful path, workload balance, interest, prior progress, no re-teaching proven skills, low churn.
- The planner returns a valid plan, or a named blocker with the best valid alternative ("not possible" plus an option). It never invents a course. The LLM only parses goals and writes the reasons (D009 §4).
- **`next_step` is a fixed rule**, but two versions exist. D009: review due > struggling prerequisite > lead journey's next core card. HOME-09: sprint deadline > lapsing review > card that unblocks the most > shared card while exploring > lead journey's next card, filtered to the minutes available. Flagged as OQ-14.
- **Source hierarchy:** official rules can block enrolment. A `requires` edge between skills can recommend preparation, never block enrolment. Students from other programmes are supported only as far as their rules are loaded; any unknown constraint is shown as unknown.
- **Fork:** compare journeys on proof, cost and overlap (`docs/product/explore-converge.md` §5.6; EXP-07 front-loads cards shared by several journeys). `fork` / `forecast` compute it; the Professor explains it; the student chooses.

## 8. Professor turn and the Board lesson

The Professor is the **turn pipeline** of D009 §3, not a free agent: guard → route → context → handler → validate → reply → emit events. The handler calls engine functions and never computes counts, eligibility, schedules or keyed grades itself. Context is a small, always-included **student card** plus tool fetches on demand (layout: **EXP P1**). Replies are scenes or components plus citations (schema in T008).

The Board lesson is one handler's state machine. The diagram below is the draft's engineering view. The product arc is BRD-02–08 (Why this matters → Build it → The rule → Your turn → Walk it → On your own → Say it back), with evidence strengths in `docs/product/surfaces.md` §7.3: "Your turn" right first try = strong, "Walk it" = medium, "On your own" = strong, "Say it back" = medium and rubric-graded. Stage names in code should follow the BRD IDs.

```mermaid
stateDiagram-v2
    [*] --> ResolveSkill
    ResolveSkill --> RetrieveReviewedContent
    RetrieveReviewedContent --> Explain
    Explain --> WorkedExample
    WorkedExample --> GuidedAttempt
    GuidedAttempt --> IndependentAttempt
    IndependentAttempt --> Grade
    Grade --> Remediate: failed / misconception
    Remediate --> IndependentAttempt: fresh variant
    Grade --> Reflect: correct
    Reflect --> RecordEvidence
    RecordEvidence --> UpdateMastery
    UpdateMastery --> EmitEvents
    EmitEvents --> [*]
    Explain --> SideQuestion: /btw
    GuidedAttempt --> SideQuestion: /btw
    SideQuestion --> ResumeSavedStage
    ResumeSavedStage --> Explain
    ResumeSavedStage --> GuidedAttempt
```

- **State:** a lesson-run row holds the skill, stage, question, attempts, hints, a resume pointer, the plan version and the context version. `/btw` saves the exact stage and returns to it (BRD-17).
- **Struggle:** `struggle(student, card)` decides whether to step down or continue (**EXP A6**, default: the PRD 8.5 protocol). The teaching approach is **EXP A5**.
- **Model down:** if LiteLLM times out, the Board still serves stored notes, questions and keyed grading. Desk, Plan, eligibility and history keep working without the model.

## 9. Adaptation and plan versions (all inside product V1)

Product V1 is one release. Inside it, each student's plan moves through versions 1, 2, 3 and on as evidence and constraints change. That is a live V1 feature, not something for V2.

### Events

The event list is **D009 §2**: `evidence_recorded`, `mastery_changed`, `goal_changed`, `constraint_added`, `hours_changed`, `grade_entered`, `step_skipped`, `session_ended`, `exam_near`, `kb_changed`, `review_due`. Each event's expected changes live in `evals/events.yaml` (T005).

The draft listed extra types: `REVIEW_FAILED`, `COURSE_REJECTED`, `SEMESTER_ADVANCED`, `EXTERNAL_MILESTONE_VERIFIED`, `STUDENT_OVERRIDE`. Each either maps onto an existing event (for example, a rejected elective → `constraint_added`; a catalogue or rule edit → `kb_changed`) or is a proposal for T005 to add. Don't create them in code until T005 says so.

The draft's envelope, kept as a proposal (with a D009 event name). The versions in force travel with the event, so a replay reproduces the result:

```json
{
  "event_id": "uuid",
  "type": "evidence_recorded",
  "student_id": "S1024",
  "entity_id": "attempt-005",
  "occurred_at": "2026-11-12T10:00:00Z",
  "idempotency_key": "assessment:attempt-005",
  "payload": {"skill_id": "DSA-001", "score": 0.4},
  "profile_version": 3,
  "kg_version": "v0007",
  "rule_version": "2026-A"
}
```

### Flow

```mermaid
sequenceDiagram
    participant S as Student / Admin
    participant FE as Next.js
    participant API as FastAPI
    participant PG as PostgreSQL
    participant W as Worker
    participant E as Engine (adapt + check)
    S->>FE: Quiz result / fewer hours / reject elective
    FE->>API: POST (idempotency key)
    API->>PG: One transaction: input + Evidence/Fact + event
    API-->>FE: Accepted; current plan still served
    W->>PG: Claim event
    W->>E: adapt(event) with pinned KG + rule versions
    E-->>W: Change records (reasons, costs) or a named blocker
    W->>PG: Store Change + candidate version
    PG-->>FE: Change card appears (poll / stream)
    S->>FE: Approve / Not this / Undo
    FE->>API: POST decision
    API->>PG: Compare-and-swap the active plan version
```

**Persistence (draft proposal; D009's Change record and `events` table are the contract):** `student_events`, `event_outbox` (the event is written in the same transaction as the input; workers claim it), `plan_versions`, `plan_items`, `plan_change_proposals` + `plan_change_reasons` (= Change records), `approval_actions`, and an `active_plan_version` pointer. Stream 5 decides which of these become tables.

**Applied vs proposed.** Autonomy tiers 0–3 work like permission modes; tier 2 is "propose, then wait for yes" (D009 §3). New evidence updates mastery straight away. A Change can be **applied with Undo** or **proposed with Approve / Not this** (HOME-02). Dropping an elective, changing registration or changing a goal is proposed. If a changed official rule makes the current plan invalid, the plan is marked invalid and safe options are shown. The Desk shows at most three cards. Accepted versions never change, and consumers are idempotent, so a stale write can't overwrite a newer plan.

**Time machine:** seeded, time-stamped events replayed through **the real event pipeline** for the three personas (Riya, Kabir, Meher in `docs/product/`), plus a reset to the seed. No faked UI transitions.
