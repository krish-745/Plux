# I-502: T020 tier 1+2, what the results say we should do

For tech-2 (stream 5). Question: given the tier 1+2 runs, which engine choices should change, and what waits for data? Data and code: `experiments/t020/TIER12-results.md` on `wbs/5.2-t020-tier12` (commit bc8476c). Pure simulation, no LLM. Graph 1d32a5d, harness af107e4.

## In plain words
The question bank holds back proof more than the rules do. Fix the bank first, then tighten the rule. Reviews are cheap in time but too easy to pass. Two numbers (forgetting half-life and the gate) move results a lot, so measure them on real students before trusting any score.

## Recommendations
| # | Do | Why (evidence) | Confidence | Owner |
| --- | --- | --- | --- | --- |
| 1 | Write at least 3 questions per goal topic and record option counts | e12: 56-60% of goal topics have no question; the bar needs 2 different questions, so those topics can never be Proven | High | Stream 4 (tech-1), via the product lead |
| 2 | Keep the V7 gate as the proof rule until #1 lands. Do not switch to bar + Elo yet. Re-run e12 after the bank grows | e12: bar + Elo proves about 22 to 83 topics where V7 proves about 140 to 207, so it misses most of what students know. But V7 has 19 to 33 false "proven" at 0.8; bar + Elo has 0 to 5. Fast-K Elo (T020+) sits between them | Medium. This is a leads' call: it changes D017 | tech-2, then tech lead |
| 3 | Ship the D017 review ladder with one failed review = back to Practising (arm B). No review cap needed | e5: reviews took at most 7.7% of a week. B cut lapsed days from 164 to 61 (A: 85) and cost 8.9 min a week (A: 10.9) | Low to medium. 6 runs per arm, 2 students, B also proves fewer topics (8.2 vs 9.2) | tech-2 |
| 4 | Make review questions harder or a different question from the proof ones | e5: reviews caught only 3 of 21 faded topics (A) and 2 of 14 (B); a faded topic mostly still passes | Medium | tech-2 |
| 5 | Set the check-offer level near 0.6, never 0.9 | e7 side sweep: at 0.9 only about 4% of cards get proven; 0.6 gave the most proven with a low false rate | Medium. Single-card sim-1 | tech-2 |
| 6 | Measure the forgetting half-life and the gate on real pilot answers before the demo. Treat any score as provisional until then | e7: half-life x0.5 or x1.5 changes proven by -3.9 and +5.2 (impact 0.46 to 0.61); gate x1.5 proves nothing; a wrong truth half-life moves results by 0.3 to 0.4 | High that they matter; the right values are unknown | tech-2 with the product lead (pilot) |
| 7 | Leave the struggle trigger settings (T2 streak, T2 p) alone; apply e4's fix instead (count wheel-spin per course) | e7: no effect from either setting. e4: today's T2 gives 18 false alarms per 100 answers | Medium. The simulator answers only 0 or 100, so "no effect" may be a simulator limit | tech-2 |
| 8 | Adopt e6 (re-plan once per session) and e3's rejection of guess-aware scoring | Earlier tier 1+2: same plans with 48x fewer rebuilds; guess-aware scoring went over the checks budget | High | tech-2 |
| 9 | Pass the e8 patch to the tech lead (timeout, code regex, claim check) | e8: explanation checker gaps; patch at `out/e8/stream6-app-llm-timeout.patch` | High | tech-lead |

## Limits
- e7 ran 4 weeks (not 6), 3 students, 3 seeds. e5 ran 2 of 5 students. e12 closed loop is one seed.
- Everything is on simulated students; none of it is real learning.
- Not run: the LLM arms, A4 c/e, R1 e, P-A greedy plan, P-C bandit, A3 d, A6 e, the A1 weight ablation.

## Worst cases
1. e12 arm b: 90 topics blocked because the bank has too few questions, not because the student failed.
2. e7 truth half-life 30 days: false-proven at <0.70 rises from 0.2 to 2.3 per run and real goal topics at 0.70 collapse.
3. e5 arm A: 21 faded topics, 18 of them passed their review.
