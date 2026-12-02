# Plan: the flexible proof rule goes live (3 Dec)

Decision: DECISIONS §6 Proof-3 (tech lead, 3 Dec). PLAN B-2c.5.

## What we're switching to

A topic is **Proven** when all of these hold:

1. Right answers on 2 different questions.
2. The latest answer isn't a miss.
3. **We're sure enough about the score.** The low end of the score's 90% confidence band is at least 0.75.

The score is the chance the student gets a typical question on the topic right (0 to 1, starting at 0.5). Alongside it we
now keep how unsure we are. Every answer makes us surer; days without practice make us a little less sure. So a
consistent student proves sooner and an erratic one needs more evidence.

Settings: `proof_rule = confident_elo`, `CONF_Z = 1.28` (90%), `CONF_BAR = 0.75`, `CONF_PRIOR_VAR = 2.0`,
`CONF_DRIFT_PER_DAY = 0.01`. Today's rule (`d017`, score line 0.85) stays as a preset, one switch away.

## Why (simulated students, `wbs/5.lab-flexible-proof`, `experiments/prototype_1_3/out/flexible_proof/`)

Consistent students, real bank sizes, 5 seeds:

| Rule | Topics proven | Proven wrongly (true mastery under 0.8) | Checks, topics already known |
| --- | --- | --- | --- |
| d017 (today) | 1,362 | 0 | 23 |
| **Flexible middle (this)** | 1,000 | 1 (0.1%) | **18** |

Trade: about 5 fewer checks on topics the student already knows, and the rule reacts to how steady the student is. Cost:
about 25% fewer topics proven, and 0.1% wrong proofs. All simulated; none of it is real learning.

## Steps

| Id | Step | Files | Done when |
| --- | --- | --- | --- |
| FP-1 | Bring the rule onto the base from `wbs/5.lab-flexible-proof` (code, tests, results) | `experiments/prototype_1_3/kt_engine.py`, `schemas.py`, `settings.py`, `tests/test_confident_proof.py` | Lab tests green on the base |
| FP-2 | Middle setting: `CONF_Z = 1.28`, `CONF_BAR = 0.75`; preset `confident` uses them; move the lab note in `ASSUMED` to "chosen 3 Dec, simulated only" | `settings.py` | Unit test pins the two values |
| FP-3 | Save the uncertainty: `elo_var` is stored wherever topic state is stored (engine schema or the state JSON). Old rows with no value start at `CONF_PRIOR_VAR` | engine state store, migration | A saved and reloaded state keeps `elo_var`; old rows load |
| FP-4 | Reset and seed: reset reloads `elo_var` with the rest (Reset-1); seeded students start at the prior | seed loader, reset | Reset test: values equal a fresh seed |
| FP-5 | Make `confident` the live preset; `d017` stays selectable by the admin preset switch | `settings.py`, admin presets | `/api/admin/status` shows `confident` |
| FP-6 | The evidence line says why: "Proven: 4 right on 3 questions, we're 90% sure you'd get at least 3 in 4 right". It also says why not yet ("2 more steady answers") | `views.py`, narrate | Screen test for both lines |
| FP-7 | Re-run the checks that use proof: engine tests, the Adobe eight cases, the journey eval, the false-Proven replay | `evals/`, `experiments/prototype_1_3/tests` | All green, or each change explained in a §6 row |
| FP-8 | Fall-back rule: if FP-7 shows false Proven above 1% on any eval, switch back to `d017` and write a §6 row | — | — |
| FP-9 | Next (not blocking): start each topic's score from the student's course grade instead of 0.5, tested in the simulator first | `flexible_proof.py`, `kt_engine.py` | Simulator table against this rule |

Order: FP-1 to FP-4, then FP-5, then FP-6 and FP-7 together. Owner: tech lead; tech-2 reviews the maths.
