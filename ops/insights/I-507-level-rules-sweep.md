---
type: insight
date: 2026-12-01
handle: tech-2
feeds: [2, 1, 4]
links: [T045, D019, M-27, MOD-01, MOD-06]
---
# The level rules on simulated students: what holds, and what the bank can't test yet

**Every number here comes from simulated students.** 132 dev profiles, 3 seeds, 8 weeks each, offline, held-out 30 never generated. One simulation per student and seed; every level setting watches the same answers. Code, tests and full tables: branch `wbs/5.3-t045-level-sweep`, `experiments/t045/` (`out/full/table.md`, `results.json`). 116,187 simulated answers, 20 minutes on 8 cores.

## What the sweep supports

- **Intermediate (the proof rule in force, fast-K bar + Elo) holds the bar.** 47 of 1,454 first Proven crossings were false (3.2%, bar 5%, M-27), at 11.5 checks per proof. Requiring 3 distinct passes instead of 2 changes it little (3.1%, 1,250 crossings).
- **Beginner's pass count is a pace choice, not a safety one.** Beginner has no false-rate bar. 1 pass: 12,419 topics reach it at 1.6 checks. 2 passes (what `04e` §5 says): 6,940 at 3.1. 3 passes: 5,672 at 4.7. Keep 2: it is the written rule, and the sweep gives no reason to move it.

## What it cannot settle yet

- **Advanced is not testable on today's bank.** Out of 1,587 topics, 1,323 have fewer than 2 questions in the hard band (current cut-offs 12 to 16); the other cut-offs give 1,279 and 1,363. So most topics would show "not checkable yet" for Advanced. Across all 36 Advanced settings only 5 to 27 crossings occurred, all under the 30 needed to read a rate.
- **The Advanced conflict (`03` §3.2 against `04e` §5).** The direction favours `04e` (two different hard passes, one timed or mixed): 1 false of 8 against 6 of 21 for `03`'s one hard plus one timed, current bands. That is far too few to decide on. Timed passes are also a proxy here (quizzes of 10 or more scheduled minutes); the simulator has no real time limits or rubric scores.
- **Band cut-offs (4–7 / 8–11 / 12–16).** The difficulty bands come from a proxy, not rubric scores. The sweep shows how coverage moves with the cut-offs; it cannot say which cut-off is right.

## Proposal for the leads (product lead, tech lead)

1. Beginner: 2 different passes at easy or above, hints allowed. Measured: pace only.
2. Intermediate: the proof rule in force (D019). Measured: 3.2% false on simulated students.
3. Advanced: adopt `04e` §5's wording as the safer of the two, marked **[untested: too few crossings, bank too thin]**, and fix `03` §3.2 to match. Re-test when the hard band holds 2 or more questions on most deep-goal topics (stream 4's generation work, T048 and the 4.1 families).
4. Band cut-offs: keep, marked **[untested: proxy bands]**, until rubric scores exist.

Neither PRD file has been edited. Settling the conflict is the leads' call (T045 step 1); I have not asked them yet.
