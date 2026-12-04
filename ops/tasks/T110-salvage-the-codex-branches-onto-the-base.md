---
id: T110
type: task
owner: tech-pm
status: doing
stream: 2
approver: tech-lead
plan: [B-1.10]
links: [T180, T190]
assigned_by: product-lead
updated: 2026-12-04
---
# T110: Settle the Codex work Merge-1 left out

**Why:** Merge-1 took `codex/prd-v2-eval-stack` and every Codex branch it contained. Left out (Merge-7, PLAN B-1.10): `learning-loop` (41 commits, with about 500 unreviewed question drafts), `source-intake` (7), `delivery-tracker` (31) and `team-ops-branch-discovery` (26). Seven branches exist only on the product lead's machine, 1 to 6 commits past the base each, pinned by `archive/codex-*-20261202` tags.

**Do:**
1. For each of the four remote branches, the product lead's Codex lanes write a one-page packet: what's in it, what's already on the base, what to keep, the risk. The tech lead decides each one (B-1.10, a DECISIONS row each).
2. The learning-loop drafts stay out of the bank until people review them (Merge-7). The review itself is data work for the product lead ([T190](T190-review-the-learning-loop-drafts.md)).
3. Local-only work, by path onto team branches from the base:
   - `prd-v2-data-quality` (6): `wbs/4.2-bank-v38-release` ([T104](T104-reconcile-bank-v38-into-the-stream-4-release.md)) and [T123](T123-data-quality-hill-climb.md)
   - `prd-v2-source-intake` (6 local, 7 remote): `wbs/3.7-source-intake-reconcile` ([T124](T124-one-source-path-with-rights-checked.md))
   - `adobe-case-1-restart-test`, `gate-candidate`, `quant-runtime`, `return-checks`, `study-hours` (1 each): port or drop, listed in the packet
4. Before pushing any archive tag, scan everything it reaches for raw source files, exam papers and identifying strings. Then push the tags (with the tech lead's yes) so no work sits on one laptop. Archive refs never go into the submission snapshot. Tech-pm checks each port with `scripts/base-check.sh` and its tests.
5. Record an exact ref and SHA inventory, and reconcile it with `ops/branches.md` before archiving.
6. Then archive the remote `codex/*` refs (tag first, with the tech lead's yes).

**Done when:**
- Each of the four has a DECISIONS row.
- Each kept port is on a team branch from the base and passes `base-check.sh`.
- No `codex/*` ref is left on origin, and `ops/branches.md` shows the new homes.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note 2026-12-03 (tech-pm):** Prep done: inventory, paths-only privacy scan and four draft packets in `ops/audits/2026-12-03-t110-prep/`. Five remote codex tips are already in the base; learning-loop, source-intake, delivery-tracker and team-ops-branch-discovery are outside it. Needs: (1) **tech lead**: the four B-1.10 DECISIONS rows, using the drafts, and a yes before any archive tag push or ref retirement. Also, 6.5-course-change-pipeline has 2 commits not on the base (`a88d6f56`, `9ca0000c`, by git cherry): keep or drop? (2) **product lead**: the seven `archive/codex-*-20261202` tags exist only on your clone. Rerun the scan there (full reachable history) before any push, and check the four drafts your Codex lanes would normally write.

**Note 2026-12-03 (tech-pm), replaces my note above:** the tech lead decided all four overnight (DECISIONS Merge-9, B-1.10 closed). They merge on `wbs/6.4-merge-codex-rest` and land on the base after the merge-gate tests. So no DECISIONS rows are needed. Left for tech-pm: once that branch lands, check it with base-check and the green line, update `ops/branches.md`, then retire the `codex/*` refs with the tech lead's yes. Still needed from the **product lead**: the seven local `archive/codex-*-20261202` tags. Rerun the privacy scan on your clone (full history) before any tag push. The prep audit is `ops/audits/2026-12-03-t110-prep/`.

**Note 2026-12-03 (tech-pm):** Merge-9 has not landed yet: `wbs/6.4-merge-codex-rest` (e8765b9a) has 100 commits not on the base. tech-pm is pre-checking it now (base-check, tests on a real DB, evals, privacy paths); the report will be noted here. **Tech lead**: five `codex/*` refs are already fully in the base (eval-stack, verified-runtime, data-reconcile, programme-goal-matrix, cross-programme-practice). May tech-pm archive-tag and retire them now?

**Note 2026-12-03 (tech-pm):** Pre-check of `wbs/6.4-merge-codex-rest` is in `ops/audits/2026-12-03-t110-prep/precheck.md`: not ready. Needs the base merged in, 2 new test failures fixed, and the author identity on 61 commits dealt with. **Tech lead**: your yes at the 17:00 window, once those are fixed?

**Note 2026-12-03 (tech-pm):** Of the 2 new Merge-9 failures, `test_part4_changes` was real: the source-intake merge (031698ae) brought back the retired `COVERED` in `onboarding.py`. Fixed on `wbs/2.20-merge9-fixes` (one line, test file 18/18; tech lead may take it into the merge branch). `test_d1_time::test_strong_beats_struggling` also fails on the base alone (0 > 0), so it is flaky or order-dependent, not from Merge-9.

**Note 2026-12-03 (tech lead): Merge-9 has landed.** The four codex branches (`codex/prd-v2-source-intake`,
`codex/prd-v2-delivery-tracker`, `codex/team-ops-branch-discovery`, `codex/prd-v2-learning-loop`) are on the base via
`wbs/6.27-land-codex-rest` (merge `ddb91084`, base pushed at `082b1d03`). It had the latest base merged in; the
`COVERED` fix from `wbs/2.20-merge9-fixes` is already in it; learner replays now use PostgreSQL template databases; the
test gate passed. **Don't redo the merge.** Left for tech-pm: base-check and the green line on `082b1d03`, update
`ops/branches.md`, then retire the `codex/*` refs. The 61 commits under a personal author name are removed by the
submission snapshot (T159), not now.

**Note 2026-12-04 (tech-pm), status → doing:** Merge-9 landed and tech-pm fixed its one real failure (`wbs/2.20-merge9-fixes`). **Review asked of the tech lead:** merge that fix and retire the `codex/*` refs.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Left: merge `wbs/2.20-merge9-fixes`, retire the `codex/*` refs, base-check and green line on the base. Waits on: tech lead (merge); green line is T111 (red list running).
