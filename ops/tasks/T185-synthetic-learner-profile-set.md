---
id: T185
type: task
owner: product-lead
status: doing
stream: 1
approver: tech-pm
links: [T142, T143]
assigned_by: product-lead
updated: 2026-12-03
---
# T185: Publish the synthetic learner profile set

**Built (3 Dec):** pushed on `wbs/5.35-t185-cohort-loader` b23986c5. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** PS §4 asks for 50–100+ varied synthetic profiles covering Appendix A, survey personas and edge cases. The base has about 600 eval fixture files (Merge-1), but they're eval inputs, not a judge-facing set with a coverage receipt.

**Do:**
1. Codex lanes pick or generate the set from `evals/students` (132 development fixtures) and the PS appendix: varied programmes, goals, constraints, paces and edge cases. Never touch the sealed held-out set.
2. Write a coverage receipt: each Appendix A case, persona and edge case maps to named profiles.
3. Synthetic only. No real student records, names or grades (CLAUDE.md, `docs/anonymity.md`).

**Done when:**
- 50–100+ profiles with a coverage receipt; every Appendix A case is covered; a scan finds no real record.
- The app's seed loader reads `evals/students/cohort150/` (today it reads only the v1 folders), so 120 profiles load on a fresh start, and a test shows the app can't read the held-out 30 (R-006). The tech lead reviews the loader change.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Added 2 Dec (product lead, PRD `10b`):** the coverage receipt crosses every declared persona and goal with beginner, intermediate and strong incoming levels, plus thin goals inside a known programme and negative controls (R-386).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.17-profile-set`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**4 Dec integration finding (tech lead's integrator lane): `wbs/5.35-t185-cohort-loader` does not merge onto the base; 5 files conflict, and it needs the owner to rebase and the tech lead to pick one refusal contract.**
- **Cause:** the branch carries the whole T131 "one blocked shape" rework (`outcomes.planning_answer`, `engine._refused`, `levers_router.refusal_response` and `_preview`, `onboarding` through `w.buddy.prepare_profile`). The base has since taken its own refusal handling (`wbs/6.37-fix-infeasible-limit`: `infeasible_words`, a first-plan refusal re-raised for `change_goal`, 422 and 503 `missing_source` replies, and the cut-over). Both change the same code, in different ways.
- **Conflicts:** `prototype/api/engine.py` (the refusal block in `World.change`, around the `set_hours` and `except` lines: the branch returns `self._refused(planning_answer(e))`, the base returns `infeasible_words(e)`); `prototype/api/engine2/levers_router.py` (about lines 26 and 172: the base keeps `minor` in `KINDS` and returns 503 `missing_source` for credits and minor, the branch drops `minor` and replaces the copy-student lever flow with `_preview`); `prototype/api/onboarding.py` (about line 853: the base calls `_replan_macro` and raises 422 with `nearest_headroom(w, sid, body)`, the branch calls `prepare_profile` and `nearest_headroom(w, p, states)`, a different signature); `prototype/api/tools.py` (imports only); `prototype/api/tests/test_adobe_cases.py` (three hunks, both sides edited the same tests).
- **What the owner should do:** rebase `wbs/5.35-t185-cohort-loader` on `origin/wbs/6.4-unified-backend`. The tech lead picks the contract first: structured blocked answers (the branch) or the base's text and status codes, because the web app and Plux read it. Cheaper alternative: split the loader off. Commits `c3250110` (load visible cohort150 profiles) and `b23986c5` (plan profiles without published goals) do not need the refusal rework and could go onto the base alone.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
