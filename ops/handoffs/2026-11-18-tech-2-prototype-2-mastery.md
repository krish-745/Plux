# Handoff: prototype 2 step 1, IRT + FSRS-6 mastery engine and question calibration (tech-2, 2026-11-18)

## What changed
- New `experiments/prototype_2/` on `wbs/5.1-research` (3f651e1, 80a1fce): one Bayesian 3PL ability per skill plus FSRS-6 memory, replacing prototype 1's belief buckets, Elo proof and review ladder. Plus question calibration: frozen seeds from stream 4's 1-10 rating and a nightly anchored batch (`calibrate.py`), versioned so replays stay exact. Design: `experiments/prototype_2/ARCHITECTURE.md`.
- All inputs and state live in Postgres. `experiments/prototype_2/pg_setup.sh` starts one on port 5434 and loads stream 4's graph (common + cs, commit 3f11a8f). 55 tests, all on Postgres; the suite fails without it.
- Deleted stale graph copies on this laptop (root `kg/`, `funda.db`, `experiments/kg/out/`). `experiments/kg/conftest.py` stops pytest picking up stream 4's tests in the pulled graph.
- Prototype 1 is unchanged.

## Half-done and open
- Not connected to the rest of the core loop yet (planner, item choice, triggers). `adapter.py` maps a skill's state into prototype 1's `SkillKTState` fields for that.
- The new Proven rule and FSRS replacing the ladder change D017 and settle D019: needs the tech lead and tech-pm before it goes live. The screen wording needs the product lead.
- T028 (log every review): `p2_answer_log` plus the replay test meet its "done when" for prototype 2. Not marked done; confirm with tech-pm.
- Uncommitted on the branch, not part of prototype 2: `engine/__init__.py`, `engine/data/cards.sample.json`, the retention README and REPORT, `experiments/t020/out/a2_*`.
- `scripts/decisions-index.sh --check` failed at the start of this session; the index on main needs regenerating.

## Do first next time
1. `experiments/prototype_2/pg_setup.sh`, then export the DATABASE_URL it prints.
2. Ask the tech lead and tech-pm about D019 and the prototype 2 Proven rule.
3. The next prototype 2 step, as tech-2 lays it out.

## Feeds
- Stream 4 (tech-1): prototype 2 reads `kg_questions.difficulty`, `tests` weights and `kg_skill_canonical`; a rating change after the first seed no longer moves a question.
- Stream 2 (tech-pm): T028's log fields, and a Postgres engine to evaluate.
- Stream 1 (product lead): what the screen shows (mastery plus how sure we are).
