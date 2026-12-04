---
id: T217
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T214, T216, T218, SCO-17, PER-07, KG-02, 03g]
assigned_by: product-lead
updated: 2026-12-03
---
# T217: Quant goal graph complete and its items served

Run by: ext_orch

**Why:** `goal_quant` (`kg/cs/goals.json:2414`) has 240 skills against the PRD's ~300 (03g:72) and lacks the new nodes the PRD names (estimation, market making, options basics). The ~560 Quant family items (probability 150, statistics 90, mental maths 120, sequences 60, estimation 40, options/Kelly 104, proof 30, plus quant_numeric 1-3) don't appear in the CS graph's served question data; they may reach students only through the mock (gap report 2026-12-03, gap 5). The product lead has decided Quant is in scope.

**Do:** add the missing seed skills and the PRD's new nodes under D016; make sure every Quant family is in the served release through G1 and the quarantine gate, each item with skill ids and an answer key; links via T216.

**Check first:** a test that `goal_quant` has the 03g:72 skill set, every Quant family item is in the active release with a key and skill ids, and KG-02's Quant readiness row reads green.

**Done when:** the test passes and the Quant journey's graph and bank steps in `evals/students/cards_deep_goals.yaml` pass.

**Built (3 Dec, ext_orch):** Quant goal skills are connected and exact numeric keys served; 6 grading tests pass. The v56 recut over c96b348a's v55, and the live v46 → v56 upgrade that inserts the 3,349 restored CS IDs, wait on the DB. Branch `wbs/4.14-ext-combined` (9faf86ee) holds it, with question files identical to 5.27 `c96b348a`. DB checks pending: `/tmp/funda-orch-pl/DB-CHECKS-PENDING.txt`.

**Note (tech-3, 4 Dec, from the KB audit):** three Quant gaps are still open. (1) `goal_quant` takes skills only from the CS (176) and common (64) graphs, and none from Econ, but Econ holds HSX61 Corporate Finance and HSX72 Financial Markets and Derivatives (both with 0 keyed questions, so see T240). (2) There's no node for option pricing beyond payoffs, the Greeks, stochastic calculus, portfolio theory or CAPM, or time series beyond ACF and PACF. The 6.17 branch has 20 stochastic-process, 12 finance time-series and 1 portfolio source staged in `kg/common/ext` and `kg/econ/ext`. (3) 63 of 240 Quant skills still have no outside material (your 3 Dec list).

**4 Dec integration finding (tech lead's integrator lane): two tests fail on the base because commit `3a8b83c2` ("Build release-backed goal mocks and level receipts") deleted the mock forms they load.** The commit removed `bank/mocks/out/quant_form_1.json`, `quant_form_2.json`, `quant_form_3.json` and `gate_form_1.json`, `gate_form_2.json`, `gate_form_3.json`, but `prototype/api/tests/test_quant_mock.py` and `prototype/api/tests/test_learner_runtime.py` still read `quant_form_N.json`, so both fail with a missing file. Restoring the six files from `3a8b83c2^` makes the tests pass (6 passed, `reports/FINISH.md`), which confirms the files are the only gap.
- **What the owner should change:** either rebuild the forms from the release with the new release-backed mock builder, or point the two tests at the new release-backed mocks. Don't restore the old files: they predate the release and would hide that the tests no longer check what is served.

**Note 2026-12-04 (tech lead):** the three quant mock forms (`bank/mocks/out/quant_form_1.json` to `quant_form_3.json`) were restored on the base as a stopgap (d75190d9, base bdc7dc3d), so `test_quant_mock` and `test_learner_runtime` can load them. The follow-up above still stands: build the forms from the release with the release-backed `build_form`, then drop the restored files.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
