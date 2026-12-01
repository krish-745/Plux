# Prototype 2: the core loop, step by step

Step 1, the state and mastery engine, is built: one Bayesian IRT ability per skill coupled with FSRS-6 memory, plus question calibration (frozen seeds and a nightly batch). The design is `ARCHITECTURE.md`. Prototype 2 is its own core loop and imports nothing from prototype 1. The onboarding and starting-guess design (not built yet) is `ONBOARDING.md`.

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

Two nightly batch jobs learn from the answer log, each saving a new numbered version that the next `Engine` picks up:

- `python -m experiments.prototype_2.calibrate`: question difficulties from real answers (`ARCHITECTURE.md` section 12).
- `python -m experiments.prototype_2.tuner`: FSRS weights from real reviews.

## Files

| File | Does |
| --- | --- |
| `config.py` | Every constant, versioned in `p2_config` |
| `item_params.py` | Question → (a, b, c); a skill's reference difficulty |
| `evidence.py` | Answer or total score → observations with weights |
| `prior.py` | Where a skill's ability starts |
| `belief.py` | The weighted 3PL update |
| `memory.py` | FSRS-6, one review at a time |
| `mastery.py` | The skill state and its status rules |
| `engine.py` | `Engine.on_event`, `Engine.read`, `replay` |
| `store.py` | All Postgres access |
| `calibrate.py` | Nightly question calibration: versioned difficulties, anchored |
| `tuner.py` | Batch FSRS re-fit behind the adopt-if-better guard |
| `schema.sql` | The `p2_*` tables |
| `pg_setup.sh` | Local Postgres with the graph |
