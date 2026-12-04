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
