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

The default package suite is `python -m pytest` from this directory. It uses synthetic SQLite fixtures.
The nested prototype's real-data tests need their own inputs and test run.
Known drift: `experiments/prototype_1` calls OpenRouter directly. CLAUDE.md allows the LLM provider only through LiteLLM.

## Milestone scheduling

Set `FUNDA_MILESTONES=1` to enable experimental scheduling. A `PlanRequest` can carry
`project`, `internship` and `exam` skill milestones with deadlines relative to the
first planned term. The existing catalogue milestones use the same admission
rules. If milestones cannot all fit, the solver considers them in ID order and
drops a milestone only after proving it conflicts with the constraints already
admitted. The plan reports the milestone's name, `reason_code` and explanatory note.

`exam_window` and `booking` milestones block all dates from `start_date` through
`end_date`, inclusive. Each new course item gets one `study_day` within its term on
an allowed weekday. The date represents a study block, while the course's
recurring timetable remains in `timeslot`.

With the flag unset or set to `0`, existing requests use the legacy planner and
serialization. The regression suite compares canonical outputs with the
pre-change fixtures, exercises missed deadlines and rejects study blocks placed
on booked days.
