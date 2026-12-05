# Academics and career-goal weekly planning

This package documents an audit and experiment plan for splitting a learner's
available study time between academic work and a career goal. Its source is the
proposal titled *Funda — Academics vs Career Goal Split: Implementation Plan*
(provided as an attachment). That proposal is a design input, not evidence that
the described behavior is deployed.

The current research implementation is spread across
[`experiments/prototype_2/weekly.py`](../prototype_2/weekly.py),
[`experiments/prototype_2/split_allocator.py`](../prototype_2/split_allocator.py),
[`experiments/prototype_2/calendar_plan.py`](../prototype_2/calendar_plan.py),
and [`experiments/core_loop_final/planning_policy.py`](../core_loop_final/planning_policy.py).
The integration boundary is described in
[`docs/architecture/core-loop-and-semester-planner-integration.md`](../../docs/architecture/core-loop-and-semester-planner-integration.md).
These files form research and integration-candidate code. This README does not
claim a production rollout.

## Current boundary

Prototype 2's `weekly._build()` is the scheduler. It can consume CoreLoop learning
views through a learning adapter, and the research `CoreLoop` has shared
`plan_week()` and `answer_and_replan()` methods. `plan_week()` records a keyed
weekly-plan event, builds the plan, and can produce `PROTECT_CPI`, `BALANCED`,
and `GOAL_SPRINT` scenario previews using the same weekly budget. The planner
retains the single-counting budget and existing split safety locks.

This package now provides `AcademicsGoalLoop` in `runtime.py` as a sibling
subclass of CoreLoop. Its learning adapter exposes a `WeeklyPolicy` to the
Prototype 2 builder. The shared `CoreLoop.plan_week()` and
`CoreLoop.answer_and_replan()` remain the owners of weekly receipts, answer
handling, and replanning; the sibling selects the academic/goal policy and
supplies adapters for allocation, focus, and review behavior. The default
Prototype 2 path remains available when using plain CoreLoop without the
sibling adapter.

Production use has additional boundaries:

- The core-loop integration document targets separate host branches. It notes
  that 6.5 currently has its own FastAPI, SQLite planner state, and Postgres KG
  and app tables; the research CoreLoop uses Postgres `cl_*` storage. A 6.5
  integration needs a host facts adapter, migrations, route and grading
  integration, and explicit transaction/idempotency handling.
- The 6.4 unified-backend line has a different planner and storage contract.
  The integration document calls for porting the verified semester planner at
  its host boundary; research imports and schemas cannot be assumed to work
  there unchanged.
- Current backend decisions keep the older planner/engine live and Prototype 2
  in shadow pending the required sign-off and acceptance work. The candidate
  planning policies are not evidence of an active production route.
- `AcademicsGoalLoop` is research/runtime code in this checkout. This audit did
  not verify a production app route, host facts adapter, migrations, Docker
  packaging, or real learner data flow on either 6.5 or 6.4.
- The 2026 academic calendar is a supplied calendar dataset. It does not by
  itself establish each learner's personal assessment dates or career deadlines.

## Seven-step audit

The statuses below distinguish code that exists in the research tree from data
that is actually supplied and from host integration. “Partial” means a
candidate policy exists but is either opt-in, missing its source signals, or
not mounted in production.

### 1. CPI recovery and goal horizon

**Baseline.** `split_allocator.day_shares()` uses the CPI gap
`min(0.15, max(0, (goal_cpi_target - cpi) * 0.10))`, in addition to mode,
SPI, calendar, evidence, preset, and safety-lock effects. It also adds `+0.17`
for `RECOVERY`. The proposal's description of a CPI-only baseline is therefore
incomplete: the split is an additive policy with multiple inputs.

**Candidate present.** `planning_policy.py` defines
`StudentAcademicProjection`, `project_final_cpi()`, a semester-leverage
baseline, and credit-aware adjustment diagnostics. Simple CPI projection is
accepted only when data are marked verified, weighted-CPI rules are standard,
and repeat treatment is resolved. With absent or unverified credit facts, the
adaptive policy falls back to semester leverage when a semester is available.

**Still needed.** No host adapter has established completed and remaining
CPI-bearing credits, repeat treatment, or institution-specific CPI rules as
verified inputs. The runtime can consume explicitly supplied policy inputs,
but does not establish their provenance. The candidate weights are hypotheses
and have no demonstrated student-outcome benefit.

### 2. Exam urgency

**Baseline.** `calendar_plan.py` resolves institutional phases and explicit
commitments. `split_allocator.day_shares()` applies phase steps: `+0.10` for
pre-exam/project-assessment phases and `+0.20` for exam windows.

**Candidate present.** `smooth_exam_boost()` and `exam_urgency()` provide a
bounded smooth, deterministic signal. In adaptive mode, `_build()` can merge
explicit assessment signals with dated exam `WorkItem`s and use them to adjust
daily shares. A dated `WorkItem` is currently assigned verified deadline
quality by this adapter; that is a code-level trust assumption, not independent
proof of its provenance.

**Runtime behavior.** With `AcademicsGoalLoop`, dated work items and supplied
signals are normalized by `WeeklyPolicy.options()`. CoreLoop snapshots can
provide mastery and evidence confidence; explicit assessment weightage still
must be supplied. The policy uses maximum urgency among assessments rather
than aggregating all overlapping exam workload, so overlap and competing
assessment cases need evaluation.

### 3. Academic and career synergy

**Baseline.** The weekly builder traverses the knowledge graph to associate
course skills and goal skills. It marks blocks that serve both and reports
`overlap_minutes` as an attribution measure while counting each block once in
the schedule. `_course_queues()` places supplied synergy scores within its
existing priority ordering.

**Candidate present.** `synergy_score()` requires both overlap strength and
mapping confidence, discounts known high mastery, and incorporates supplied
deadline signals. Missing overlap evidence produces no bonus.

**Runtime behavior.** When enabled by the sibling policy, `WeeklyPolicy` derives
candidate overlap from knowledge-graph skills present in both course skills
and goal weights; it can attach CoreLoop mastery/evidence and supplied verified
career deadline signals. This is a graph intersection, not a validated
academic-to-career crosswalk. The current derived signal assigns mapping
confidence `1.0` to that intersection; this is a code convention, not a
measured confidence score, and should be reviewed before interpreting the
ranking. `SplitOptions.enable_synergy_pass0` enables a
separate first pass, capped by `synergy_share_cap` (default 15%, maximum 25%)
of the academic budget and disabled under an active goal-sprint lock. The pass
only considers eligible dual-purpose current-course work with a positive score.
It remains an experimental prioritization rule; a shared skill ID alone does
not establish real-world career value.

### 4. Course prioritization

**Baseline.** The current queue is not strictly equal round-robin: it gives each
course a first viable turn, then selects weighted turns when course weights are
provided. Without supplied course signals, weights default to neutral. The
queue also sorts work by reason and any supplied synergy score.

**Candidate present.** `CourseSignal` and `_course_score()` accept bounded
credit, confidence-weighted mastery, assessment urgency, backlog/repeat, and
workload signals. The builder uses these signals to order and weight course
turns.

**Runtime behavior.** The sibling policy constructs course signals for active
courses, derives confidence-weighted mastery from CoreLoop snapshots, adds
workload from outstanding dated/non-optional commitments, and joins dated
assessment signals. Explicit course signals can supply credits, backlog/repeat,
and other validated values. Weighted turns still give every course its first
viable candidate before subsequent weighted turns.

**Still needed.** The inferred workload and graph-derived mastery remain
proxies; course credits, assessment weightage, and backlog status need trusted
sources. First turn is not a minimum amount of study time. Test starvation and
unmet minimum requirements explicitly.

### 5. Focus duration and batching

**Runtime behavior.** Plain Prototype 2 uses the profile's `session_minutes`,
or 25 minutes when absent. With the sibling adapter, a preference can select
25/45/60 minutes; otherwise adaptive mode uses observed history and a 45-minute
default, bounded by a declared session size. Repeated long skips/early stops
alongside shorter completions can shorten the recommendation; consistent
completion with satisfactory learning checks can increase it gradually. The
weekly builder receives that duration, applies it as a per-block/session cap,
uses subject-count and contiguous batching targets as soft placement guidance,
and adds focus diagnostics. The 360-minute threshold is a warning.

**Limits.** Evidence is only as sound as supplied/persisted session events.
Known interruption reasons are excluded, but sparse or incorrectly attributed
events can still mislead. Candidate values (five observations, 3 abandoned long
blocks, 2 completed shorter blocks, etc.) are heuristics, not validated
attention or learning measures. This is not a wall-clock calendar.

### 6. Revision and new learning

**Baseline.** `REVIEW_SHARE` is 0.25 in `split_allocator.py`. In the legacy
builder path, due reviews are capped by that share (with a five-minute minimum
when capacity allows). In the CoreLoop learning path, due reviews are reserved
against all remaining capacity before other work; this is a different runtime
behavior from “25% of all study time.” The learning adapter supplies CoreLoop
due reviews, and the builder selects `DUE` skills.

**Runtime behavior.** In the sibling policy path, `review_budget_for_day()`
reserves due review minutes first and applies phase caps to optional review
capacity after accounting for unfinished new work. Optional practising recall
can admit only explicit `PRACTISING` views with a sufficiently old independent
attempt; those blocks are marked as non-certifying. CoreLoop remains the due
time source of truth. With plain CoreLoop, legacy review behavior remains.

**Limits.** Phase percentages and the minimum recall gap are candidates, not
validated optima. Unknown syllabus status suppresses optional recall rather
than treating the syllabus as complete. No policy result establishes improved
retention; compare against CoreLoop due-only behavior at matched study time.

### 7. Feasibility, replanning, and scenarios

**Baseline.** `WeekOptions` accepts weekly commitments, per-date availability,
completed minutes, and other study minutes. `_build()` distinguishes remaining
capacity from spent time, schedules required and upcoming exam work first,
and returns overdue work and shortfall information.

**Candidate present.** CoreLoop's `plan_week()` accepts keyed events and
availability changes, retains spent-minute accounting, and builds three
scenario previews against the same weekly budget. The sibling runtime also
counts explicit `credited_work_minutes` for matching commitments from
timestamped `session_completed` or `session_early_stop` receipts, once per
event ID, bounded by the commitment's requested minutes. This earned-work
progress is separate from total spent time: elapsed study time can consume
capacity without satisfying a commitment. The scheduler reports
feasibility/cushion and deferred work on its enhanced path. Event receipts
settle identical retries and reject a reused ID with a different request hash.

**Limits.** Deferrals carry a reconsideration marker but do not persist a
concrete next feasible slot. Check that mandatory work and reviews over
capacity report an accurate shortfall; top-level and nested shortfall fields
may differ. The research bridge writes its own availability event store; a
production host must commit changes through its own profile/change control
before replanning and ensure completed history is not overwritten.

## Data provenance and missing signals

The planner accepts many fields as structured options; accepting a field does
not mean the system has collected or verified it. Before enabling a policy,
record the source, timestamp/effective date, quality, missingness, and owner for
each input.

| Signal | Presently evidenced source | Limits / safe handling |
|---|---|---|
| CPI, target CPI, semester, SPI, backlog counts | Prototype 2 semester constraints and profile facts | Do not infer aggregate credit totals or institutional repeat rules. Keep academic locks if projection data are missing. |
| Course credits and grade history | Course catalogue/enrollment facts described by the integration docs | Insufficient alone to establish completed/remaining CPI-bearing credits. |
| Course-to-skill links and prerequisites | Knowledge graph consumed by `weekly.py` | Does not prove career relevance or equal mapping strength. |
| Goal skill weights | Goal mapping from the knowledge graph | Does not establish a verified career deadline. |
| Assessment dates | Institutional calendar plus explicit dated work items | Personal dates and supplied item provenance need host validation. Unknown dates should not create urgency. |
| Assessment weightage, mastery confidence, workload | Optional `AssessmentSignal` / `CourseSignal` payloads | No automatic source is established; missing values should remain neutral. |
| Session duration, skips, interruption reason, learning check | Session history accepted by the research bridge and persisted session receipts | Event semantics and provenance must be checked; malformed or misattributed history can change recommendations. |
| Commitment completion progress | Explicit `credited_work_minutes`, commitment ID, event ID, and timestamp in session receipts | Only completed/early-stop events count; progress is capped at requested minutes and is separate from elapsed time. |
| Daily availability and completed minutes | `WeekOptions`; bridge availability and event records | Host must define effective date, timezone, canonical spent-minute source, and how duplicate events are settled. |
| Skill review due state | CoreLoop `due_reviews()` when learning adapter is used | Keep CoreLoop as the due scheduler; distinguish due review reservation from optional review quota. |

All policy helpers are deterministic CPU-side calculations. They do not call a
runtime LLM or send planning inputs to an external model provider. The host
still owns access control, input validation, and learner-data protection at
its API and storage boundaries. Determinism alone does not establish that an
input is accurate or that a policy improves learning.

## Evaluation matrix

Run controls on identical learner snapshots, calendar, work items, and real
available minutes. Keep policy variants explicit so baseline behavior remains
reproducible.

| Step | Control A | Control B | Candidate C / D | Key checks |
|---|---|---|---|---|
| 1 | Current multi-signal CPI gap | Semester leverage | Verified credit projection + goal horizon | CPI feasibility, impossible target, no remaining credits, repeats, missing rules, unchanged safety locks |
| 2 | Current calendar phase steps | Smooth time-only curve | Smooth urgency with sourced readiness, weightage, workload | Day 15→14, day 1→exam, overlapping exams, unknown dates, bounded changes |
| 3 | Existing queue and overlap tie behavior | Binary overlap priority | Confidence-aware overlap, mastery, both deadlines | High/low overlap, wrong mapping, mastered skill, academic exam versus career deadline, starvation |
| 4 | Neutral course turns | Credit/mastery/urgency/backlog candidate | Add weightage and verified workload | High-credit weak vs low-credit strong, missing signals, tiny budget, every course needing attention |
| 5 | Current session size | Fixed batching limits | Student preference and observed adaptive blocks | Repeated long skips with shorter completion, one conflict/illness, missing history, learning outcome and schedule churn |
| 6 | CoreLoop due reviews / legacy cap as separate controls | Phase-based caps | Evidence-aware review versus unfinished learning | Near exam with/without syllabus coverage, DUE vs PRACTISING, no reviews, missing evidence, small budget |
| 7 | One-shot plan | Missed-session rebalance | Availability change, deferral queue, scenario previews | 10h→6h, midweek change after 3h spent, 6h→10h restoration, mandatory 8h need vs 6h, idempotent retry |

For every variant, check deterministic replay, no overlapping blocks, no
allocation beyond actual availability, due/mandatory work behavior, and the
minute invariants. Compare at matched budgets. Synthetic cases can expose
accounting and ranking regressions; they cannot establish real learning or
academic outcomes. Outcome claims require suitable learner evidence and a
no-assistance assessment where applicable.

## Block-level minutes and wall-clock limits

The scheduler accounts for **study-block minutes**. `WorkItem.minutes`,
question/note block durations, weekly budget, spent minutes, and
`academic_minutes`, `goal_minutes`, `review_minutes`, and `unallocated_minutes`
refer to planned or completed study minutes according to their field. A block
tagged for both academic and goal benefit still consumes its minutes once;
`overlap_minutes` is attribution, not a second time charge.

These values are not wall-clock reservations. The scheduler has no general
start/end timestamps, travel time, breaks, class timetable collision solver,
or guarantee that a proposed block can fit between a learner's real-world
appointments. The supplied academic calendar can mark study-eligible dates and
course days, and per-day availability can cap minutes, but this does not make
the plan a wall-clock timetable. Focus duration limits block size and subject
batching guides eligible day/course placement, but neither assigns start/end
times or reserves breaks. A daily availability value is a minute ceiling, not
a set of free intervals. Without dated daily availability, weekly-only capacity
cannot be distributed into real daily slots.

`credited_work_minutes` is a commitment-progress receipt. It can mark some of a
named commitment done, bounded by its requested minutes, while answer time and
`actual_minutes` still consume weekly capacity. A session without a commitment
ID and credited amount can count as spent time without completing a particular
work item. Hosts must avoid counting the same real minutes as both answer time
and a duplicate manual session.

Expected accounting checks include:

```text
academic_minutes + goal_minutes + unallocated_minutes == discretionary_minutes
target_academic_minutes + target_goal_minutes == discretionary_minutes
```

Reviews and required commitments are reserved before discretionary allocation
on the relevant path; verify which path is used because the legacy review cap
and CoreLoop due-review reservation differ. Do not describe a daily share as a
guaranteed set of clock-time slots.

## Runtime surface and status

`AcademicsGoalLoop` in `runtime.py` subclasses CoreLoop and shares these
operations:

```python
loop.plan_week(...)
loop.answer_and_replan(...)
```

The first builds a versioned week from current learning state and planning
inputs; the second records the learning event through CoreLoop and recomputes
the week. The sibling's learning adapter exposes `WeeklyPolicy`; Prototype 2
`_build()` detects it and invokes its signal normalization, focus, priority,
synergy, review, and earned-progress hooks. The sibling does not create a
separate mastery or due-review writer.

### Import and usage

This research call requires a connected CoreLoop Postgres store and a Prototype
2 `Onboarding`/`Engine` backed by matching Prototype 2 facts and graph data. The
learner needs semester/calendar facts and graph study materials already set up.
From the repository root, with those facts seeded:

```python
from datetime import datetime
from zoneinfo import ZoneInfo

from experiments.academics_goal_split.runtime import AcademicsGoalLoop
from experiments.core_loop_final.store import PgStore, connect
from experiments.prototype_2.engine import Engine as Prototype2Engine
from experiments.prototype_2.onboarding import Onboarding

learner_id = "seeded-learner"
at = datetime.now(ZoneInfo("Asia/Kolkata"))

with connect() as conn:
    store = PgStore(conn)
    store.migrate()  # CoreLoop cl_* schema; use a disposable research database
    loop = AcademicsGoalLoop(store)
    onboarding = Onboarding(Prototype2Engine(conn))
    result = loop.plan_week(
        onboarding, learner_id, at, event_id="weekly-plan-2026-12-05",
        planning_options={
            "enable_credit_goal_horizon_scaling": True,
            "enable_personalized_exam_urgency": True,
            "enable_synergy_scoring": True,
            "enable_synergy_pass0": True,
            "enable_adaptive_focus": True,
            "enable_phase_review_allocation": True,
            "enable_practising_recall": True,
            "focus_duration_minutes": 45,
            "synergy_share_cap": 0.15,
        },
    )
    print(result["plan"]["split"])
```

With `AcademicsGoalLoop`, omitting `planning_options` enables the current
candidate-policy defaults. Passing an options object makes the flags explicit;
unspecified flags retain their model defaults. Plain CoreLoop does not install
the sibling adapter. Enabling a policy does not source or verify its inputs:
verified credit facts, career deadlines, assessment weightage, and backlog
signals must come from a trusted caller. For answer-driven replanning, use the
shared `answer_and_replan(onboarding, answer, ...)` with an `AnswerEvent` that
matches a question in the current saved plan. This usage describes research
code only; no production route or database migration is verified here.

## Policy rationale and alternatives

The package uses deterministic bounded rules for inspectable comparisons. If
future constraints warrant a solver, OR-Tools CP-SAT is a possible alternative;
see the [CP-SAT overview](https://developers.google.com/optimization/cp/cp_solver/).
For longer planning horizons, learning-guided rolling-horizon optimization is
another research alternative; see [Learning-Guided Rolling-Horizon
Optimization](https://arxiv.org/abs/2502.15791). These are method references
only: neither is a package dependency, neither was added here, and results from
another domain do not establish educational benefit.

## Verification in this checkout

The sibling suite passed 28 tests, including a live Postgres and knowledge
graph test for initial planning, availability updates and event replay. The
existing Prototype 2 weekly bridge and study-split integration suite passed
all seven tests against the same database. The broader CoreLoop run has one
pre-existing failure in `test_weekly_plan_event_retry_is_stable_and_versions_snapshot`.
Its mock builder takes three positional arguments and the scenario preview
passes a fourth. The sibling runtime tests exercise replay through the actual
weekly scheduler.

## References

- Original attachment provided for this audit: *Funda — Academics vs Career
  Goal Split: Implementation Plan* (proposal; not a repository source file).
- [`experiments/prototype_2/ACADEMICS_VS_GOAL_SPLIT.md`](../prototype_2/ACADEMICS_VS_GOAL_SPLIT.md):
  existing split behavior and accounting model.
- [`experiments/prototype_2/weekly.py`](../prototype_2/weekly.py),
  [`split_allocator.py`](../prototype_2/split_allocator.py), and
  [`calendar_plan.py`](../prototype_2/calendar_plan.py): current research
  scheduler, split policy, and date resolution.
- [`experiments/core_loop_final/planning_policy.py`](../core_loop_final/planning_policy.py)
  and [`engine.py`](../core_loop_final/engine.py): opt-in policy helpers and
  weekly bridge methods.
- [`docs/architecture/core-loop-and-semester-planner-integration.md`](../../docs/architecture/core-loop-and-semester-planner-integration.md):
  host integration, storage, production-boundary, and acceptance requirements.
