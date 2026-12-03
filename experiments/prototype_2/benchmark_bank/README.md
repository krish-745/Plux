# Prototype 2 comparison question bank

This lab fixture covers 20 Discrete Mathematics skills (`CSX09`) and 20 Digital Logic and Computer Organization skills (`CSX07`). [skills.json](skills.json) lists their existing L3 IDs and prerequisite links from the integration graph at `2d95a13a`. Every prerequisite in the fixture is itself in the fixture.

[questions.jsonl](questions.jsonl) contains 1,440 questions. Each skill gets six practice questions and six held-out questions per difficulty band across easy, medium, and hard. The 720 held-out questions come from 360 authored families reserved in full, with three families per skill and band. The expanded bank keeps all 720 practice questions and the original 240 held-out questions, and adds 480 held-out questions. Give both engines the `practice` rows and keep the `holdout` rows and keys with the evaluator.

The file includes 94 code-gradable questions reused from bank v37 (bank SHA `7ae3ae3c77df5801c5b94e829decc159bd2a5188584a04eab33482439b249425`). Reuse is capped at two items per skill and difficulty band to leave room for distinct lab practice families. The 1,346 `lab40` items are original and have programmatic keys. The question templates cover [Discrete Mathematics](discrete.py), [Digital Logic](digital.py), and the additional held-out families for [Discrete Mathematics](discrete_holdout.py) and [Digital Logic](digital_holdout.py). Bank items keep their stored difficulty. Lab items use authored difficulty bands that have yet to be measured with students. The reused items have no template-level annotations, so all are in practice.

Questions carry one `skill_id`, a `family`, a difficulty `band`, a numeric `difficulty` on the 1–10 scale, and a `split`. Render the optional `stem` before the `prompt`. Numeric answers are JSON numbers. Multiple-choice and multiple-select keys are zero-based option indices, collected in a list.

Run from the repository root to check coverage, unique prompts, family separation, answer shape, and byte-for-byte reproducibility.

```sh
python -m experiments.prototype_2.benchmark_bank.build --check
```

The fixture is separate from production seed data and contains no learner profiles, responses, or review events.
