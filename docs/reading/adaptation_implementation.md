# Reading: implementing the adaptation pipeline
_Research notes by tech-2, saved 2026-11-12. Text kept as written; only the tables, maths and code were reformatted. Companion to [`adaptation.md`](adaptation.md), which describes the pipeline these modules build._

## How to read this

These are one person's implementation notes, not an agreed design or a build order the team has signed up to (CLAUDE.md, "No inherited spec"). Where they differ from what the team has already agreed, the dated decision wins until someone proposes a change (D008):

| These notes say | The team has | Where |
| --- | --- | --- |
| Code under `src/core/`, `src/adaptation/` | Stream 5 owns `engine/`, `app/planner/`, `app/validator/`, `experiments/` | `ops/streams.yaml`, D007 |
| SQLite event store (`data/buddy_state.db`) | Postgres with Apache AGE | D005, D009 |
| Mock seed of 8 courses and 15 micro-topics when `data/seed/` is empty | Real CSE and AIDS graphs exist now; variants for experiments come from `experiments/kg/` | `kg/` on `wbs/4.1-skill-graph` |
| `check`, `next_step`, `diagnose` are not mentioned; `process_event` is the entry point | The engine contracts proposed for T007 | D010 (proposed) |
| `verify_plan()` inside the orchestrator | An independent validator that must not import the planner | `app/validator/check.py` |
| Dual gate P(L) ≥ 0.85, N ≥ 3, lcb₂₅ ≥ 0.70 | The bar sits on the card; leaf evidence rolls up | D010 (proposed) |

## Changes agreed before building (tech-2, 2026-11-12)

The first build is `experiments/prototype_1/`. It follows the modules below with these six changes, which override the original text where they differ:

| # | Change | Why |
| --- | --- | --- |
| 1 | `cohort_mean`, item difficulty dᵢ and conformal width q_d are **frozen at seed calibration**. Single-student updates and replays never change them. | Replaying one student's log would otherwise drift the global numbers, and grading the same inputs twice would differ. A test checks that a no-op admin edit plus replay gives byte-identical state. |
| 2 | RA4KT uses an **explicit scoring model and a fixed-step search with no randomness** (spec A below). The plain baseline (unmastered prerequisites, foundations first) stays as the fallback and as the T010 comparator. | Each micro-topic has its own state, so without a cross-topic link the gradient on prerequisites is 0 and S_kc comes back empty. Random initialisation would break repeatability. |
| 3 | `self_declared` and `prior_course_grade` count **once**, as `init_skill` priors from `StudentProfile`. `evidence_log` holds only learning and assessment events after onboarding. | Counting them as priors and again as events doubles their weight (τ = 2 + 2), so a weak self-claim would resist real quiz failures. |
| 4 | Timings (8 µs, 50 µs, 1 ms) are **measured and reported** as p50/p99 in the README. No test asserts them. | Wall-clock asserts flake under CPU load. |
| 5 | Everything lives in `experiments/prototype_1/` with **no new dependencies**. Narration reuses `app/llm` (template by default; live calls only with `RUN_LIVE_LLM=1`). Nothing in `pyproject.toml`, `engine/` or `app/` changes. | No merge conflicts, and the pipeline works with the provider down. |
| 6 | The verifier imports neither the planner nor OR-Tools (an import test checks this). The macro solver uses CP-SAT, which is already a dependency. | A verifier must not share logic with what it audits. |

Also from review:
- The constants (τ, instrument weights, HMM likelihoods Beta(8.0, 1.8) and Beta(2.2, 4.2), P_T = 0.15, forgetting rate 0.002) have no source or fit yet. A1 should fit or sweep them on sim-1.
- "S1024" is an example persona, not one of the team's three students (`docs/product/students.md`). Tests use those three.
- The real-graph adapter covers the micro layer only. `kg/` has no goals, `min_cgpa`, mutex pairs, substitutes or resource durations, so those come from the mock seed until stream 4 or stream 1 supplies them.

### Spec A: deterministic scoring model for RA4KT (Module 8)

- **Initialisation.** r_cf,t⁽⁰⁾ = 0.50 where m_t = 𝕀(r_orig,t < 0.70) = 1. Where m_t = 0, r_cf,t = r_orig,t and stays locked.
- **Target readiness surrogate.** Influence weight w_t = exp(−γ_d · d(kc_t, kc_target)), with d the shortest-path hop distance on the micro-topic graph and γ_d = 0.7:

$$f_{\text{KT}}(R_{cf}) = \text{sigmoid}\left(\text{logit}\left(P(L_{\text{target}})\right) + \beta_{\text{link}} \sum_{t: m_t=1} w_t \cdot (r_{cf, t} - r_{\text{orig}, t})\right)$$

- **Gradient step.** 25 fixed iterations, η = 0.25, projecting onto [0, 1] and the mask after each step. The data term's gradient is −(1 − f_KT) · β_link · w_t, which is non-zero and analytic.
- **Selection.** Keep the micro-topics whose flips lift f_KT to ≥ 0.80.

**Open points in spec A** (the prototype picks the default shown and lists it as a parameter for T010):
- β_link has no value. Default **2.0**.
- The full gradient also has the consistency and coherence terms of 𝓛_RA4KT: + (2λ_cons/T)(r_cf,t − r_orig,t) + (2λ_coh/T) · m_t · (r_cf,t − r_orig,t) · d(kc_t, kc_target). The prototype uses the full gradient.
- With w_t > 0 every masked r_cf,t rises from 0.50, so the original rule S_kc = {r_cf,t ≥ 0.5} selects every failed ancestor and matches the baseline. The prototype instead ranks masked topics by contribution w_t · (r_cf,t − r_orig,t) and keeps the **smallest prefix** that lifts f_KT to ≥ 0.80 (all of them if none does). Then RA4KT and the baseline can actually differ.
- Spec B (the zero-dependency macro solver) was not included. Not needed: CP-SAT is already installed.

| T010 slot | Modules below |
| --- | --- |
| A1 proof-state moves | 2, 3, 6 |
| A2 review timing | 3, step B (forgetting decay) |
| A4 re-planning after an event | 5, 7, 8, 9, 10 |
| A6 detecting struggle | 6 (attempts, time, rapid guess), 7 (T2) |
| R1 first plan | 9 |

---

## Module 1: Pydantic data contracts (`src/core/schemas.py`)

Define all input, state, graph, and output models first so every downstream file shares strict types.

**`EvidenceEvent`**: `event_id`, `student_id`, `node_id` (micro-topic or course ID), `signal_type` ("diagnostic_quiz", "active_exercise", "tma_project", "final_exam", "self_declared", "prior_course_grade", "module_completion"), `raw_score` (0 to 100), `attempts` (≥ 1), `time_spent_mins`, `expected_time_mins`, `assessment_weight` (0 to 100), `timestamp_days`.

**`SkillKTState`**: `skill_id`, `domain` ("STEM" or "Humanities"), `alpha` (earned bucket), `beta` (missed bucket), `p_mastery` (P(L) ∈ [0, 1]), `assessments_taken` (N), `consecutive_misses`, `module_completed` (bool), `last_timestamp_days`, `predicted_mean`, `lcb_25` (25th percentile lower bound), `conformal_ci_90` (Tuple[float, float]), `routine_unlocked` (bool), `proficiency_demonstrated` (bool).

**`StudentProfile`**: `student_id`, `programme`, `year`, `cgpa`, `goal_id`, `completed_courses` (Dict[str, float]), `self_declared_skills` (Dict[str, float]), `remaining_open_electives`, `next_sem_credit_headroom`, `weekly_hours_available`, `mutex_course_pairs` (List[Tuple[str, str]]), `preferred_modalities` (List[str]), `locked_out_nodes` (Set[str]).

**`PlanDelta`**: `version_from`, `version_to`, `trigger_code`, `trigger_reason`, `kt_changes`, `added_courses`, `removed_courses`, `inserted_micro_bundles`, `pruned_micro_bundles`, `mus_conflicts` (if a user request was impossible).

## Module 2: pure-Python distribution maths (`src/core/stats.py`)

Because you do not have `signal1_stats.py` and want zero heavy scientific library overhead in Docker, implement these five functions using only Python's standard `math` module.

**Logit and sigmoid.** `clip(x, lo=0.01, hi=0.99)` bounds any score strictly inside [0.01, 0.99]. `logit(p) = math.log(p / (1.0 - p))` and `sigmoid(z) = 1.0 / (1.0 + math.exp(-z))`.

**Beta probability density** (`beta_pdf(x, a, b)`). Used by the HMM mastery update to compare "Mastered" vs. "Unmastered" curves:

$$\ln f_{\text{Beta}}(x; \alpha, \beta) = (\alpha - 1)\ln(x) + (\beta - 1)\ln(1 - x) - \left[\ln\Gamma(\alpha) + \ln\Gamma(\beta) - \ln\Gamma(\alpha + \beta)\right]$$

Compute ln Γ(·) via `math.lgamma()`.

**Regularised incomplete beta function** (`betainc(x, a, b)`, the Beta CDF). Evaluates P(grade ≤ x) for any Beta(α, β) state using Lentz's continued fraction algorithm (takes ~25 lines of pure Python and converges in under 40 iterations to 10⁻¹⁰ accuracy). Directly yields P(grade ≥ G) = 1.0 − betainc(G, α, β) for the soft interest–evidence divergence detector.

**Inverse Beta CDF** (`beta_ppf(q, a, b)`, the quantile function). Runs 30 steps of binary bisection on [0.0, 1.0] using `betainc(mid, a, b)` to find the exact score where the cumulative probability equals q. Calling `beta_ppf(0.25, alpha, beta)` gives you `lcb_25` (the 25th-percentile lower confidence bound) in ~8 microseconds.

## Module 3: the deterministic KT and conformal engine (`src/core/kt_engine.py`)

Build the complete `SoftGrades_KT_Recommended` mathematical engine from scratch in a single class `SoftGradesKTEngine`.

### Global cohort and item trackers (in-memory state)

- `cohort_mean`: running mean of all observed scores (initialised at 0.75 until 20 scores arrive).
- `item_stats[item_id]`: tracks count nᵢ and mean logit score z̄ᵢ to compute smoothed item difficulty:

$$d_i = \frac{n_i}{n_i + 20.0}\left(\bar{z}_i - \bar{z}_{\text{global}}\right)$$

- `conformal_q`: dictionary `{"STEM": 0.18, "Humanities": 0.22}` tracking the running 90th-percentile absolute prediction error |y − ŷ| via online stochastic quantile update:

$$q_d \leftarrow q_d + \eta_{\text{conf}} \left(\mathbb{I}\left(|y - \hat{y}| > q_d\right) - 0.10\right)$$

with step size η_conf = 0.02.

### Cold-start skill initialisation (`init_skill`)

| Case | τ | m₀ | α, β | P(L) |
| --- | --- | --- | --- | --- |
| Default (unseen skill) | 2.0 | cohort_mean | α = 2.0 · m₀, β = 2.0 · (1 − m₀) | 0.55 |
| Self-declared skill | 2.0 | y_declared | α = 2.0 · m₀, β = 2.0 · (1 − m₀) | 0.55 |
| Verified earlier course grade | 3.0 | 0.5 · y_grade + 0.5 · cohort_mean | α = 3.0 · m₀, β = 3.0 · (1 − m₀) | clip(y_grade, 0.30, 0.80) |

### Single-event update (`update_skill(state, y_eff, w, item_id, delta_days)`)

**Step A (difficulty adjustment):** y_adj = sigmoid(logit(y_eff) − dᵢ).

**Step B (forgetting decay):** P_F = 1.0 − exp(−0.002 · max(0, Δt)) and g = max(0.90, 1.0 − P_F).

**Step C (Beta grade buckets update):**

$$\alpha_{\text{new}} = g \cdot \alpha + w \cdot y_{\text{adj}} + 0.05, \quad \beta_{\text{new}} = g \cdot \beta + w \cdot (1 - y_{\text{adj}})$$

**Step D (HMM mastery update):**
- Decay prior mastery: L⁻ = P(L) · (1.0 − P_F).
- Compute tempering exponent: κ = clip(w / 3.0, 0.25, 1.5).
- Evaluate mastered likelihood f₁ = (f_Beta(y_adj; 8.0, 1.8))^κ and unmastered likelihood f₀ = (f_Beta(y_adj; 2.2, 4.2))^κ.
- Posterior via Bayes' rule:

$$L_{\text{post}} = \frac{L^{-} f_1}{L^{-} f_1 + (1 - L^{-}) f_0}$$

- Add learning transition (P_T = 0.15): P(L_new) = L_post + (1.0 − L_post) · 0.15.

**Step E (compute predictions and dual mastery gates):**
- Mean grade estimate: ŷ = α_new / (α_new + β_new).
- Lower confidence bound: lcb₂₅ = `beta_ppf(0.25, α_new, β_new)`.
- 90% conformal interval: [max(0.0, ŷ − q_d), min(1.0, ŷ + q_d)].
- Routine unlock gate: `routine_unlocked = (P(L_new) >= 0.85) and (N >= 3)`.
- Demonstrated proficiency gate: `proficiency_demonstrated = routine_unlocked and (lcb_25 >= 0.70)`.

## Module 4: 4-layer knowledge graph and mock seeder (`src/core/knowledge_graph.py`)

Implement the `KnowledgeGraphEngine` we designed earlier (`GoalNode`, `MacroNode`, `MicroSkillNode`, `ResourceNode`, and the 5 edge types), plus a built-in `generate_mock_seed()` function.

If `data/seed/` is empty (because your data team is still collecting data), `generate_mock_seed()` automatically writes a miniature valid dataset into `data/mock_seed/` covering:

- **3 goals:** GOAL_SWE, GOAL_DATA_ANALYTICS, GOAL_UPSC.
- **8 anonymised courses:** CS101 (Intro Programming), CS201 (DSA), CS302 (Databases), MA204 (Discrete Maths), MA201 (Linear Algebra), ST202 (Applied Statistics), HS301 (Governance & Public Policy), CH301 (Process Design Core).
- **15 micro-topics with prerequisite chains:** e.g., micro_arrays → micro_pointers → micro_call_stack → micro_recursion → micro_trees → micro_dp_memoization.
- **45 resources and exercises:** 1 video OER (NPTEL/MIT_OCW), 1 active coding/case-study exercise, and 1 diagnostic quiz per micro-topic, plus 4 milestones (MILE_SWE_PROJECT, MILE_ANALYTICS_PROJECT, MILE_MOCK_INTERVIEW_1, MILE_UPSC_OPTIONAL_ESSAY).

Upon loading, precompute `self.kc_distance_matrix = dict(nx.all_pairs_dijkstra_path_length(self.G_kc))` so RA4KT coherence and TSPP path queries execute in O(1) lookup time.

## Module 5: SQLite event store and instant replay (`src/core/event_store.py`)

Create an SQLite database wrapper (`data/buddy_state.db`) with three core operations to satisfy Section 6 (Data Control & Reset):

- **`append_event(event: EvidenceEvent)`**: inserts the event into `evidence_log` and immediately calls `update_skill()` to overwrite the cached row in `student_skill_state`.
- **`admin_edit_and_replay(student_id: str, edited_event_id: int, new_score: float)`**: updates the target row in `evidence_log`, resets that student's `student_skill_state` to cold-start priors, and loops over their chronological `evidence_log` rows through `SoftGradesKTEngine.update_skill()`. Because each step is pure arithmetic, replaying 20 semesters of events finishes in under 50 microseconds.
- **`reset_all()`**: drops all runtime tables, reloads `data/seed/` (or `data/mock_seed/`), and restores initial student profiles so judges can run isolated evaluations.

## Module 6: 6-signal behavioural normaliser (`src/adaptation/signal_normalizer.py`)

Convert all six Section 2.4 signals into `(y_eff, w, is_completion_only)` deterministically:

```python
def normalize_signal(event: EvidenceEvent) -> Tuple[Optional[float], float, bool]:
    # Signal 6: Course/Module completion without assessment
    if event.signal_type == "module_completion":
        return None, 0.0, True  # Marks completed=True, does NOT grant mastery

    # Base instrument weights
    base_weights = {
        "self_declared": 2.0,
        "prior_course_grade": 3.0,
        "diagnostic_quiz": 1.2,
        "active_exercise": 1.8,
        "tma_project": 3.3,
        "final_exam": 5.0,
    }
    w = base_weights[event.signal_type] * (1.0 + event.assessment_weight / 100.0)
    y_raw = min(0.99, max(0.01, event.raw_score / 100.0))

    # Signal 3 & 4: Attempts penalty and Time-spent penalty
    attempt_penalty = math.exp(-0.15 * max(0, event.attempts - 1))
    time_ratio = event.time_spent_mins / max(1.0, event.expected_time_mins)
    time_penalty = math.exp(-0.10 * max(0.0, time_ratio - 1.5))

    # Rapid-guess filter: fast wrong answer (<15% expected time and score < 50%)
    if time_ratio < 0.15 and y_raw < 0.50:
        w *= 0.30

    y_eff = min(0.99, max(0.01, y_raw * attempt_penalty * time_penalty))
    return y_eff, w, False
```

## Module 7: the 7-trigger adaptation switchboard (`src/adaptation/triggers.py`)

After updating `SkillKTState`, run `detect_triggers(prev_state, new_state, event, student_profile, goal_node)` to return a prioritised list of triggers:

| Trigger | Condition |
| --- | --- |
| `T1_FAST_FORWARD_SKIP` | `not prev_state.proficiency_demonstrated and new_state.proficiency_demonstrated` (P(L) ≥ 0.85, N ≥ 3, lcb₂₅ ≥ 0.70) |
| `T2_MICRO_STRUGGLE` | `new_state.consecutive_misses >= 2 or (y_eff < 0.50 and new_state.p_mastery < 0.60)` |
| `T3_COMPLETED_UNVERIFIED` | `new_state.module_completed == True and not new_state.proficiency_demonstrated` |
| `T4_INTEREST_EVIDENCE_DIVERGENCE` | Skill k is in `goal_node.target_skills` with threshold G, `new_state.assessments_taken >= 4`, and `1.0 - betainc(G, alpha, beta) < 0.20` |
| `T5_STUDENT_OVERRIDE` | Event is a user chat constraint/rejection mutating `locked_out_nodes` or semester credit preferences |
| `T6_GOAL_SWITCH` | Event changes `student_profile.goal_id` |
| `T7_ADMIN_EDIT` | Event originates from the Admin API modifying a past score or catalogue item |

## Module 8: micro-level adapter, RA4KT + TSPP (`src/adaptation/ra4kt_micro.py`)

This module handles weekly micro-topic adaptations (T1, T2, T3) directly from the RA4KT paper and Section 2.4.

### Fast-forward pruning (T1)

Remove all uncompleted passive video/reading modules and basic exercises for `node_id` from the student's current weekly schedule. Call `kg.get_outer_fringe(student_kt_states)` to pull the next unlocked dependent micro-topics into the liberated weekly hours.

### RA4KT counterfactual selection (T2, Algorithm 1 of RA4KT)

Given the struggling target micro-topic kc_target and the student's sequence of historical micro-topic interactions X_orig = [(kc₁, r₁^orig), …, (kc_T, r_T^orig)] in that parent skill:

1. Construct the actionability mask m_t = 𝕀(r_t^orig < 0.70) so only previously failed or unmastered ancestor micro-topics can be modified (m_t = 1), while already mastered micro-topics are strictly locked (m_t = 0).
2. Run the continuous relaxation loop (R_cf ∈ [0, 1]^T, initialised via Gumbel-Sigmoid or Gaussian perturbation on m_t = 1 positions) minimising:

$$\mathcal{L}_{\text{RA4KT}}(R_{cf}) = -\ln\left(f_{\text{KT}}(X_{cf}) + 10^{-8}\right) + \frac{\lambda_{\text{cons}}}{T}\sum_{t=1}^{T}(r_{cf,t} - r_{\text{orig},t})^2 + \frac{\lambda_{\text{coh}}}{T}\sum_{t=1}^{T} m_t (r_{cf,t} - r_{\text{orig},t})^2 d(kc_t, kc_{\text{target}})$$

   with λ_cons = 0.1 and λ_coh = 0.001, projecting R_cf ← R_cf ⊙ m + R_orig ⊙ (1 − m) after each step.
3. Extract the deduplicated set of flipped weak micro-topics S_kc = {kc_t | m_t = 1 and r_cf,t ≥ 0.5}.

### TSPP cognitive path ordering (Algorithm 2 of RA4KT)

Form node set V_CF = S_kc ∪ {kc_target} and look up pairwise shortest paths D(kcᵢ, kcⱼ) from `kg.kc_distance_matrix`. Starting from kc_target, greedily visit the nearest unvisited node in V_CF to form Hamiltonian path H, then reverse it (`H_ordered = list(reversed(H))`) so foundational prerequisites are taught first.

### Active-practice bundle packing

For each micro-topic in `H_ordered`, query Layer 4 `ResourceNode`s to build a 3-part bundle matching `student_profile.preferred_modalities`:

- 1× instructional OER (short_video or lecture_notes, ≤ 35% of bundle time)
- 1× active exercise (hands_on_coding or case_study, ≥ 50% of bundle time)
- 1× checkpoint quiz (diagnostic_quiz, ~15% of bundle time)

Fit the ordered bundles into `student_profile.weekly_hours_available` (e.g., 8 hrs/week for S1024).

## Module 9: macro multi-semester course solver (`src/adaptation/macro_solver.py`)

This module handles initial plan creation (Section 2.3) and macro adaptations (T4, T5, T6, T7) using `ortools.sat.python.cp_model` (or deterministic backtracking).

**Filter mastered and locked content.** Exclude all courses already completed and all micro-skills where `proficiency_demonstrated == True`. Exclude any course in `student_profile.locked_out_nodes` (from student rejection, T5).

**Enforce hard academic rules:**
- Per-semester credits ≤ `next_sem_credit_headroom` (e.g., 6 credits in Sem 6 for S1024) and `max_credits_per_sem` in later semesters.
- Total open electives scheduled across remaining semesters ≤ `remaining_open_electives` (e.g., 2 slots for S1024).
- Course c only scheduled in semester s if `semester_offered` matches the Odd/Even calendar and `student_profile.cgpa >= c.min_cgpa`.
- Prerequisite courses scheduled in strictly earlier semesters (s_prereq < s_target).
- Mutex pairs (c_a, c_b) never scheduled in the same semester (x_{c_a,s} + x_{c_b,s} ≤ 1).

**Overflow to weekly OER pool.** Any unmastered goal skill not covered by a selected institute course (due to the 2-elective-slot cap) is automatically handed to Module 8 to be scheduled via self-paced NPTEL/MIT OCW + active exercise bundles.

**MUS conflict detection for impossible requests (T5).** If a user says "Put Discrete Maths and DSA in Semester 6" or requests a course whose prerequisites or credit caps fail, the solver detects INFEASIBLE, identifies the exact violated rule (`MUTEX_RULE` or `CREDIT_CAP_6`), and returns the closest valid schedule so the buddy can explain why the request is impossible and present the best valid option.

## Module 10: plan verifier, PlanDelta and LiteLLM narrator (`src/adaptation/orchestrator.py`)

Tie all modules together into a single entry point `process_event(student_id, event)`.

1. **Execute pipeline:** run Module 6 (normalise) → Modules 5 and 3 (log and update KT state) → Module 7 (detect triggers) → Module 8 (micro adapt) and/or Module 9 (macro adapt).
2. **Run `verify_plan(new_plan)`:** deterministically assert zero hallucinated course codes, zero credit/prerequisite/CGPA/mutex violations, zero mastered skills re-assigned, and active-to-passive practice ratio ≥ 60%.
3. **Compute PlanDelta:** diff `old_plan` and `new_plan` and save `new_plan` as `version_to = version_from + 1` in SQLite `plan_versions`.
4. **Narrate via LiteLLM:**
   - Read `os.environ["LLM_MODEL"]`, `os.environ["LLM_API_KEY"]`, and `os.environ.get("LLM_API_BASE")`.
   - Pass the compact PlanDelta JSON and `SkillKTState` confidence intervals to `litellm.completion()` to generate a clear, multi-turn explanation covering what the student knows, what changed in their plan, why specific course codes/OERs were selected, and what trade-offs exist.
   - Include a deterministic Markdown fallback formatter if the LLM call times out.

## Recommended 4-step execution order for your coding agent

Instead of asking your coding agent to generate all 10 files in a single giant prompt, feed it 4 sequential TDD prompts:

| Build sprint | Modules built | Verification test before moving on |
| --- | --- | --- |
| Sprint 1: maths and state core | `schemas.py`, `stats.py`, `kt_engine.py`, `signal_normalizer.py` | Run pytest: verify that an inflated 85% self-declaration (τ = 2) drops below 60% after two failed quizzes, that P(L) ≥ 0.85 ∧ N ≥ 3 ∧ lcb₂₅ ≥ 0.70 gates mastery properly, and that 6-signal normalisation penalises multi-attempt slow solves. |
| Sprint 2: graph and SQLite store | `knowledge_graph.py` (with mock seeder), `event_store.py` | Run pytest: verify mock seed DAG has 0 cycles, Dijkstra distance matrix populates, `admin_edit_and_replay()` finishes in under 1 ms, and `reset_all()` restores exact initial state. |
| Sprint 3: micro and macro adapters | `triggers.py`, `ra4kt_micro.py`, `macro_solver.py` | Run pytest: verify T1 prunes mastered lessons, T2 runs RA4KT + TSPP to output prerequisites in bottom-up order with active exercises, and T5 catches impossible credit/mutex requests on student S1024. |
| Sprint 4: orchestrator and demo simulation | `orchestrator.py`, `test_e2e_adaptation.py` | Run pytest: execute the Section 7 side-by-side simulation showing S1024's plan diverging after a strong (92%) vs. weak (35%) mid-semester recursion quiz, producing verified PlanDelta JSONs and LiteLLM explanations. |
