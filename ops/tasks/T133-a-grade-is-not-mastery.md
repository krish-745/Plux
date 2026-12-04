---
id: T133
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
plan: [B-2c.4]
replaces: [T043]
assigned_by: product-lead
updated: 2026-12-03
---
# T133: A course grade is not mastery

**Built (3 Dec):** pushed on `wbs/5.12-t133-grade-not-mastery` b275d219. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PLAN B-2c.4. `app/student_state.py` treats a course grade of 0.7 or more as a mastered skill. A grade must not mint proof.

**Do:**
1. Settle the rule with the tech lead; it becomes a DECISIONS §6 row.
2. Port T043's transcript study rules (`transcript.py`, `transcript_config.py`, `TRANSCRIPT_RULES.md`) from `5.5-t043-grade-rules` onto the base. Its thresholds are code constants, not sourced rules; label them so.

**Done when:**
- The §6 row exists, and a test shows a grade changes study time and priors but never marks a skill proven.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.12-grade-not-mastery`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T043 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
