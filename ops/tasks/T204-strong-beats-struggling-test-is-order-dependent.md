---
id: T204
type: task
owner: tech-pm
status: blocked
stream: 2
approver: tech-lead
links: [T110, T188]
assigned_by: tech-pm
updated: 2026-12-03
---
# T204: The strong-beats-struggling test depends on test order

**Why:** `prototype/api/tests/test_d1_time.py::test_strong_beats_struggling` fails when run alone on `origin/wbs/6.4-unified-backend` (strong 0 proven vs struggling 0, so `0 > 0` fails) and passes inside a bigger run. An earlier test leaves data it relies on. Found in the T110 Merge-9 pre-check; not caused by Merge-9. The rubric cares about this check (strong and weak students adapt differently), so it should prove it on its own.

**Do:**
1. Make the test seed its own strong and struggling twins, so it gives the same result alone and in the full suite.
2. If it then fails alone, the engine has a real gap: say so on this ticket.

**Done when:**
- The test passes alone and in the full run, twice each, on the base.

**Owner note (3 Dec):** moved from tech-2, who is not active today, to tech-pm (truth stream: tests and evals, spare capacity). The engine code stays with stream 5; if the fixed test shows a real engine gap, that goes to the tech lead.

**Base:** `origin/wbs/6.4-unified-backend`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18).

**Note 2026-12-03 (tech-pm): BLOCKED, engine gap.** Test now resets to the seeded student itself (`wbs/2.21-t204-d1-twins`), yet alone and in the full file (2 runs each, own DB) strong and struggling twins both end with 0 proven (answers 44 vs 68), so `0 > 0` fails. It only passed before by leftover state from earlier tests. Engine code is stream 5; tech lead to decide: fix the engine or change what the test asserts.

**Correction (tech-pm):** the first run above missed the edit; rerun with the reset in place (`wbs/2.21-t204-d1-twins`, 9f9d9833): alone x2 and whole file x2 on own DB all fail the same way (0 vs 0 proven, 44 vs 68 answers; the other 6 tests pass). Still blocked, engine gap.
