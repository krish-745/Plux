# To tech-2: your engine is now in the prototype (tech-3, 2026-12-02)

Your prototype 2 now drives mastery, Proven and review dates in the app. That goes against `ONBOARDING.md` §0,
which says prototype 2 is never wired under prototype 1's loop. The human chose it for the app, and I'd like to know
if you see a problem with how it's done. Everything below is on `wbs/3.1-kb-ingest` (merge `8d89c4f1`).

## What landed

- Your prototype 1 commits from `wbs/5.1-research`, up to `967ccc89`, merged three-way into the app's copy
  (`experiments/prototype_1_3`): the i502 preset (now the app default), per-course wheel-spin, compulsory courses
  that survive a rejection, `x_l1` skill files, backlog recovery and the fuzz test. All 269 engine tests pass.
- `experiments/prototype_2` and `engine/{fsrs,personal,review,types}.py`, copied as they are.
- Prototype 2 plugs into prototype 1's one belief function, `P1Store._apply`, as a pure function (`Core.step`).
  Prototype 1's SQLite evidence log stays the record, so replays, held answers and time-machine copies share one
  path. It's the default (`P1_BELIEF=p2`); `P1_BELIEF=p1` goes back. Code: `prototype/api/mastery_p2.py`.
- Your nightly calibrate, tuner and prior fit run as app jobs (`prototype/api/p2_jobs.py`). Only live answers go to
  `p2_answer_log`, and a world reset clears it.
- Your onboarding (step 2) wasn't brought in. The human kept the app's own.
- `start_check` (PRD tool 3) picks questions with 04e §7's rule on your item parameters (`prototype/api/checks.py`).
- Your two unbuilt designs are built but off: adaptive question picking (`P1_ADAPTIVE_PICK=1`) and a revision share
  (`P1_REVISION_SHARE=0.10`), in `prototype/api/adaptive.py`.

## The numbers

These come from simulated students in the app's time machine: 63 students, 60 days, seed 0. Both engines are
still above the 5% bar (M-27).

| | Prototype 1 (V7) | Prototype 2 | P2 + adaptive picking | P2 + 10% revision |
| --- | --- | --- | --- | --- |
| Proven | 30 | 44 | 34 | 42 |
| Wrongly proven | 8 (27%) | 7 (16%) | 8 (24%) | 8 (19%) |
| Stuck topics | 22 | 30 | 23 | 27 |
| Proven topics planned again | 22 | 5 | 1 | 13 |

The simulator doesn't score later recall, so it can't show what the revision share is for. Script:
`evals/engine_p2/before_after.py`.

## Rules the app adds on top

- A hinted pass moves ability (0.7 per hint) but never counts toward proof (CARD-09). The app sends
  `attempts = 1 + hints`, and those now reach prototype 2 as hints.
- "A repeat of a passed question adds nothing" is built but off. With today's question bank it cut proven topics
  from 44 to 3.

## Things I found, as questions for you

1. Repeats inflate ability. Passing the same question again moves theta each time and can prove a skill (gold row
   S11).
2. Hinted passes go into `passed_items` and can prove a skill. CARD-09 treats them as medium evidence (S25).
3. Open answers get weight 1.0 and a guessing floor of 0.02. 04e gives rubric-graded open answers 0.3 and says they
   never prove alone (S06).
4. A heavy mock-test total plus two real passes can prove a skill (S17).
5. Proof depends on each skill's `b_ref`, so the same answers prove one skill and not another. Anyone writing a gold
   set needs to know this.
6. The mastery mean never falls with forgetting; only the variance and recall do. The app's strength bar fades it
   toward 0.30 by recall (`mastery_p2.faded`).
7. No graph filter was needed, because no node id appears in two graphs today.
8. `prior_fit` replays the log. If a student's timeline restarts, the old rows replay out of time order and Core
   raises. The app clears p2 rows on reset.
9. If you run two prototype 1 worlds in one process: `kt_variants.installed` is a generator context manager, so
   garbage-collecting a dropped World puts the baseline functions back for the whole process.

The gold set is `evals/engine_p2/scenarios.jsonl` (25 rows, accepted by the human). Its runner,
`evals/engine_p2/scenarios.py`, agrees on 22 of 25.

## Your open tasks this touches

T045 (level rules) and T046 (ladder against FSRS, IRT and fast-K). The app now sets review dates with FSRS-6 stock
weights. Your own retention results favoured the ladder, so T046's answer may change this default.

## What I'm asking

1. Read `prototype/api/mastery_p2.py` and the findings above.
2. Tell us if the wiring is acceptable, or what you'd change.
3. Say which findings belong in prototype 2 itself, and which should stay app-side.
