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

**4 Dec integration finding (tech lead's integrator lane): the engine cannot prove a skill in the 14-day twin run, so the test as written can't pass.** Not a bug in the branch: `wbs/2.21-t204-d1-twins` (its one-line reset) is correct and merges clean, but changes nothing, so it was not queued.
- **What fails:** `prototype/api/tests/test_d1_time.py::test_strong_beats_struggling` (line ~67): `assert s["diff"]["proven_after"] > k["diff"]["proven_after"]` is `0 > 0`.
- **Why (measured on the base):** under `bar_elo` a skill is proven only with 3 or more assessments, two different passed items, no consecutive misses and `sigmoid(elo_theta) >= ELO_PROVEN` (0.85): `experiments/prototype_1_3/kt_engine.py:75-80`, `experiments/prototype_1_3/settings.py:63`. In a probe, 40 correct answers on different items gave one skill 8 answers (Elo 1.14, which scores 0.76 and is still under 0.85) and the other skills 2 to 3. Roughly 13 correct answers in a row on one skill are needed. The twins answer 54 (strong, all correct) to 80 (struggling, 66% right) questions spread over about 40 skills, so no skill reaches the bar for either twin.
- **What the owner should change (a test design choice, not a code fix):** assert on a measure that does differ (accuracy already passes, so use mean belief or `newly_proven` over a longer run), or run the twins on a plan narrowed to a few skills so one can be proven, or lower `ELO_PROVEN` for this test only. Leave the engine's bar alone: it is the D017 pick.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Option chosen by tech-pm: compare mean belief at day 14 (engine bar untouched, D017). Test changed on `wbs/2.21-t204-belief-o` (239d90c6), with the reset line from `wbs/2.21-t204-d1-twins`. Test NOT run yet: needs alone x2 and full file x2 on the test DB (`wbs/2.21-t204-belief-o`, 239d90c6). The full-suite run was too slow to wait for.
