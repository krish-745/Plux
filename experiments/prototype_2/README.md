# Prototype 2: the core loop, step by step

Step 1, the state and mastery engine, is built: one Bayesian IRT ability per skill coupled with FSRS-6 memory, plus question calibration (frozen seeds and a nightly batch). The design is `ARCHITECTURE.md`. Prototype 2 is its own core loop and imports nothing from prototype 1. Step 2, onboarding up to the first plan's input, is built too: the new starting guess, the diagnostic, spreading, the student's own level, the skill map and the nightly prior fit. Its plan and results are `ONBOARDING.md`.

## Run it

```bash
experiments/kg/pull.sh                          # stream 4's latest graph into experiments/kg/base (if not already)
experiments/prototype_2/pg_setup.sh             # Postgres on port 5434 with that graph loaded; prints DATABASE_URL
export DATABASE_URL=postgresql://funda:funda@127.0.0.1:5434/funda
.venv/bin/python -m pytest experiments/prototype_2 -q
```

After a new pull, run `pg_setup.sh --reset`: a test fails when Postgres holds an older graph than the pull.

Every test needs Postgres. Without it the suite fails rather than skipping.

## Use it

```python
from experiments.prototype_2 import store
from experiments.prototype_2.engine import Engine
from experiments.prototype_2.evidence import AnswerEvent

eng = Engine(store.connect())
eng.on_event(AnswerEvent("ev1", "student-1", question_id, correct=True, at=now, hints=0))
view = eng.read("student-1", skill_id, now)    # status, mastery, cautious, recall, due_at
```

Onboarding (`ONBOARDING.md`):

```python
from experiments.prototype_2.onboarding import Onboarding

ob = Onboarding(eng)
ob.save_facts("student-1", now, programme="cse", semester=3, goals=[("goal_software_engineer", True)],
              claims={"CSX02": "confident"}, hours_per_week=8)
while (pick := ob.next_question("student-1", now)) is not None:
    ob.answer("student-1", pick.question_id, correct=..., at=now, time_spent_s=40)   # or not_covered=True
maps = ob.skill_maps("student-1", now)       # per goal: proven, probably_known, ready, locked
ob.reveal(maps)                              # ["You're N skills from Software engineer."]
```

Three nightly batch jobs learn from the answer log, each saving a new numbered version that the next `Engine` picks up:

- `python -m experiments.prototype_2.calibrate`: question difficulties from real answers (`ARCHITECTURE.md` section 12).
- `python -m experiments.prototype_2.tuner`: FSRS weights from real reviews.
- `python -m experiments.prototype_2.prior_fit`: the starting-guess settings from students' first real answers (`ONBOARDING.md` 4.6).

The onboarding evaluation (made-up students): `python -m experiments.prototype_2.eval_onboarding`.

## Files

| File | Does |
| --- | --- |
| `config.py` | Every constant, versioned in `p2_config` |
| `item_params.py` | Question → (a, b, c); a skill's reference difficulty |
| `evidence.py` | Answer or total score → observations with weights |
| `prior.py` | Where a skill's ability starts: the typical-student start plus pulls (`ONBOARDING.md` 4) |
| `belief.py` | The weighted 3PL update |
| `memory.py` | FSRS-6, one review at a time |
| `mastery.py` | The skill state and its status rules |
| `engine.py` | `Engine.on_event`, `Engine.read`, `replay` |
| `store.py` | All Postgres access |
| `calibrate.py` | Nightly question calibration: versioned difficulties, anchored |
| `tuner.py` | Batch FSRS re-fit behind the adopt-if-better guard |
| `schema.sql` | The `p2_*` tables |
| `pg_setup.sh` | Local Postgres with the graph |
| `diagnostic.py` | The onboarding check: which question next, and when to stop |
| `onboarding.py` | Stage A facts, onboarding answers, the skill map and the reveal |
| `prior_fit.py` | Nightly re-fit of the starting-guess settings behind a held-out guard |
| `eval_onboarding.py` | The onboarding evaluation on made-up students (`ONBOARDING.md` 9, 13) |

## Semester course planner

Use `Onboarding.semester_plan()` to generate the verified CP-SAT course schedule. See [Semester planning](SEMESTER_PLANNING.md) for inputs, examples, rules, and tests.
