---
id: T123
type: task
owner: product-lead
status: doing
stream: 2
approver: tech-pm
replaces: [T035, T037]
links: [T103, T104]
assigned_by: product-lead
updated: 2026-12-04
---
# T123: Data quality hill climb on the release

**Built (3 Dec):** pushed on `wbs/2.11-data-quality-apply` 39270baa, `wbs/2.29-dq-scorecard` 0f9a6e8d. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** Data and KB is 15% of the rubric. The v38 audit has 1 pass, 3 fails, 4 partial and 8 blocked, and zero human labels.

**Do:**
1. Run on the T103/T104 release, not on a branch snapshot.
2. Climb the code checks with Codex lanes:
   - 1,141 PYQs with no exam year
   - 44 objective items with an unverified key
   - 416 key-only structural failures
   - 688 items missing context
   Each fix lands as a proposed repair with a receipt; tech-1 accepts it into the bank.
3. People do the human sample, never agents: G-EDGE needs 50 direct prerequisite edges per programme with 45 sensible (Q-EDGES), and G-TAG needs 18 of 20. The product lead runs it with the team.
4. Report as PRD §6.10 asks: a scorecard, a machine-readable manifest and known issues.

**Done when:**
- The data-quality scorecard and manifest are on the base for the current release.
- Human sample counts and κ are recorded.
- Every repair has a receipt.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.11-data-quality-v38`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T035, T037 (kept for history, marked superseded).

**Note 2026-12-03 (product lead):** the scorecard, manifest and receipts are built for bank v51 and v52 (`wbs/2.29-dq-scorecard` 0f9a6e8d; v52: 1 PASS, 3 FAIL, 4 PARTIAL, 8 BLOCKED). The human sample (G-EDGE, G-TAG) moves to tech-pm under [T196](T196-human-label-sprint.md).

4 Dec health check: the ME case of `test_retrieve` (`test_questions_and_materials_return_real_rows_for_cs_and_me[me]`) returns nothing. The test picks the first ME skill alphabetically, and all its questions are in the serving quarantine (c915a567, needs a figure). The quarantine is intended; the test needs to pick a skill with a question that can be served.

**Note 2026-12-04 (tech lead):** base 72bc3330 merges bank v52/v53 with the T123 repair receipts (`bank/receipts/t123_repairs.jsonl`, checked by `kg/test_t123_repairs`) and a rebuilt release. Still doing: the scorecard and manifest need a rerun on this v53 release, and the human sample is under T196.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
