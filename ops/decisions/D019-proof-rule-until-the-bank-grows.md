---
id: D019
type: decision
owner: tech-2
status: proposed
stream: 5
feeds: [4, 2, 1]
links: [D017, I-502, T020, T022]
updated: 2026-11-15
---
# D019 (proposed): which proof rule runs while most topics have no questions

**For:** the tech lead and tech-pm (tech-pm owns D017). **Not decided.** Until someone says yes, D017's rule stays as written.

## The question
D017 picked the "bar + Elo" rule for when a topic counts as Proven: two passes on different questions, the latest answer not a miss, and an Elo estimate of at least 0.85. I-502 #2 (T020 tier 1+2, e12) says to keep the older V7 gate for now and not switch yet. Which one should the build use until the question bank grows?

## What the data says
Source: e12, 3 seeds, two closed-loop runs and two open-loop runs (`experiments/t020/out/e12/` on `wbs/5.2-t020-tier12`). "False proven" means the student's true mastery was below 0.8 when the topic was marked Proven.

| Rule | Topics proven | False proven (below 0.8) | Checks to prove one |
| --- | --- | --- | --- |
| V7 gate | 140 to 207 | 19 to 33 | 2.7 |
| Bar + Elo (steady K, what `d017` runs) | 19 to 47 | 0 | 16.5 to 17.1 |
| Bar + Elo, fast K (arm c) | 43 to 98 | 0 to 5 | 8.8 to 10.4 |

The bank is the limit. Of the topics a goal needs, 61% (SDE) and 64% (AI) have no quick question, and only 27% (SDE) and 25% (AI) have the two different questions bar + Elo asks for (from the real graph, 15 Nov). The rest can never be Proven under bar + Elo, however well the student does. e12 blocked 90 topics this way in one run.

## Options
1. **Keep D017's bar + Elo.** Few false Proven, but most known topics never show Proven. The plan then keeps asking for checks and lessons on things the student knows. Cost: the demo looks slow and the student sees almost nothing proven (T022 saw 1 of 138 assessed topics in 4 weeks).
2. **Fall back to the V7 gate until the bank grows** (what I-502 says). Proves 4 to 9 times more topics than plain bar + Elo. Cost: 19 to 33 topics per run marked Proven that the student does not know. Every one of those is a "you've got this" that is wrong.
3. **Bar + Elo with fast K (arm c).** In the middle: about 2 to 3 times the proofs of plain bar + Elo, half the checks per proof, near-zero false Proven, and the best error (MAE 0.11 to 0.15). Still blocked on topics with fewer than 2 questions. Measured by tech-pm in a simulation only.

## Recommendation (tech-2, medium confidence)
Option 3 for the build, with the bank work (I-502 #1, three questions per goal topic) as the real fix. It keeps the honesty D017 bought and recovers part of what option 1 loses. If the leads want the demo to show many Proven topics before the bank grows, option 2 is the fallback, and the screen should then say "checked once" and not "proven". Option 2 trades correctness for volume, and a judge who reads the Mastery rubric line will see that.

Switch back to plain bar + Elo when at least 60% of the demo goals' topics have 3 or more quick questions. Re-run e12 first.

## What this costs to build
Nothing for options 1 and 2: `proof_rule` already takes `baseline` (V7) or `bar_elo`. Option 3 needs the fast-K Elo from `experiments/t020` ported into `kt_engine.py` behind a new `proof_rule` value (about half a day with tests). None of the options touches `d017`.

## Limits
- All of this is simulated students. None of it is real learning.
- e12's closed loop is one seed.
- The V7 numbers use the harness's own V7; the prototype's V7 differs in small ways (`kt_engine._gates`).
- Question counts are from the CSE graph at the 15 Nov commit. Only SDE and AI have topic maps.

## To decide
- Which option runs in the build and demo (leads).
- Whether the screen may say "Proven" under option 2 (product lead).
