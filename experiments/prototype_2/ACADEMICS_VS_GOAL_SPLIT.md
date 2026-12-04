# Academics vs. Goal-Specific Time Split (Current Implementation)

> **Branch note:** This implementation lives on `wbs/5.1-research` (originally landed in commit `9027b28a`, *"Integrate the academic calendar and weekly study split"*). It is **not** present on `origin/wbs/4.1-*` or `origin/wbs/6.4-unified-backend`.

The current loop splits a student's weekly study time in **six deterministic stages** across [semester.py](semester.py), [calendar_plan.py](calendar_plan.py), [split_allocator.py](split_allocator.py), and [weekly.py](weekly.py). Every minute is counted once, required deadlines and due reviews are protected first, and only the remaining **discretionary** budget is split between courses (`academic`) and career-goal practice (`goal`).

---

## Architecture Overview

```
Student facts + constraints + 2026 calendar
  │
  ▼
1. Advising mode for the weekly study split (split_allocator.advising_policy)
   Classifies the student as RECOVERY, PROTECTED_GROWTH, ACCELERATOR, or STANDARD_BALANCED
  │
  ▼
2. Day-by-day calendar phase resolution (calendar_plan.resolve_week)
   Classifies each remaining day in the local week (Asia/Kolkata): NORMAL_TERM, MIDSEM_BREAK,
   PRE_EXAM_WEEK, EXAM_WINDOW, PROJECT_ASSESSMENT, SUMMER_TERM, SUMMER_EXAM_PREP, VACATION_BREAK
  │
  ▼
3. Weekly budget & fixed reservations (weekly._build)
   budget - spent ─▶ required items ─▶ upcoming exam prep ─▶ due reviews (<= 25%) ─▶ optional items
   Remainder = discretionary minutes
  │
  ▼
4. Per-day academic share (split_allocator.day_shares)
   0.0 on non-course days; otherwise clamped to [0.15, 0.95] from:
   baseline (0.60 or 0.25 break) + phase boost (+0.20 exam / +0.10 prep)
   + standing/CPI/SPI/evidence adjustments + preset/sprint bias (±0.15) + minor focus floor (0.65)
  │
  ▼
5. Weekly academic_budget (StudyTime.academic_budget)
   Availability-weighted average of daily shares (or simple mean if daily availability omitted)
   target_goal_minutes = discretionary - academic_budget
  │
  ▼
6. 4-pass block scheduling (weekly._course_queues + _fit_study)
   Pass 1: academic queue -> up to academic_budget (course-active days only)
   Pass 2: goal queue -> remaining available time (all days)
   Pass 3: leftover academic blocks that also serve the goal -> goal pool (all days)
   Pass 4: leftover academic-only blocks -> spare time up to fallback_cap (course-active days)
```

---

## Stage 1 — Advising mode (`split_allocator.advising_policy`)

Before splitting weekly hours, [`advising_policy`](split_allocator.py#L18) classifies the student's academic situation.

| Mode | Condition |
|---|---|
| `RECOVERY` | Known CPI below 5, a first-year backlog, or at least two active backlogs |
| `PROTECTED_GROWTH` | One other backlog, or known CPI below the student's chosen target |
| `ACCELERATOR` | Known CPI of at least 8 from semester 5, when neither preceding mode applies |
| `STANDARD_BALANCED` | Everyone else |

---

## Stage 2 — Calendar & Day Phase Classification (`calendar_plan.py`)

[`resolve_week`](calendar_plan.py#L190-L314) evaluates the 7-day local week starting Monday (`Asia/Kolkata`, keeping `day.on >= at.date()`) against [academic_calendar_2026.json](academic_calendar_2026.json) (`2026-01-05` to `2027-01-04`), student commitments, and `TermSnapshot`:

* **Active courses on a day (`day.courses`):**
  * **Normal term (`NORMAL_TERM`):** Spring or Autumn courses from `registered_courses` (or planned `semesters`) on instruction days.
  * **Mid-sem break (`MIDSEM_BREAK`):** Regular term courses stay attached to the day, while `class_timetable` is `None`.
  * **Exam prep / Exam window (`PRE_EXAM_WEEK`, `EXAM_WINDOW`):** Triggered within `LEAD_DAYS = 10` calendar days before an applicable institutional exam window (`mid_sem_exam`, `end_sem_exam`, `end_sem_and_supplementary_exam`, respecting `exclude_dates` like May 1 and Nov 24) or a student/admin `exam` / `makeup_exam` commitment. Even on vacation days, dated exam commitments attach their `course_id` to `day.courses`.
  * **Project assessment (`PROJECT_ASSESSMENT`):** Dated `project` commitments on that exact day (without 10-day prep).
  * **Summer term (`SUMMER_TERM`, `SUMMER_EXAM_PREP`):**
    * Confirmed summer `repeat` activates `SUMMER_TERM` (`Monday–Saturday` timetable) with `snapshot.summer_repeats`.
    * Confirmed `supplementary_exam` only activates `SUMMER_EXAM_PREP` / `EXAM_WINDOW` inside the 10-day window before `end_sem_and_supplementary_exam`, with `class_timetable = None`.
  * **UG vacation (`VACATION_BREAK`):** When no summer repeat/exam or dated exam commitment applies, `day.courses = ()`.

---

## Stage 3 — Weekly Budget & Pre-Split Reservations (`weekly._build`)

In [`_build`](weekly.py#L263-L391), the planner computes the remaining weekly budget and schedules fixed commitments **before** computing the academic vs. goal split:

1. **Total remaining budget:**
   * `budget = int(profile.hours_per_week * 60)` minutes; `session = int(profile.session_minutes or 25)` minutes per block.
   * `spent = week_answer_minutes(Monday..at) + sum(other_study_minutes_by_date for Monday..today)`.
   * If `available_minutes_by_date` is provided, today's `today_spent` is subtracted from `availability[today]`, and [`StudyTime`](split_allocator.py#L97-L148) enforces per-day ceilings as well as the weekly balance `max(0, budget - spent)`.
2. **Required work (`_workload` + `_fit_work`):**
   * `mandatory` and `exam` items due in `today..week_end`, sorted by `(due_on or max, id)`. `exam` items only start `due_on - 10 days` (`LEAD_DAYS`).
   * Past-due items (`due_on < today`) go to `overdue_work`; unscheduled minutes go to `required_shortfall_minutes`.
3. **Upcoming exam prep:**
   * `exam` items due *after* `week_end` whose 10-day lead window already intersects `week_end` (`due_on - 10 days <= week_end`).
4. **Spaced-repetition due reviews (`REVIEW_SHARE = 0.25`):**
   * Skills with `view.status == DUE` and eligible `review_dates(skill)`.
   * On regular days, all due skills are eligible. On UG vacation days (`day.vacation` and not summer repeat), only `goal_relevant` skills and prerequisites of the upcoming semester's courses (`prerequisites(next_skills) - next_skills`) are eligible; paused course reviews are reported in `vacation_paused_reviews`.
   * Capped at `min(available, max(5, int(available * 0.25)))`.
5. **Optional commitments:**
   * `kind == "optional"` items (unless in `rejected_items` or insufficient remaining time before `due_on`).

The remaining pool `discretionary = time_left.available()` is the exact amount split between academics and goals.

---

## Stage 4 — Daily Academic vs. Goal Share Formula (`split_allocator.day_shares`)

For each remaining day `day` in `days`, [`day_shares`](split_allocator.py#L47-L94) calculates `shares[day.on]` (the fraction allocated to **academics**; `1 - share` goes to **goal**):

### 4.1 Non-Course Days
If `not day.courses` (for example, `VACATION_BREAK` or `BETWEEN_TERMS` with no exams/repeats):
```
share = 0.0   (0% academic, 100% goal)
```

### 4.2 Active-Course Days
Start from the phase baseline and add adjustments:

1. **Baseline & calendar phase boost:**
   * Normal / summer / between-term active day: `baseline = 0.60` (`BASE_SHARE`)
   * `MIDSEM_BREAK` day (with courses attached): `baseline = 0.25`
   * `+ 0.20` if `day.phase == "EXAM_WINDOW"`
   * `+ 0.10` if `day.phase in ("PRE_EXAM_WEEK", "SUMMER_EXAM_PREP", "PROJECT_ASSESSMENT")`
2. **Risk, standing & observed evidence adjustments (`adjustment`):**
   * `standing`: `+0.17` (`RECOVERY`), `+0.06` (`PROTECTED_GROWTH`), else `0.0`
   * `cpi_floor` deficit: `min(0.15, max(0.0, (goal_cpi_target - cpi) * 0.10))` (when both known)
   * `spi_drop` momentum: `min(0.08, max(0.0, (cpi - spi_last) * 0.05))` (when both known)
   * `academic_adjustment` from [`evidence_signal`](split_allocator.py#L31-L44):
     For each skill in `distinct_courses` with `n_answers > 0` observed on or after the term's `first_day_of_instruction`:
     $$\text{score}_s = \max\left(0,\, 1 - \frac{\text{age\_days}}{56}\right) \cdot \max(0,\, 0.75 - \text{mastery}_s)$$
     $$\text{academic\_adjustment} = 0.40 \cdot \text{mean}(\text{score}_s) \cdot \frac{|\text{observed}|}{\text{total\_mapped}}$$
     *(Decays over 56 days, vanishes once mastery $\ge 0.75$, and damps by observed coverage.)*
3. **Goal-sprint safety locks (`goal_sprint_lock`):**
   Checked in priority order (first match locks `GOAL_SPRINT` down to `BALANCED`):
   1. `"exam_or_revision"` — any remaining day in the week is `EXAM_WINDOW`, `PRE_EXAM_WEEK`, or `SUMMER_EXAM_PREP`
   2. `"backlog_recovery"` — `active_backlogs > 0` or `mode == "RECOVERY"`
   3. `"cpi_unknown"` / `"academic_standing"` — `cpi is None` or `cpi < 5.5` (`SPRINT_MARGIN`)
   4. `"below_cpi_floor"` — `goal_cpi_target is not None` and `cpi < goal_cpi_target`
   5. `"minor_academic_focus"` — student is in `semester <= 2` with `cpi < 7.5` (no admitted minor) and opted into `minor_academic_focus`
4. **Preset & sprint bias (`bias`):**
   * `PROTECT_CPI`: `+0.15`
   * `GOAL_SPRINT` (only when `goal_sprint_lock is None`) OR `day.on` falls inside `goal_sprint_windows` (when `goal_sprint_lock is None`): `-0.15`
5. **Minor academic focus floor & clamp:**
   * `target = baseline + adjustment + bias`
   * If `minor_academic_focus` is active: `target = max(0.65, target + 0.15)` (`MINOR_FOCUS_SHARE = 0.65`)
   * Final daily share: `shares[day.on] = round(min(0.95, max(0.15, target)), 4)`

---

## Stage 5 — Weekly `academic_budget` & `target_goal_minutes`

[`StudyTime.academic_budget`](split_allocator.py#L140-L148) converts `shares` into total weekly academic minutes out of `discretionary`:

* **When `available_minutes_by_date` is provided:**
  $$\text{academic\_budget} = \text{round}\!\left(\text{discretionary} \cdot \frac{\sum_{d} \text{daily}[d] \cdot \text{shares}[d]}{\sum_{d} \text{daily}[d]}\right)$$
* **When `available_minutes_by_date` is omitted (`None`):**
  $$\text{academic\_budget} = \text{round}\!\left(\text{discretionary} \cdot \text{mean}(\text{shares.values()})\right)$$
* **Minor academic focus floor ([`weekly.py`](weekly.py#L387-L390)):**
  If `minor_academic_focus` is active, ensures:
  $$\text{academic\_budget} = \max\Big(\text{academic\_budget},\; \min\big(\text{round}(\text{discretionary} \cdot 0.65),\; \text{available on course days}\big)\Big)$$

And `target_goal_minutes = discretionary - academic_budget`.

---

## Stage 6 — Candidate Queues, Overlap Handling & 4-Pass Allocation

### 6.1 Building Study Candidates ([`_targets`](weekly.py#L135-L154) & [`_study_blocks`](weekly.py#L157-L219))
* Goal weights propagate backward through `kg.prereqs` for unproven skills (`status not in (PROVEN, DUE)`). Every skill reachable from `distinct_courses` records `course_ids` (`serves_academics = True` if non-empty, `serves_goal = True` if `weight > 0`).
* Any skill with an unproven prerequisite is placed in `held` and blocked from scheduling; its unproven parents become `foundations`.
* Ready non-review skills are ordered by `(not foundation, -weight, skill)`.
* Block sizes: `5` min for a question (`QUESTION_MINUTES`), `10` min for a lesson note (`NOTE_MINUTES`), or `15` min (`repair` + supporting note when `>= 2` misses or last answer missed and `session >= 15`; falls back to `5`-min question if only `5` min fits).

### 6.2 Academic vs. Goal Queues ([`_course_queues`](weekly.py#L244-L260))
* **`academic` queue:** Blocks with `serves_academics == True`, grouped by `course_id`, sorted within each course by `(reason not in ("prerequisite", "weak_skill"), not serves_goal)`, then **round-robin interleaved** across courses so every active course gets fair turns. Blocks that help both a course and the goal win ties within their tier.
* **`goal` queue:** Blocks with `serves_academics == False` (pure goal-gap and goal-prerequisite skills).

### 6.3 The 4 Allocation Passes ([`weekly.py`](weekly.py#L396-L438))

| Pass | Pool | Cap | Allowed Days | Output Tag |
|---|---|---|---:|---|
| 1 | `academic` queue | `academic_budget` | Days where `day.courses` intersects `block["course_ids"]` | `allocation = "academic"` |
| 2 | `goal` queue | `time_left.available()` | `all_days` | `allocation = "goal"` |
| 3 | Leftover `academic` blocks with `serves_goal == True` | `time_left.available()` | `all_days` | `allocation = "goal"` |
| 4 | Remaining `academic`-only blocks | `fallback_cap` | Days where `day.courses` intersects `block["course_ids"]` | `allocation = "academic"` |

* **`fallback_cap` guard (lines 405–408):** When `available_minutes_by_date is None`, `fallback_cap = min(time_left.available(), round(discretionary * active_course_days / len(days)) - pass1_academic_minutes)`, preventing spare academic work from consuming non-course / vacation days when the student didn't specify per-day availability.
* **Single-counting invariant (verified by [`test_study_split_e2e.py`](tests/test_study_split_e2e.py#L17-L20)):**
  * `target_academic_minutes + target_goal_minutes == discretionary_minutes`
  * `academic_minutes + goal_minutes + unallocated_minutes == discretionary_minutes`
  * `overlap_minutes` reports how many `academic`-allocated minutes also had `serves_goal == True`, without double-counting them in the budget.

---

## Re-planning Triggers (`weekly.py`)

Both `plan_week()` and `answer_week()` re-run `_build()` under a per-student transaction lock (`store.lock_week_student`):
* `answer_week()` records the practice answer in KT, increases `spent_minutes` / `today_spent`, recomputes mastery and `evidence_signal`, drops completed questions, unblocks newly unlocked skills, and records a diff (`reason = "weekly_check_passed"` or `"weekly_check_missed"`) while keeping the `term_plan` courses frozen for answer-driven replans.
* Updating `hours_per_week` or constraints triggers `reason = "study_time_changed"` and re-splits only the remaining unspent budget across remaining days in the week.
