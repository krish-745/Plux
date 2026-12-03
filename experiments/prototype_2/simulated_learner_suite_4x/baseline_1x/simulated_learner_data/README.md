# Simulated Learner Dataset (`SIMULATED_LEARNER_DATA_SPEC.md`)

An independent, engine-agnostic benchmark dataset and trace-driven cognitive learner simulator built strictly to [`SIMULATED_LEARNER_DATA_SPEC.md`](../SIMULATED_LEARNER_DATA_SPEC.md) using the reference [`benchmark_bank`](../benchmark_bank/README.md) (`40` L3 skills across `CSX09` and `CSX07`, `720` practice + `720` held-out questions).

**Zero algorithmic coupling:** the cognitive simulator uses dual-trace memory (durable conceptual schema + short-term working activation), heterogeneous learning-curve families, stretched-exponential decay, prerequisite bottlenecks, systematic misconceptions, slip/guess errors, hint scaffolding (0–2 hints: `nudge` then `step`), retries, solution reveals, and cognitive response timing—designed independently of any adaptive engine under test.

## Learner Archetypes (15 Heterogeneous Profiles)

| Archetype | Learning Curve & Behavioral Pattern |
| --- | --- |
| `fast_exponential` | Rapid initial acquisition, asymptotic fluency in 2–4 tries, fast solving speed, low hint usage |
| `gradual_power` | Incremental diminishing-returns power curve (`(exposures + 1)^(-alpha)`), moderate speed & hints |
| `s_curve_aha` | Slow initial climb followed by a sharp non-linear conceptual breakthrough once insight threshold is reached |
| `step_plateau` | Discrete competence stages separated by plateaus; advances via spaced consolidation or harder challenge |
| `fragile_crammer` | Fast short-term within-session activation gain, weak long-term consolidation unless spaced, steep multi-day decay |
| `slow_durable` | Slow initial acquisition, deliberate longer solving times, high persistence, minimal decay across long gaps |
| `careless_erratic` | Strong conceptual growth coupled with elevated slip probability on attempt 1; recovers quickly on retry |
| `guesser_rusher` | Rapid guessing on MCQ/MSQ (~1.4–4.4 s), avoids hints, low persistence, skips/abandons hard numeric items |
| `hint_dependent_scaffolder` | Frequently takes 1–2 hints (`nudge`, `step`) or `solution_reveal`; relies on scaffolding |
| `prerequisite_gapped` | Strong overall aptitude with severe gaps on specific foundational root skills, bottlenecking downstream topics |
| `misconception_prone` | Holds persistent misconceptions on targeted skills causing repeated wrong answers until corrective feedback |
| `rusty_returner` | Dormant prior knowledge decayed at start, triggers strong relearning savings once re-engaged |
| `miscalibrated_overconfident` | Self-reports `advanced`/`intermediate` despite weak true baseline, low help-seeking |
| `miscalibrated_underconfident` | Self-reports `beginner`/`unknown` despite strong aptitude and fast acquisition |
| `intermittent_inconsistent` | Irregular study attendance (misses ~32–50% of scheduled windows), creating multi-day and week-long gaps |

## Files in `release/`

- **Shared pre-run**: `manifest.json`, `learners.jsonl`, `cases.jsonl`, `course_entries.jsonl`, `availability.jsonl`
- **Evaluator only**: `assessment_assignments.jsonl`, `private_reference.jsonl`, `private_learner_profiles.jsonl`
- **Trace records** (access scoped by `session.kind`: `study` shared when occurring, `assessment` evaluator-only): `sessions.jsonl`, `opportunities.jsonl`, `events.jsonl`

## Usage

Generate or regenerate the release:

```bash
.venv/bin/python -m experiments.prototype_2.simulated_learner_data.generator
```

Validate all constraints and emit coverage summary (`coverage_report.md`, `coverage_summary.json`):

```bash
.venv/bin/python -m experiments.prototype_2.simulated_learner_data.validate
```

Run tests:

```bash
.venv/bin/python -m pytest experiments/prototype_2/simulated_learner_data -q
```

Online adaptive benchmarking interface (for comparing two adaptive engines on identical learners/cases/windows/assignments):

```python
from experiments.prototype_2.simulated_learner_data import QuestionBank, SimulatedLearnerEnvironment
# Call env.present_question(case_id, session_id, session_kind, opportunity_id, question_id,
#                           presented_at, remaining_budget_ms, earlier_opportunities, earlier_events, ...)
```
