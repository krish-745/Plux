---
date: 2026-11-13
handle: tech-pm
stream: 2
branch: wbs/2.2-harness
task: T005
feeds: [1, 3, 4, 5, 6]
---
# Handoff: T005 closed, 6.4 reviewed, CSE quality report

## What changed
- **T005 done.**
  - The first CSE quality report is `ops/insights/I-404-cse-data-quality.md`.
  - Rerun it with `python evals/kb_quality.py`.
  - Leftovers moved to T012 (gold sets, open) and T013 (trail findings, blocked on Entire access).
- **students.md 6.4 reviewed.** The reply and a correction are under T005.
  - Fixtures now match the 6.4 rows:
    - N02 has a CGPA floor of 8, and his answer key names founder his best journey.
    - N03 has three journeys on trial and 3 open-elective slots.
  - `check.py` guards each of those.
  - The product lead is asked for three things: new wording on two rows (the sprint and the elective swap are *proposed*), and CS1201 added to Riya's "Has done".
  - T009 got a note: the catalogue has no open electives, including design-thinking.
- **Professor turn §11:** proposed defaults for questions 1–9 are on `wbs/2.3-architecture-v1`. Only Q10 (Board answers checked in the browser) is escalated, under T008 and in `ops/status.md`.
- **`wbs/2.2-harness` rebuilt without the UI prototype merge.** Another session had merged it in at 15:41. Your work is unchanged. The old tip is kept locally as `backup/2.2-before-unmerge`.
- **Small fixes on main:**
  - `scripts/decisions-index.sh` reads UTF-8 on Windows.
  - `docs/architecture/*` is owned by stream 2.
  - Branch-only paths are unquoted so the context-budget check passes.
- `wbs/2.2` now holds all of `wbs/2.1`, merged with the engine's card ids.

## Half-done
- Three evals not filed as tasks yet:
  - the Board-answer leak test, which can start now (suggested target 17 Nov)
  - the injection-guard test set (23 Nov)
  - latency over 30 turns, blocked until the Professor runs
- The 6.4 answers from the product lead.

## Next
1. File the three evals above as tasks.
2. T012: ask tech-3 for a yes on moving the gold sets.
3. Merge `wbs/2.2` to main, and close `wbs/2.1` without merging it (it still has the old card ids).
4. Decide about `ops/insights/2026-11-12-synthetic-profiles-plan.md`: it's on 2.2 but not on main.

## Feeds
- **Stream 3:** I-404 lists the first gaps to fill (OS, Networks, DB notes, then Machine Learning, then open electives), plus the T009 note.
- **Stream 4:** 77 Software and 135 AI goal skills sit outside the CSE graph, and 60 questions match no skill.
- **Stream 5:** `plan()` shouldn't recommend courses with no material.
- **Stream 6:** the Q10 escalation, and a local classifier for the guard (Q7 default).
- **Stream 1:** the 6.4 wording, and no Founder or Designer goal in the catalogue.
