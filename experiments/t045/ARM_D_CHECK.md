# Arm d wiring check

The original 520/1,142 false Proven (45.5%) is from simulated students using the original adapter. The corrected arm d run goes to `out/armd/`. The original full results remain the record of that run.

## Inputs to prototype 2

- IDs and correctness were already consistent. The `kg:` source ID joins quiz and exercise copies. The right/wrong flag comes from e12's 0/100 score (`experiments/t020/e12_proof.py:209–215`, `experiments/prototype_1/real_run.py:127–138`).
- Difficulty was mismatched. The original watcher used a separate rounded source hash (`70de8a8:experiments/t045/watchers.py:113–121`). The fix uses the same e12 generating item difficulty on the logit scale and takes the leaf reference median over distinct sources, preferring the quiz copy (`experiments/t045/watchers.py:128–140`). The graph has no calibrated ranks or MCQ option counts. Format controls the built-in guessing floor (`experiments/prototype_2/item_params.py:31–42`).
- Evidence weights were mismatched. The original watcher used weight 1 and tracked first attempts per leaf (`70de8a8:experiments/t045/watchers.py:124–129`). The fix uses the answered leaf's graph `tests` weight and the student's first attempt on the canonical source (`experiments/t045/watchers.py:94–102,143–148`). Prototype 2 multiplies by the tag weight and gives retries zero evidence (`experiments/prototype_2/evidence.py:97–118`).
- Hints are zero. The simulator provides equal spent and expected minutes. Both now reach `AnswerEvent` in seconds (`experiments/t045/watchers.py:143–146`). A ratio of 1 has the same weight and flags as the old omitted timing (`experiments/prototype_2/evidence.py:91–118`).

## Outcome and PRD match

- The three arms score their first Proven crossing on the answered graph leaf. They use the same cumulative quiz count and post-answer hidden mastery below 0.80 (`experiments/t020/e12_proof.py:221–233`, `experiments/t045/watchers.py:158–160`, `experiments/t045/sweep.py:94–106`). Practice can move arm d and count as a distinct pass. Arms b/c require strong quiz evidence for their bar (`experiments/t020/e12_proof.py:17–18`, `experiments/prototype_2/engine.py:95–114`).
- The default gate matches 04e §1. Cautious mastery is at least 0.80 with z = 0.674, two distinct passes, and the last counted answer a pass (`docs/prd_v2/04e-engine-and-learning-math.md:21–23`, `experiments/prototype_2/config.py:47–50`, `experiments/prototype_2/mastery.py:48–67`).
- 04e §5 describes displayed proof and levels. Arm d measures first acquisition, before due can become Shaky, on individual leaves (the singleton-unit case). T045 Intermediate uses arm c. The rerun does not measure multi-leaf units, the production review schedule, or the PRD's remaining evidence factors (`docs/prd_v2/04e-engine-and-learning-math.md:50–54,62–77,83–87`).
- Prototype 2 still uses an answer model with format-specific guessing and course/prerequisite priors, while e12 generates answers with a shared response curve. The adapter dates available grades at simulation start. The corrected result applies to this simulated cohort and bank (`experiments/prototype_1/real_run.py:38–40,61–62`, `experiments/t045/watchers.py:130–142`, `experiments/prototype_2/prior.py:38–47`).
