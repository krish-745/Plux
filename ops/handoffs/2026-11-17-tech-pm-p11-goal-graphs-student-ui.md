# Prototype 1.1: goal graphs in the planner, a friendlier student app (tech-pm, 17 Nov)

## What changed (on `wbs/2.5-prototype-1-1`)
- **Founder and design goals are planned now.** Their graphs (69 and 71 skills, 288 and 156 links) reach the planner as *outside steps*: up to 5 a week, each with its links and a tick (`prototype/api/goal_graphs.py`). A ticked step is "you said so", kept in `p1_outside` and never in the engine's beliefs. Pick-n groups keep only the heaviest members.
- **Software and AI outside steps show up too.** The engine already built them but no route sent them.
- **Student screens:**
  - Home: a readiness ring, points and a calm streak, and outside steps.
  - Practice: a finish banner showing points earned.
  - Plan: a Path tab (the default) with "you are here".
  - You: a proof heatmap.
- **Points and streak** are worked out from the answer record, never stored (`prototype/api/progress.py`). A question pays once, a hint halves it, a shown answer earns nothing, and one rest day a week keeps the run.

## Checks
- 242 tests pass (`prototype/api/tests`, kg parity, professor gold). A guilt-word test runs on served change cards.
- **Cost and speed FAILS.** Submit p95 is 456 ms against the 400 ms bar. The commit before this work scores 436 ms on the same machine today, so it's machine noise or an older regression, not this change. The median is 113 ms. Needs a rerun on a quiet machine.

## Not done, needs a call
1. **Mechanical students** are still planned on the CS graph. The ME graph builds cleanly (1,431 topics, 51 MB, 3 s), but the planner needs one world per programme, about 33 `world()` call sites. The tech lead decides. Mechanical external data: `kg/me/goals.json` is empty on every branch.
2. **Students outside CS and ME** (Civil, Economics, Physics) and seed N02 get no checked topics. N02 had none before this change either.
3. **The outside-step check (OUT-04):** these skills have no questions. Use generated questions or the Professor's "what did you learn?". Both leads decide.
4. **A simulated week leaves the streak at 0:** its answers land on 2 days. Spread them across the week before the demo.
5. **Not built:** the one-question-per-screen practice flow, Coming up, the weekly report, belief sources and the exam-day freeze (no calendar data).
6. **New student copy** needs the product lead's yes and a /humanizer pass.
7. **Screens not checked:** 390 px and light mode.

Feeds: product (screens, copy, OUT-04), tech lead (Mechanical world, p95 bar).
