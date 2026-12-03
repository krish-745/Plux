# The flexible proof rule, on simulated students (lab, 3 Dec)

**Short answer:** the flexible rule works the way we wanted. Steady students prove sooner and erratic ones later. But on this simulator it doesn't beat d017 on both counts at once. If it's tight enough to keep wrong Proven near zero, it proves fewer topics than d017. If it's loose enough to prove more, it marks 3% to 7% of topics Proven too early. d017 stays live. These are simulated students. None of this is real learning.

## The rule (`proof_rule: "confident_elo"`, preset `confident`)

- The score keeps a second number: how unsure we are about it. A normal belief over the logit score, updated with one Bayesian step per answer (the Laplace step, which is Glicko without its g factor).
- The uncertainty shrinks with each answer and grows back a little each day a topic isn't practised.
- **Proven** needs all three:
  - right answers on 2 different questions;
  - the latest answer isn't a miss;
  - the *lower edge* of the band around P(right) reaches the bar.
- **Why this one:** it's one extra number per topic and a few lines of maths. It needs no fitting and drops straight into the engine.
- **Swept:** a band of 80% or 90%, and a bar of 0.75, 0.80 or 0.85.

## The setup

- **Topics:** 2,000 per student type, over 5 seeds. Seed 99 is held out and wasn't run.
- **Answer rule:** sim-1's.
  - **consistent:** sim-1 as written.
  - **erratic:** same average, but answers are much less tied to what the student knows.
  - **guesser:** lucky right answers are common.
- **During the run:** up to 30 checks per topic, with learning, and 15% of answers given after a hint.
- **Bank:** "real" follows D019's count of how many topics have questions: 61% have none and only 27% have two or more. "full" gives every topic 10 questions.
- **Paired:** every rule sees the same answers.

## The numbers (real bank, consistent students; `results.json` has every cell)

| Rule | Proven | Wrong Proven (true mastery under 0.8) | Checks to proof (median) | Already-known topics proven | Checks for those (median) |
| --- | --- | --- | --- | --- | --- |
| d017, live (bar + Elo 0.85) | 1,362 | 0 | 25 | 254 of 341 | 23 |
| d019 (fast K) | 1,613 | 17 (1.1%) | 17 | 308 of 341 | 13 |
| flexible, 80% band, bar 0.75 | 1,622 | 54 (3.3%) | 16 | 320 of 341 | 12 |
| flexible, 90% band, bar 0.75 | 1,000 | 1 (0.1%) | 20 | 246 of 341 | 18 |
| flexible, 80% band, bar 0.80 | 871 | 1 (0.1%) | 19 | 226 of 341 | 18 |
| flexible, 90% band, bar 0.80 | 297 | 0 | 24 | 94 of 341 | 24 |

- **Blocked by the bank:** 73% of topics in the real bank (under 2 questions) can never be proven under any of these rules.
- **Erratic students:** every rule proves far fewer of their topics, d017 included. Under d017 it's 324, against 1,362 for consistent students. Under the flexible rule at 80%/0.75, erratic students get 6.2% wrong Proven, against 3.3% for consistent ones.
- No rule ever marked a topic Proven when true mastery was under 0.6, except 1 to 9 cases in the loosest flexible setting.

## What it means

1. **There's no free win on this simulator.** The flexible rule traces the same trade-off as d017 and d019: more topics proven comes with more wrong Proven.
2. **Why the flexible rule is slow for strong students:** each answer tells us less when the student is almost always right. The information is p(1-p), which is small when p is high. So the band narrows slowly for exactly the students we want to prove quickly.
3. **d017's zero is partly the simulator.** d017 needs about 24 answers. In sim-1 every answer teaches the student something, so by answer 24 almost every topic's true mastery is above 0.8 whatever the rule thinks. A simulator where students learn less per answer would test it harder.

## Recommendation

- **Keep d017 live.**
- **If we want faster proof for students who already know a topic:** the flexible rule at 90%/0.75 is the cleanest middle. It has almost no wrong Proven (0.1%) and needs about 4 fewer checks for topics already known (18 against 23). The cost is about 25% fewer topics proven overall.
- **What would change the picture more than the rule:** starting the score from a course grade instead of from 0.5, so strong students begin near the bar; and more questions per topic.

To run it: `python -m experiments.prototype_1_3.flexible_proof --seeds 0,1,2,3,4 --topics 2000`
