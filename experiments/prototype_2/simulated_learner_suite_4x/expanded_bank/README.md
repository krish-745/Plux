# Expanded Multi-Level KG & 5,760-Question Benchmark Bank (`expanded_bank`)

This directory expands the `1x` benchmark region (`40` L3 skills, `1,440` questions across `CSX07` & `CSX09`) cleanly by **4x** inside the isolated `simulated_learner_suite_4x` suite without altering `experiments/prototype_2/benchmark_bank/`.

## Multi-Level Knowledge Graph Slice

Built deterministically from snapshot `experiments/kg/live/a164523a7387d63cb3c512bd16fca200408846b7/kg/cs/cse/out/{levels.json, graph.json}` and `baseline_1x/benchmark_bank/`:

- **L0 Goals (`goals.json`)**: `4` overarching learning tracks (`goal_software_engineer`, `goal_ai_engineer`, `goal_quant`, `goal_gate_cs`).
- **L1 Courses (`courses.json`)**: `8` CSE courses (`CSX02`, `CSX03`, `CSX06`, `CSX07`, `CSX09`, `CSX11`, `CSX16`, `CSX19`) spanning foundational programming, discrete math, algorithms, digital logic, theory of computation, computer architecture, and operating systems, with cross-course prerequisite edges preserved.
- **L2 Macro-Topics (`topics_l2.json`)**: `58` unique canonical L2 topic nodes partitioning all `160` L3 skills (`CSX02`: 6, `CSX03`: 8, `CSX06`: 9, `CSX07`: 10, `CSX09`: 8, `CSX11`: 5, `CSX16`: 6, `CSX19`: 6).
- **L3 Leaf Skills (`skills.json`)**: `160` strictly prerequisite-closed leaf skills (`40` original `baseline_1x` skills preserved + `120` added CSE skills).

## Question Bank (`questions.jsonl`)

- **Total items**: `5,760` questions (`36` per L3 skill across all `160` skills = exact **4x** of `1,440`).
- **Balanced per `(skill_id, split, band)`**: exact `6` questions in every `(skill, practice|holdout, easy|medium|hard)` cell (`difficulty`: `1..3` easy, `4..7` medium, `8..10` hard), covering all `10` difficulty levels `1..10`.
- **Sources**:
  - `1,440` original `baseline_1x` items preserved verbatim.
  - `522` valid single-skill items ingested from `live/bank/out/*.jsonl` into `split="practice"`.
  - `3,798` deterministic code-computed parameterized domain items (`templates/`) across `numeric`, `mcq`, and `msq`.
- **Anti-leakage & integrity checks**: unique question IDs, globally unique normalized prompts, strict disjoint `(skill_id, family)` and prompt sets between `practice` and `holdout`, and validated grading keys.

Re-verify or rebuild at any time:

```bash
python3 -m experiments.prototype_2.simulated_learner_suite_4x.expanded_bank.build_bank --check
```
