---
id: T107
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
plan: [B-2c.1]
replaces: [T052, T020]
links: [D017, D019]
assigned_by: product-lead
updated: 2026-12-03
---
# T107: Finish engine2 on the base: shadow off, deterministic, in the reset

**Built (3 Dec):** pushed on `wbs/5.15-t107-engine2-finish` fe39e41a. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PLAN B-2c.1. Merge-1 brought engine2, its levers and loop routes onto the base, with shadow off by default (Merge-4, F5). `5.8-engine2-w1` still differs in 6 engine2 files (11 lines added, 31 removed).

**Do:**
1. Read the 6-file diff between the base and `5.8-engine2-w1` (`levers_router.py`, `fit_band.py`, `shadow.py`, `events_v2.py`, `loop_router.py`, the route test). Port what's newer by path; drop what Merge-4 already settled. Keep the live engine `prototype_1_3` (N5) and the live proof rule D017 (F4, Merge-3).
2. Check `ENGINE2_SHADOW` defaults to 0 everywhere. Only the admin lab reads it; no student surface reads `p2_*`.
3. Give [T153](T153-one-reset-covers-everything.md) the list of `p2_*` tables for the one reset, and record receipts with the flag off and on.
4. Don't promote the grade-prior arm: I-506 measured 45.8% false Proven against a 5% bar.
5. Finish the T052 client fields still marked n/a, if time allows.

**Done when:**
- Same input gives the same output on 150 students.
- Nothing on a student surface reads `p2_*`.
- Shadow is off unless the flag is set.
- The tech lead signs the one submit hook.

Stream 5 paths, run by the product lead (tech-2 handed over on 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.9-engine2-on-base`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T052, T020 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
