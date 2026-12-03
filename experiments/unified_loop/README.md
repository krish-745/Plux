# Unified learning loop

This standalone research prototype combines Integration's prerequisite and D017 proof rules with Prototype 2's adaptive IRT question choice and FSRS skill memory. The interface takes a skill graph, a trusted question bank, and graded answer events. It owns the study loop from course entry through later review. It uses in-memory state and leaves both existing engines, the question bank, and the app wiring untouched.

## How it works

1. **Enter a course.** `enter` stores course and topic self-reports. An advanced self-report can start the diagnostic at a higher difficulty. It gives no proof credit. An explicitly completed prerequisite can trigger an Integration prerequisite check.
2. **Choose a skill and a question.** `recommend` puts due checks first, respects Integration's prerequisite holds, and gives unstarted foundations a turn before dependent skills. It accepts the remaining seconds and the IDs offered or reviewed in the current session. Practice, prerequisite checks and follow-ups use unseen questions only. `needs_fresh_practice` identifies eligible, unproven skills whose bank cannot supply another new question. The caller can use that to offer instruction or flag a bank gap. Scheduled reviews prefer fresh questions and can use a less recent item if the skill's bank is exhausted. For practice it aims at a 75% estimated success chance. For review it aims at 85%. Among questions within five percentage points of the closest match it prefers the quicker one. [Time and exposure in adaptive testing, Journal of Educational Measurement, 2026](https://doi.org/10.1111/jedm.70045)
3. **Record the outcome.** `record` stores one opportunity and its timed submissions, hints, reveal, and close reason. Replaying the same opportunity returns the original observation. Prototype 2 gives smaller ability updates to assisted answers and retries, with a further discount for choice-question retries. Revealed answers give zero credit. Clean first attempts update D017, which owns the badge. D017 requires distinct passes and a high enough Elo score. An unaided repeat can still update Elo, but the same item cannot add another distinct pass.
4. **Review and replan.** The fixed ladder supplies dates until a skill has two independently observed FSRS updates on different UTC days. FSRS then supplies subsequent review dates. An assisted success can schedule an earlier independent follow-up. It cannot extend the longer review date. A later recommendation uses the newly recorded evidence and review dates.

The service calling the loop supplies the grader, trusted bank IDs, study windows, notebook exclusions, and the record of completed skills. The simulation uses the reviewed fixture's keyed practice items. The prototype does not include term registration, lesson generation, or persistence across process restarts.

## Run it

From the repository root using the project's Python environment on Linux:

```bash
.venv/bin/python -m pytest -q experiments/unified_loop/test_pipeline.py
.venv/bin/python -m experiments.unified_loop.simulate --limit 6 --workers 4 --out /tmp/unified-smoke.json
.venv/bin/python -m experiments.unified_loop.simulate --workers 12 --out experiments/unified_loop/results_fresh_practice.json
```

The runner reads the frozen 4× learner release, uses the same study windows and reserved assessments in all arms, and gets time estimates from the development traces. It extracts the original Integration comparison's pinned Git revision into a temporary directory. No branch checkout is required. The two unified variants share the same loop and differ in whether FSRS supplies review dates. The original arms keep their own pickers and review rules. Hybrid predictions never see the reserved answers or simulator skill truth during study.

`results_fresh_practice.json` reports held-out scores, time, difficulty and format mix, exact-ID repeats, first-proof counts, and paired assessment differences with 95% intervals resampled by learner. A first proof is counted as false when the simulator's estimated unaided success chance on a reference skill question was below 80% immediately before the award. The false-proof percentage is among awarded first proofs.

## Fresh practice results on 320 simulated learners

The same 384 cases used 17.8 question shows per active L3 skill, down from 39.9. Practice and assisted follow-ups recorded zero exact-ID repeats, and scheduled reviews recorded two. Average study time per case fell from 1,281 to 692 minutes, and final held-out accuracy fell from 64.62% to 56.72% of assigned questions. The simulator supplies no remedial lesson when a skill runs out of fresh questions.

The proof rule awarded six first badges, four genuine and two false. The genuine ones averaged 17.25 question shows. This is too small a badge sample to estimate a reliable false-proof rate. The existing units also verify that an all-correct learner can prove a skill within its 18-item bank and still receive a fresh review question.

A separate trial used the confidence-based proof rule from lab revision `6dedac678` at the planned 90% confidence and 0.75 lower bound. With the same fresh-question policy it averaged 11.7 question shows to genuine first proof but awarded 272 false badges out of 642. The unified loop retains D017.

The simulator models starting knowledge, learner-specific rates, prerequisites, question difficulty, feedback and forgetting. It has no input for the breadth of an L3 micro-skill or its expected teaching time. The run can show the effect of exhausting the bank. It cannot establish how many questions a real learner needs to master an individual L3 skill.

## Original comparison before limiting practice to fresh questions

The evaluation replayed 384 cases across eight courses and 160 L3 skills. Exam scores count correct answers out of all assigned questions.

| Approach | Final | Delayed | False Proven | Genuine proofs | Study minutes per case | Questions per active L3 | Exact repeats per active L3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unified with FSRS | 64.62% | 62.30% | 28.01% | 1,820 | 1,281 | 39.9 | 22.1 |
| Unified with ladder | 64.26% | 62.39% | 29.61% | 1,662 | 1,290 | 40.1 | 22.3 |
| Prototype 2 IRT + FSRS | 62.66% | 61.22% | 50.57% | 2,653 | 1,241 | 32.3 | 14.7 |
| Integration + ladder | 60.90% | 60.80% | 48.18% | 7,009 | 893 | 35.5 | 26.6 |

The unified loop scored higher on the final and delayed assessments than either original arm. It issued fewer false badges and fewer genuine badges. It took about 54 question presentations per genuine first proof, compared with 39 for Prototype 2 and 34 for Integration. Everyone received the same available windows. Actual study time varied, so the scores do not establish which approach teaches more per minute.

Changing only the unified scheduler to the fixed ladder gave a final score within 0.36 percentage points and a delayed score within 0.09 percentage points. Both paired intervals included zero. The main comparison therefore does not establish an assessment advantage for FSRS itself. The unified loop's false-proof rate is still above the team's 5% target.
