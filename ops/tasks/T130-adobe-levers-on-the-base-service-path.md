---
id: T130
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
plan: [B-2c.2]
replaces: [T056, T060, T014]
assigned_by: product-lead
updated: 2026-12-03
---
# T130: Adobe levers on the base's service path, with persisted readback

**Built (3 Dec):** pushed on `wbs/5.14-t130-levers-service-path` 09492d60. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PLAN B-2c.2. The T056 helpers (`app/planner/cases.py`) and the prototype lever router are parallel paths. Neither saves a decision and reads it back on the base.

**Do:**
1. Port the levers for cases 1, 2 and 4–7 onto the base's one write path. A goal change from a tap goes through `_ui_change` (Merge-5: change log, undo, memory "Still true?"); no second writer. Don't mount the SQL helpers behind the prototype-world router.
2. Every edit saves, reads back from storage, and runs `app/validator/check.py` over the edited raw state.
3. Add the nearer-exam sprint lever (old T060). The metamorphic suite reports it as NOT_IMPLEMENTED on 132 fixtures under an overall PASS. R-028 says a weak mock opens a sprint; old T060's 10-day boundary has no source, so the tech lead signs whatever trigger it uses.
4. Case 2's half-credit boundary covers old T014.
5. Donors: `5.5-t043-grade-rules` `195714df` (levers), `app/planner/tests/test_adobe_cases.py`.

**Done when:**
- The eight cases pass the five invariants on the base through [T140](T140-adobe-eight-case-suite-on-the-base.md)'s suite (PLAN B-2c.2).
- A valid goal switch from a tap writes a change-log row, can be undone, and asks the memory confirmation.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.10-adobe-levers-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T056, T060, T014 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
