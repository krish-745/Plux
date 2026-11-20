# Deterministic engine (experiment copy)

A copy of stream 5's personalisation, adaptation and mastery work from `origin/wbs/5.1-research` at `28f3d3c` (2026-11-14), for experimenting on this branch. The branch stays the source of truth.

| Folder | What |
| --- | --- |
| `engine/` | D010 contracts: cards over leaf skills, per-leaf evidence, `check`, `next_step`, `diagnose` (pure, no LLM or DB) |
| `app/` | CP-SAT planner, QuickXPlain conflicts, independent validator, replan, LLM parse and explain |
| `experiments/prototype_1/` | The full loop: priors → semester plan → weekly plan → verify → belief update → triggers. Read `PERSONALISATION_PIPELINE.md` first |
| `experiments/t020/` | The engine-path experiments and results (`T020-results.md`); picks agreed in `docs/ref/D017-engine-picks-t020.md` |
| `experiments/kg/` | Graph loader and variants. `base/` (gitignored) holds a copy of `../knowledge_graphs/kg` |
| `docs/` | LLM vs deterministic table, adaptation reading, and snapshots of D009, D010, D015, D017, I-501, T007, T010, T020 in `docs/ref/` |

Setup, from this folder (Python 3.13: ortools has no 3.15 wheel yet):

    uv venv -p 3.13 .venv && uv pip install -p .venv/bin/python -e '.[dev]'
    rm -rf experiments/kg/base && mkdir experiments/kg/base && cp -R ../knowledge_graphs/kg/. experiments/kg/base/ \
      && echo '{"ref": "local copy"}' > experiments/kg/base/SOURCE.json
    # students (gitignored): macOS tar has no --wildcards, so not pull_students.sh
    D=experiments/prototype_1/data/real/students; mkdir -p $D && git -C ../.. archive origin/wbs/2.1-synthetic-profiles evals/students \
      | tar -x -C $D --strip-components=2 --include='*.yaml' && echo '{}' > $D/SOURCE.json
    .venv/bin/python -m experiments.prototype_1.full_run --students S028,S026 --weeks 8

Tests are copied as they are on the branch but have not been run here. On the untouched branch, 4 of them already fail (`test_replan::test_failed_core_course_comes_back` and 3 in `test_real_data.py`).
Known drift: `experiments/prototype_1` calls OpenRouter directly. CLAUDE.md allows the LLM provider only through LiteLLM.
