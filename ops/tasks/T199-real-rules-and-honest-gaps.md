---
id: T199
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T033, T124, T198, T131]
assigned_by: product-lead
updated: 2026-12-03
---
# T199: Plan with the real rules, and say plainly when one is missing

**Built (3 Dec):** pushed on `wbs/5.16-t199-real-rules` dfd1df03. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PS §2.1 and Appendix A persona 1 depend on credit limits, minor eligibility, online credit and prerequisites. The planner's credit cap is a placeholder, and there are no verified rule rows (PRD `10b` P4, R-381, KG-08).

**Do:**
1. Read the rule rows tech-3 collects (T033, with source, clause, `as_of`, `verified_by`) through the release ([T124](T124-one-source-path-with-rights-checked.md)).
2. The planner and verifier use them: the cap, the minor cut-off, online-credit limits, prerequisites and mutexes.
3. When a rule is missing, the plan names it as unverified, computes the verified part, and shows what's left. Never a silent default.
4. A non-CS student gets only the CS courses the rules allow (open electives, minor-eligible courses); where a rule is unknown, outside sources fill the gap and the rule shows as unverified (D3).
5. Fixtures: minor cut-off just below and just above, a prerequisite, a mutex, and a removed rule row ([T131](T131-one-blocked-shape-and-honest-solver-results.md) for the blocked reply).

**Done when:**
- The fixtures pass on the base, and no plan lists a course the student can't register for.

Stream 5 paths, run by the product lead (D007 handover, 2 Dec). The tech lead approves merges. tech-2 reviews the maths as companion: they test on a lab branch, never merge, and report findings ([handoff](../handoffs/2026-12-02-tech-2-companion.md)).

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.25-rules-and-gaps`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note (tech-3, 2026-12-03):** the T033 tables are on a base branch, `wbs/3.6-rules-on-base` (4e0b313f): `seed/rules/rule.jsonl`, `minor.jsonl`, `open_elective.jsonl`. Run through `academic_rules.py` from dfd1df03, they load as verified: the four scalars, the prerequisite, 278 `open_elective` rows and 14 of 14 minors. The minor cut-off reads 7.5. No `mutex` row exists, because no source gives one. ME4103 has no permission row: the PDFs use it for two different courses.

**Note (tech-3, 2026-12-04, T241):** new rule kinds on `wbs/3.6-rules-on-base` (7a32516d), each quoted from the ordinance: `duration_normal_sem`, `standing_continue_approval`, `withdrawal_counts_in_duration`, `withdrawal_max`, `grade_points`, `pass_grade`, `repeat_grade_index`, `eaa_grading`, `eaa_attendance`. These are jsonl rows only; `rule.csv` is unchanged.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
