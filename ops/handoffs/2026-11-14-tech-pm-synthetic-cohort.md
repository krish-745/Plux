# Handoff: synthetic cohort, layer 4 and v2 design (tech-pm, 2026-11-14)

## What changed

All on `wbs/2.2-harness` (commit 227c5c1), all in `evals/`.

- **Layer 4 is built.** It has 87 student messages with expected parses (24 of them are probes), one event log per student for a semester, and fixtures for the adaptation cases (ADP). `python -m evals` now runs its check. Every check passes.
- **v1 now uses graph aliases.** v1 shipped real course codes. They are now stream 4's aliases (CSX02 and so on), and every profile, message and log was regenerated. No real code-to-alias table is committed.
- **We can now see what the app loads and parses today.**
  - With the app's sample seed, 0 evidence rows load. With harness ids, 1,691 load.
  - The keyword parser gets 42 of 87 exactly right. Rule recall is 0.43.
  - It can't see alias codes, so an unknown `CSX99` passes its guard.
  - Details are in `evals/README.md`, "First parser finding".
- **Cohort v2 is designed.** `evals/cohort/DESIGN.md` is a draft, revised after a Fable review. `pull.py` reads the graphs, the engine and the frontend at pinned commits. `crosswalk.yaml` gives each card one id across the PRD, engine, frontend and graph.

## Answers assumed (say if any is wrong)

- Study hours never become the class-hours cap (the user decided).
- When the main goal is unsupported and the backup is supported, plan for the backup without asking (the user decided).
- The minor cut-off stays at 7.5. No source states it; students.md:27 implies it. Product lead to confirm.
- The grade letter map, the calendar dates and the DE slots are assumed. tech-3 owns them.

## Half-done

- **sim-2-lite isn't built.** This is the most important next step. It covers only the 8 graph-backed cards and must land by the T010 freeze on 17 Nov. If it misses, A1/A3 winners on sim-1 are provisional. `evals/cohort/DESIGN.md`, "Review outcome".
- **Bar vectors aren't built.** They run the same evidence through the engine's `engine/cards.py` and the frontend's `mvp/evidence.ts`, and report where the two disagree.
- **v1 marks four DE courses as core** (CSX31, CSX35, CSX36, CSX46). They were kept so the generator's random draws don't shift. v2 fixes this.
- **The layer-4 correlation is fragile.** The link between accuracy and mastery is 0.52 against a bar of 0.5.

## Do first next time

1. `python evals/cohort/pull.py`, then build sim-2-lite and the bar vectors.
2. Propose a task for them. No current task covers this work.

## Feeds

- **Stream 5 (tech-2):**
  - The parser misses alias codes (`CODE_RE` wants 3 digits).
  - 28 messages put study hours in as a rule.
  - `pull_students.sh` copies `hidden/` into stream 5. Answer keys must not reach the app.
- **Stream 1:**
  - `CalendarStep.tsx` hard-codes `CS310`, a real-shaped code.
  - `evidence.ts` cites D016 and D018, which exist on no branch.
  - The frontend's bar ignores grades and never un-proves a card. The engine does both.
- **Tech lead:**
  - `scripts/overlap-check.sh` fails on other streams' branches (5.1, 6.1 and 7.1 merged each other; 1.1 vs 1.2; 3.1 vs 4.1).
  - `scripts/anonymity-check.sh` fails on old commits with attribution trailers. T003's fresh submission history covers it.

## Notes

- Another session's worktree has `main` checked out, so this handoff was committed from a temporary worktree.
- `evals/students/events/S004.csv` was open in another program during regeneration. `semester.py` now overwrites files in place.

## Addendum (same day)

- **Not built yet:** no v2 cohort data exists. What shipped is layer 4 on v1 (sim-1, synthetic items, one mastery number per card), the alias fix, and the v2 design with `pull.py` and the crosswalk. Until sim-2-lite lands, A1/A3 winners on sim-1 are provisional.
- **The confidence column is wrong outside onboarding.** The event logs put sim-1's 0..1 confidence on every attempt, but the UI asks only in the onboarding check (Sure, Think so or Guessing). The fix is `git stash` on the laptop that wrote this handoff (`ui_confidence` in `semester.py`). Close `S004.csv` in Excel, then `git stash pop`, `python evals/students/semester.py`, `python -m evals`, and commit. It's noted in `evals/students/README.md` known limits (145fdd8).
- **Real codes stay in git history.** Earlier commits on `wbs/2.2-harness` still hold real course codes. T003's fresh submission history must cover `evals/students/` too.
- **Findings are only in this handoff.** The stream 1 and stream 5 findings above weren't posted to those streams' trails.
