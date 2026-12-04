# Simulated Learner Benchmark Suite (4x Multi-Level Edition)

This directory is an isolated **4x multi-level synthetic evaluation suite** conforming to `../SIMULATED_LEARNER_DATA_SPEC.md`, containing:

- **`baseline_1x/`**: Verbatim archival copy of the original `1x` benchmark (`40` L3 skills, `1,440` questions, `120` learners, `144` cases, `57,383` opportunities, `111,489` events). Original files in `../benchmark_bank/` and `../simulated_learner_data/` remain untouched.
- **`expanded_bank/`**: Expanded multi-level KG region (`4` L0 goals, `8` L1 courses, `58` L2 macro-topics, `160` prerequisite-closed L3 skills) and `5,760`-question bank (`2,880` practice + `2,880` holdout, `6` items per `(skill, split, band)`, `1..10` difficulties, `numeric`/`mcq`/`msq`).
- **`release/`**: Complete `4x` unbiased synthetic learner dataset (`480` learners, `576` cases, `249,961` opportunities, `478,353` events) with L2 `topic_self_reports` in `course_entries.jsonl` and multi-level evaluator ground truth (`private_reference.jsonl`, `private_reference_l2.jsonl`, `private_reference_l1.jsonl`).

- **`release_scope_lessons/`**: Matched variant with L3 learning outcomes, timed instruction, and independent follow-up questions.
- **`release_durable_recall/`**: The same scope and lesson design with corrected treatment of durable knowledge and assessment.

## Corrected durable recall

The original simulation treated temporary activation as a fixed share of ability. When activation faded, it removed part of the student's ability even if their conceptual knowledge stayed unchanged. With conceptual knowledge at 0.98, zero activation and a 5% slip rate, the old reference gave 79.4% on the canonical skill check. The corrected model gives 88.4% for the same learner and ordinary scaffolding dependence, with prerequisites ready. Temporary activation now provides a bounded boost. The canonical fresh numeric check uses the same success function as the simulator's unaided responses. Test questions record a response without themselves teaching the skill in this release.

The scope factors, question bank, cohorts, course entries, attendance inputs and held-out assignments are available for matched comparisons. The benchmark retains the original attendance and timing estimates. It is still a synthetic model with assumed learning rates.

```bash
suite=experiments/prototype_2/simulated_learner_suite_4x
.venv/bin/python -m experiments.prototype_2.simulated_learner_suite_4x.generator --skill-scopes "$suite/skill_scopes.jsonl" --durable-recall
.venv/bin/python -m experiments.prototype_2.simulated_learner_suite_4x.validate --release-dir "$suite/release_durable_recall"
```

[Release manifest](release_durable_recall/manifest.json) · [Validation and coverage](release_durable_recall/coverage_summary.json)

## Skill scope and worked examples

[The scope catalog](skill_scopes.jsonl) describes one to three learning outcomes for each of the 160 L3 skills. For example, `break` and `continue` has one outcome, predicting which statements execute next. FSM design has three, covering the states and transitions, building an encoded table, and deriving a sequential circuit. The variant uses learning-gain factors of 1.6, 1.0 and 0.75 for these three scope sizes. The factors are simulation assumptions. Item difficulty, initial knowledge, learner differences and the question keys come from the original inputs.

When first attempts miss on two distinct practice questions for a skill, the reference trace can spend study time on a worked example. The lesson changes the simulated learner's state and produces no grade. A fresh practice question on the same skill follows, using a different family from the triggering questions and allowing one unaided submission. The reference trace allows at most one lesson per session and one per skill per case. The lesson record represents simulated instruction time and topic. It contains links to the missed opportunities and carries no lesson text or answer key.

- `skill_scopes.jsonl` records `skill_id` and `learning_outcomes`.
- `lessons.jsonl` records `lesson_id`, `session_id`, `skill_id`, `kind`, `started_at`, `closed_at`, `active_ms`, and `source_opportunity_ids`.
- `opportunities.jsonl` uses `lesson_id` to link a lesson to its check. Held-out assignments, prompts and keys stay separate from the study trace.

The generated variant covers 480 learners and 576 cases, with 56 one-outcome, 76 two-outcome, and 28 three-outcome skills. It contains 15,082 completed worked examples and 15,078 submitted checks. It matches the original learner IDs, split, course entries, study windows, assessment assignments, and bank hashes. [Manifest](release_scope_lessons/manifest.json) · [Coverage](release_scope_lessons/coverage_summary.json)

For a new closed-loop evaluation, construct `QuestionBank` with the variant's `skill_scopes.jsonl`. Use `present_lesson` to apply instruction within the study window and `present_question` with the corresponding `lesson_id` for an unaided check. The recorded lessons can also be passed as `earlier_lessons` for deterministic replay. The current benchmark commands still default to the original release.

```bash
suite=experiments/prototype_2/simulated_learner_suite_4x
.venv/bin/python -m experiments.prototype_2.simulated_learner_suite_4x.generator --skill-scopes "$suite/skill_scopes.jsonl"
.venv/bin/python -m experiments.prototype_2.simulated_learner_suite_4x.validate --release-dir "$suite/release_scope_lessons"
```

## Design & Unbiasedness Guarantee

Both the expanded question bank and cognitive simulator (`archetypes.py`, `learner_model.py`, `generator.py`) were designed **independently of any mastery, retention, or adaptive scheduling algorithms** in this repository, grounded strictly in educational psychology and cognitive skill-acquisition principles:

1. **Multi-Level Knowledge Priors (`L0 -> L1 -> L2 -> L3`)**: Correlated domain aptitudes across the 8 CSE courses (`CSX02`, `CSX03`, `CSX06`, `CSX07`, `CSX09`, `CSX11`, `CSX16`, `CSX19`), L2 macro-topic coherence across 58 topics, L3 leaf-skill offsets across 160 skills, and both within-course and cross-course prerequisite readiness effects.
2. **15 Cognitive & Behavioral Learner Archetypes**: Spanning `fast_exponential`, `gradual_power`, `s_curve_aha`, `step_plateau`, `fragile_crammer`, `slow_durable`, `careless_erratic`, `guesser_rusher`, `hint_dependent_scaffolder`, `prerequisite_gapped`, `misconception_prone`, `rusty_returner`, `miscalibrated_overconfident`, `miscalibrated_underconfident`, and `intermittent_inconsistent`.
3. **Rich Interaction Telemetry**: Exact attempt durations (`active_ms`, plus distinct `null` missing and `0` measured-zero observations), hints (`0..2`, `"nudge"` and `"step"`, before first attempt and between retries), multi-attempt retries (`attempt_number = 1..4`), `solution_reveal`, `not_covered`, `skipped`, `abandoned`, missed study windows, and multi-week retention gaps.

## Verification & Reproduction

```bash
# 1. Verify or rebuild the 4x KG & 5,760-question bank
python3 -m experiments.prototype_2.simulated_learner_suite_4x.expanded_bank.build_bank --check

# 2. Regenerate the 4x synthetic cohort release
python3 -m experiments.prototype_2.simulated_learner_suite_4x.generator

# 3. Validate all spec invariants and regenerate release/coverage_summary.json
python3 -m experiments.prototype_2.simulated_learner_suite_4x.validate

# 4. Run full test suite (expanded bank, 4x coverage, multi-level L3/L2/L1 replay, online interface)
.venv/bin/python -m pytest experiments/prototype_2/simulated_learner_suite_4x/tests/test_suite_4x.py -v
```
