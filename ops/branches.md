# Branch map

Read this before you branch. It names the one base and every live branch, so nobody builds the same thing twice or builds on a frozen line. `scripts/base-check.sh` reads the `integration_base:` line below.

integration_base: origin/wbs/6.4-unified-backend

- **Base:** `wbs/6.4-unified-backend`, the one backend base (tech lead's N1, recorded in [D021](decisions/D021-one-backend-base.md), confirmed by Merge-1 on 2 Dec). Every lane merges into it at the 12:00, 17:00 and 22:00 IST windows, with the tech lead's yes (E18). The tech lead's register and plan live on that branch: `docs/backend/DECISIONS.md`, `docs/backend/PLAN.md`, and the merge record `docs/backend/merge-audit-codex-2026-12-02.md`.
- **Main** holds PRD v2 (`docs/prd_v2/`), `ops/` and the frontend once it lands. The base merges into main at submission (PLAN B-4.3).
- **Frozen:** `wbs/2.5-prototype-1-1` (prototype 1.1, `38d630cd`). Its work is in 6.4 since Merge-1. Never branch from it: `base-check.sh` fails a branch that carries it without the base, except the allowlisted ones below.
- **Lab branches** `wbs/<stream>.lab-<slug>` are for testing ideas and never merge; `base-check.sh` fails any branch that carries a lab commit. tech-2 works this way ([brief](handoffs/2026-12-02-tech-2-companion.md)).
- **Never** name a branch `codex/...`. Branches are `wbs/<stream>.<package>-<slug>` (D007).

Refresh at every merge window (tech-pm, [T181](tasks/T181-nobody-works-blind.md)): `bash scripts/branch-map.sh` prints each branch's date, ahead/behind main and the base, and the frozen-base flag. Update the tables by hand from its output.

## Live branches by stream (5 Dec, base tip `7622ecb5`)

**Refreshed 5 Dec 2026** (base `7622ecb5`; tips of single-branch rows re-read, "Fold into" calls and the counts in State are from 4 Dec; branches new since 4 Dec are in the last section, not triaged) from `scripts/branch-map.sh --since 2026-11-25` after `git fetch --prune` (tech-pm, [T181](tasks/T181-nobody-works-blind.md)). Next refresh after the 17:00 IST window, only if the base SHA moved. Counts are commits not on 6.4, by ancestry; the last section lists every remote branch.

"Fold into" is where the work lands. Nothing merges whole when the table says "port by path".

| Stream | Branch | Tip | State | Fold into, by ticket |
| --- | --- | --- | --- | --- |
| 6 tech-lead | `wbs/6.4-unified-backend` | `07968aa5` | The base. Merge-1 took `codex/prd-v2-eval-stack` (merge `4acbef08`); the merge gate is open (B-1.6 to B-1.9) | Close the gate ([T101](tasks/T101-merge-prototype-1-1-into-the-base.md)) |
| 6 tech-lead | `wbs/6.4-merge-codex` | `a25d2c3f` | Same commit as 6.4 | Retire the alias ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.6-backend-base` | `a084a0de` | 454 commits behind 6.4; its tip is an ancestor of 6.4 | Retire ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.5-course-change-pipeline` | `9ca0000c` | Three commits on 6.4 (`41af2eca`, `e30f9fc4`, `6959c0a9`); two commits are still not on 6.4, even as patches (`git cherry`: `a88d6f56`, `9ca0000c`); the tech lead decides what to do with them | Retire ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.3-prd-v2-agent-memory` | `67c563f0` | 04i decisions; on 6.4 via B-0.3 | Main, with the PRD catch-up ([T182](tasks/T182-prd-v2-catches-up-with-the-tech-leads-register.md)) |
| 2 tech-pm | `wbs/2.5-prototype-1-1` | `57087021` | Frozen; in 6.4 since Merge-1 | Retire after the merge gate ([T101](tasks/T101-merge-prototype-1-1-into-the-base.md)) |
| 2 tech-pm | `wbs/2.7-t089-agent-suite`, `wbs/2.7-t089-try-skeleton` | `1edb26c1`, `0cfcb06e` | Prototype 1.1 base (allowlisted); 21 commits not on 6.4 | Port the suite by path ([T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md)) |
| 2 tech-pm | `wbs/2.8-t090-judge-compare` | `9754747e` | Prototype 1.1 base (allowlisted); 28 commits not on 6.4 | Port judge and shrinker by path ([T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md)) |
| 3 tech-3 | `wbs/6.4-plux-agent` | `236bb452` | Plux skeleton on the old line (209 conflicts) | Port by path onto 6.4 ([T108](tasks/T108-port-the-plux-skeleton-onto-the-base.md)) |
| 3 tech-3 | `wbs/3.5-plux-evals` | `76e07bef` | Merges clean; seed path broken | [T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md) |
| 3 tech-3 | `wbs/3.1-kb-ingest` (contains `3.1-engine-t2`, which contains `3.1-llm-v2-b`) | `57623385` | Old line, 763 behind 6.4. On 2 Dec: an STT harness and the reflex lane (voice, E14 defers it), and a tool set of 14 typed tools against 04h's 12 | Compare, then pick paths with the tech lead ([T108](tasks/T108-port-the-plux-skeleton-onto-the-base.md)); speech waits for E14 ([T176](tasks/T176-phase-l-voice.md)); the tool change goes to T149 A3 |
| 3 tech-3 | `wbs/3.6-rules-tables` | `9290e5c1` | Rule and minor tables, T033 steps 1–4 and 6 | Onto 6.4 for the Adobe cases ([T033](tasks/T033-minors-rules-online-credit.md), [T121](tasks/T121-data-behind-the-adobe-cases.md)) |
| 3 tech-3 | `wbs/3.4-t041-deep-goal-collect`, `wbs/3.3-source-registry`, `wbs/3.2-site-scraper` | `2fdcbc43`, `661e3ea0`, `cee91fb6` | Specs and tooling | [T124](tasks/T124-one-source-path-with-rights-checked.md) |
| 3 tech-3 | `wbs/3.4-t041-corpus` | `d7f472e0` | Quarantined: sources in Git, rights open | Never merge; [T124](tasks/T124-one-source-path-with-rights-checked.md) |
| 4 tech-1 | `wbs/4.1-knowledge-graphs` | `c5c0ca1a` | Stream 4 trunk (v34 graphs, newest families); 20 commits not on 6.4 (checked 3 Dec). 6.4 now carries Codex's v35 to v37, a separate lineage | One stream 4 release onto 6.4 ([T103](tasks/T103-one-stream-4-release-on-the-base.md)) |
| 4 tech-1 | `wbs/4.1-student-items`, `wbs/4.1-past-papers` | `13435599`, `27da04c8` | Merge clean in rehearsal | Same release; T071 stays off ([T103](tasks/T103-one-stream-4-release-on-the-base.md)) |
| 4 tech-1 | `wbs/4.1-base-reconcile` | `e9a6d702` | Older v33 snapshot; its tip is an ancestor of 6.4 (0 commits not on it) and 6.4 serves `/api/ground`; the R-039 figure filter is on 6.4 too (`a1405718`, `8eb2dd3c`); the rule itself is [T105](tasks/T105-settle-the-figure-rule.md) | Port the router ([T120](tasks/T120-ground-on-the-base.md)); figure rule ([T105](tasks/T105-settle-the-figure-rule.md)) |
| 4 tech-1 | `wbs/4.1-course-skill-mapping` | `5b4fff8e` | Mapper on the old course-change path; 916 behind 6.4 | Port the mapper onto 6.4's pipeline ([T106](tasks/T106-port-the-course-skill-mapper-onto-the-base-pipeline.md)) |
| 5 product-lead | `wbs/5.8-engine2-w1` (contains `5.5-t043-grade-rules`) | `03ab78c5` | Tip is an ancestor of 6.4 (0 commits not on it) since Merge-1, shadow off; 6 engine2 files still differ in content | Finish on the base ([T107](tasks/T107-port-engine2-onto-the-base-in-shadow-off-by-default.md)); levers and transcript rules ([T130](tasks/T130-adobe-levers-on-the-base-service-path.md), [T133](tasks/T133-a-grade-is-not-mastery.md)) |
| 5 tech-2 (companion) | `wbs/5.1-research`, `wbs/5.3-t045-level-sweep`, `wbs/5.3-t046-review-timing` | `6807ddb2`, `2ac2dbd3`, `08c599af` | Experiments and receipts; new on 2 Dec: Prototype 2 semester-planning fixtures | Results by path ([T136](tasks/T136-decision-packet-for-levels-proof-and-review-timing.md)); new tests go on `wbs/5.lab-*` |
| 1 product-lead | local `wbs/1.11-prd-v2-build` | `b07337d0` | `/mvp` frontend on sample data; merges clean | Main, as a product-owned change ([T113](tasks/T113-land-the-frontend-on-main.md)) |
| 1 product-lead | `wbs/1.20-local-main-archive` | `8694b383` | The product lead's old local `main` (30 Nov frontend work, 196 commits never pushed), kept so nothing is lost | Archive only; never merge |
| 1 product-lead | `wbs/1.13-frontend-all` | `d2d5fe77` | Onboarding round three | Fold into 1.11 or retire ([T113](tasks/T113-land-the-frontend-on-main.md)) |
| 1 product-lead | `wbs/1.14-team-realign` | — | This realignment | Main |

## Codex branches

Merge-1 (2 Dec) took `codex/prd-v2-eval-stack` into 6.4, and with it every Codex branch it contained. What's left is settled by [T110](tasks/T110-salvage-the-codex-branches-onto-the-base.md): the tech lead decides each remote branch (B-1.10), and local-only work moves onto team branches. Local tips are pinned as `archive/codex-<name>-20261202` tags on the product lead's machine.

| Branch | Not on 6.4 | What happens |
| --- | --- | --- |
| `codex/prd-v2-eval-stack`, `verified-runtime`, `data-reconcile`, `programme-goal-matrix`, `cross-programme-practice` | 0 | In 6.4. Archive the refs |
| `codex/prd-v2-learning-loop` | 41 | About 500 question drafts stay out until people review them (Merge-7, [T190](tasks/T190-review-the-learning-loop-drafts.md)); the rest waits on a B-1.10 decision |
| `codex/prd-v2-source-intake` | 7 | B-1.10 decision; source work goes to `wbs/3.7-source-intake-reconcile` ([T124](tasks/T124-one-source-path-with-rights-checked.md)) |
| `codex/prd-v2-delivery-tracker`, `codex/team-ops-branch-discovery` | 31, 26 | B-1.10 decision; their tracking is superseded by this ticket set |
| local `codex/prd-v2-data-quality` (`3cf6e9c0`) | 6 | Bank v38: `wbs/4.2-bank-v38-release` ([T104](tasks/T104-reconcile-bank-v38-into-the-stream-4-release.md)) and [T123](tasks/T123-data-quality-hill-climb.md) |
| local `adobe-case-1-restart-test`, `gate-candidate`, `quant-runtime`, `return-checks`, `study-hours` | 1 each | Port or drop, listed in T110's packet |

## Retire after checks

Retire a branch only when its work is on the base (ancestry or a reviewed port), its acceptance items are closed and its owner has moved off it. Rehearsal evidence alone is not enough.

| Branch | Retire when |
| --- | --- |
| `wbs/2.5-prototype-1-1` | The merge gate (B-1.6 to B-1.9) is green |
| `wbs/6.5-course-change-pipeline` | Tech lead confirms reset and replay pass on 6.4 |
| `wbs/6.6-backend-base`, `wbs/6.4-merge-codex` | Every checkout targets 6.4 |
| `wbs/4.1-student-items`, `4.1-knowledge-graphs`, `4.1-past-papers` | The stream 4 release lands on 6.4 with seed parity and retrieval green |
| `wbs/3.5-plux-evals` | The harness runs on 6.4 with the right seed path |
| `shared/anonymity-check-roll-email`, `shared/t003-attribution-off` | Already in 6.4; confirm the check still runs |
| Stale (older than 25 Nov, prototype 1.x line, plus `2.2-cohort-150` from 29 Nov, evals/students only): `2.1`, `2.2-*`, `2.3`, `2.4`, `2.5-find-nodes`, `5.2`, `6.1-*`, `6.2-voice-tts-demo`, `7.1`, `1.1`/`1.2`/`1.3` UI | Owner confirms nothing unported; the 1.x UI branches stay as design references until the frontend freezes |

## Every remote branch (generated 4 Dec, base `9e518116`)

From `git for-each-ref` after `git fetch --prune`. "Not on base" counts commits on the branch that are not ancestors of the base; 0 means merged by ancestry. Regenerate, do not hand-edit.

| Last commit | Branch | Tip | Not on base | Merged |
| --- | --- | --- | --- | --- |
| 2026-12-04 | `wbs/3.6-rules-on-base` | `7a32516d` | 4 | no |
| 2026-12-04 | `main` | `ac7c55ea` | 104 | no |
| 2026-12-04 | `wbs/3.6-rules-tables` | `9290e5c1` | 12 | no |
| 2026-12-04 | `wbs/2.30-label-review` | `06f9a796` | 27 | no |
| 2026-12-04 | `wbs/6.29-habit-rollup` | `d82fbc8e` | 1 | no |
| 2026-12-04 | `wbs/6.4-unified-backend` | `07968aa5` | 0 | yes |
| 2026-12-03 | `wbs/5.1-research` | `3767d182` | 7 | no |
| 2026-12-03 | `wbs/4.1-course-map-on-base` | `bb065b13` | 15 | no |
| 2026-12-03 | `wbs/4.4-graphs-all-goals` | `c94c46db` | 32 | no |
| 2026-12-03 | `wbs/2.31-figure-review` | `67349ea2` | 99 | no |
| 2026-12-03 | `wbs/5.48-t205-transcript-upload` | `75399adc` | 15 | no |
| 2026-12-03 | `wbs/6.17-source-todos-and-tools` | `3b3dcb18` | 559 | no |
| 2026-12-03 | `wbs/5.36-quant-formats` | `cdacc43a` | 562 | no |
| 2026-12-03 | `wbs/2.32-external-coverage-gate` | `7505c228` | 557 | no |
| 2026-12-03 | `wbs/4.2-stream4-release` | `89df060e` | 48 | no |
| 2026-12-03 | `wbs/5.37-answer-keys` | `d6c6b51e` | 479 | no |
| 2026-12-03 | `wbs/5.27-engine-integration` | `2c7e2a47` | 555 | no |
| 2026-12-03 | `wbs/4.16-cited-figures` | `51e42a76` | 548 | no |
| 2026-12-03 | `wbs/4.15-internal-more-data` | `8e7b5aa4` | 550 | no |
| 2026-12-03 | `wbs/4.14-ext-combined` | `9faf86ee` | 546 | no |
| 2026-12-03 | `shared/t-status-3dec` | `af082498` | 87 | no |
| 2026-12-03 | `wbs/4.11-v6-skill-map` | `f025db2c` | 511 | no |
| 2026-12-03 | `wbs/4.13-teaching-links` | `ca541b20` | 508 | no |
| 2026-12-03 | `wbs/4.12-ext-text` | `a8b783e6` | 517 | no |
| 2026-12-03 | `wbs/4.10-quant-serve` | `13833bef` | 508 | no |
| 2026-12-03 | `shared/t210-merge9-notes` | `ae4fc385` | 83 | no |
| 2026-12-03 | `wbs/6.23-show-cards-progress` | `f4f3a935` | 0 | yes |
| 2026-12-03 | `wbs/6.27-land-codex-rest` | `0983493e` | 0 | yes |
| 2026-12-03 | `wbs/7.2-egress-fixes` | `bab69822` | 14 | no |
| 2026-12-03 | `wbs/6.28-effort-low` | `1225b2ee` | 0 | yes |
| 2026-12-03 | `shared/t205-vectors` | `65a97df0` | 70 | no |
| 2026-12-03 | `wbs/4.1-knowledge-graphs` | `c5c0ca1a` | 30 | no |
| 2026-12-03 | `wbs/6.25-architecture-final` | `a91c99e1` | 0 | yes |
| 2026-12-03 | `wbs/6.22-agent-tools-on` | `954e43a8` | 0 | yes |
| 2026-12-03 | `wbs/6.26-vector-gaps` | `8f1bbce7` | 0 | yes |
| 2026-12-03 | `wbs/2.31-readiness-v55` | `c9b08d17` | 3 | no |
| 2026-12-03 | `wbs/4.5-packs-v55` | `d65ed982` | 325 | no |
| 2026-12-03 | `wbs/6.21-roleplay-end-words` | `436da190` | 1 | no |
| 2026-12-03 | `wbs/3.9-voice` | `f59ddc63` | 1 | no |
| 2026-12-03 | `wbs/6.16-t149-architecture` | `ce0aae71` | 1 | no |
| 2026-12-03 | `wbs/4.3-ground-on-base` | `dae99867` | 3 | no |
| 2026-12-03 | `wbs/6.24-base-test-fixes` | `08c5076f` | 0 | yes |
| 2026-12-03 | `wbs/3.6-plux-on-base` | `cbfd215e` | 12 | no |
| 2026-12-03 | `wbs/4.5-bank-v55` | `ad0d660a` | 324 | no |
| 2026-12-03 | `wbs/5.47-canvas-range-grading` | `4110b45b` | 322 | no |
| 2026-12-03 | `wbs/6.17-codex-test-triage` | `b44f1236` | 0 | yes |
| 2026-12-03 | `wbs/5.33-t193-engine-on-bank` | `cfe216df` | 320 | no |
| 2026-12-03 | `wbs/6.20-agent-tools` | `9359ac9f` | 0 | yes |
| 2026-12-03 | `wbs/5.35-t185-cohort-loader` | `b23986c5` | 7 | no |
| 2026-12-03 | `wbs/4.5-bank-v54` | `c8520445` | 315 | no |
| 2026-12-03 | `wbs/2.21-t204-d1-twins` | `9f9d9833` | 1 | no |
| 2026-12-03 | `wbs/4.5-signoff-v51` | `22327f29` | 46 | no |
| 2026-12-03 | `wbs/1.21-t183-survey-summary` | `9b26d07a` | 6 | no |
| 2026-12-03 | `wbs/5.46-outside-work-gate` | `f8879142` | 9 | no |
| 2026-12-03 | `wbs/1.22-framing-cases` | `0c169d61` | 23 | no |
| 2026-12-03 | `wbs/6.12b-noncreep-port` | `65fadaa0` | 0 | yes |
| 2026-12-03 | `wbs/2.20-merge9-fixes` | `05ce8ef3` | 1 | no |
| 2026-12-03 | `wbs/1.21-design-ranges` | `8a80513f` | 17 | no |
| 2026-12-03 | `wbs/1.23-first-version` | `e1162427` | 17 | no |
| 2026-12-03 | `wbs/6.10b-fallback-test-tag` | `3a280fc3` | 0 | yes |
| 2026-12-03 | `wbs/2.18-ps-bundle` | `67f03571` | 14 | no |
| 2026-12-03 | `wbs/4.5-bank-v53` | `4b83a663` | 274 | no |
| 2026-12-03 | `wbs/5.45-t144-adaptation` | `8faf9411` | 231 | no |
| 2026-12-03 | `shared/t201-t172-unblock` | `386475ae` | 31 | no |
| 2026-12-03 | `wbs/5.41-t194-dated-rows` | `82d8819c` | 8 | no |
| 2026-12-03 | `wbs/6.19-claim-check-on` | `dbae13d6` | 0 | yes |
| 2026-12-03 | `wbs/4.2-t125-family-gates` | `d127cc22` | 33 | no |
| 2026-12-03 | `wbs/5.42-expired-target` | `d2a79887` | 5 | no |
| 2026-12-03 | `wbs/2.11-dq-round2` | `58010f24` | 256 | no |
| 2026-12-03 | `wbs/6.18-rolecap-check` | `c3f92f1d` | 0 | yes |
| 2026-12-03 | `wbs/5.23-dated-data` | `fa0fb509` | 2 | no |
| 2026-12-03 | `wbs/1.20-deep-goal-packs` | `c0ef8e2d` | 271 | no |
| 2026-12-03 | `wbs/6.16-tune-plan` | `1d7ace10` | 0 | yes |
| 2026-12-03 | `wbs/2.16-no-creep-forget` | `4e6b4862` | 11 | no |
| 2026-12-03 | `wbs/2.17-contract-feed` | `21c53bc8` | 7 | no |
| 2026-12-03 | `wbs/5.38-t175-note-uploads` | `8bf9b1a9` | 6 | no |
| 2026-12-03 | `wbs/5.34-proof3-eligible-evidence` | `ad8b5f4a` | 9 | no |
| 2026-12-03 | `wbs/5.40-t184-release-check` | `4a7c1e7c` | 1 | no |
| 2026-12-03 | `wbs/4.5-bank-v52` | `a164523a` | 252 | no |
| 2026-12-03 | `wbs/5.37-t178-sharing` | `6f4cfaa6` | 1 | no |
| 2026-12-03 | `wbs/2.29-dq-scorecard` | `0f9a6e8d` | 2 | no |
| 2026-12-03 | `wbs/2.21-t190-draft-checks` | `a89ecb21` | 4 | no |
| 2026-12-03 | `wbs/1.19-studio-assets` | `11bec7dd` | 15 | no |
| 2026-12-03 | `wbs/5.29-t171-to-dos` | `20b25586` | 2 | no |
| 2026-12-03 | `wbs/3.1-kb-ingest` | `57623385` | 67 | no |
| 2026-12-03 | `wbs/5.36-t170-board-runtime` | `3ffff9ff` | 1 | no |
| 2026-12-03 | `wbs/1.18-feature-readiness` | `8508e85e` | 2 | no |
| 2026-12-03 | `wbs/5.39-t173-studio-marking` | `1e5fcbac` | 1 | no |
| 2026-12-03 | `wbs/2.30-todo-eval` | `1b229ea0` | 1 | no |
| 2026-12-03 | `wbs/2.23-proof-climb` | `323cee7f` | 7 | no |
| 2026-12-03 | `wbs/4.8-adobe-case-data` | `e96e25a6` | 7 | no |
| 2026-12-03 | `wbs/4.5-bank-v51` | `b12345de` | 247 | no |
| 2026-12-03 | `wbs/5.31-t167-keep-notebook` | `002b29f9` | 4 | no |
| 2026-12-03 | `wbs/5.17-t198-academic-record` | `b534f114` | 7 | no |
| 2026-12-03 | `wbs/5.11-t131-blocked-shape` | `596cc880` | 4 | no |
| 2026-12-03 | `wbs/5.32-t166-eco09-awards` | `11bd7d17` | 6 | no |
| 2026-12-03 | `wbs/2.25-fp7-proof3` | `e4a6d6f9` | 12 | no |
| 2026-12-03 | `wbs/6.14-merge-gate-receipt` | `eaaaa7f3` | 0 | yes |
| 2026-12-03 | `wbs/4.5-bank-v50` | `0bfa44fe` | 219 | no |
| 2026-12-03 | `wbs/6.15-hindi-memory-set` | `fee45851` | 0 | yes |
| 2026-12-03 | `wbs/5.22-band-supply-2` | `ae624a66` | 193 | no |
| 2026-12-03 | `wbs/5.22-goal-mocks-v2` | `c1947061` | 178 | no |
| 2026-12-03 | `wbs/2.28-eco14-engine` | `5ed393d9` | 6 | no |
| 2026-12-03 | `wbs/4.5-bank-v49` | `2c6c488c` | 186 | no |
| 2026-12-03 | `wbs/6.9-one-reset` | `2d6f1c88` | 0 | yes |
| 2026-12-03 | `wbs/4.5-bank-v48` | `b81db0aa` | 152 | no |
| 2026-12-03 | `wbs/4.2-release-followups` | `9c3fac18` | 142 | no |
| 2026-12-03 | `wbs/6.13-readme-env-scan` | `1c559ea7` | 0 | yes |
| 2026-12-03 | `wbs/4.5-bank-v47` | `f9a724fc` | 146 | no |
| 2026-12-03 | `wbs/2.27-t145-live-pack` | `07ccfb0a` | 3 | no |
| 2026-12-03 | `wbs/5.28-t166-challenges` | `42274ff8` | 2 | no |
| 2026-12-03 | `wbs/4.5-quick-check-held2` | `225d3125` | 138 | no |
| 2026-12-03 | `wbs/5.26-t166-rewards` | `86a8796c` | 1 | no |
| 2026-12-03 | `wbs/4.5-bank-v45` | `9db3ada5` | 136 | no |
| 2026-12-03 | `wbs/5.23-t165-goal-order-horizon` | `172d1d4f` | 4 | no |
| 2026-12-03 | `wbs/5.21-t167-notebook` | `fd7af8a5` | 2 | no |
| 2026-12-03 | `wbs/3.8-talk-role-play` | `3cbbfed3` | 0 | yes |
| 2026-12-03 | `wbs/4.5-bank-v44` | `0e25bbe0` | 124 | no |
| 2026-12-03 | `wbs/5.21-milestones` | `c63a1c4a` | 3 | no |
| 2026-12-03 | `wbs/5.19-t135-first-check-restart` | `b484160a` | 5 | no |
| 2026-12-03 | `wbs/2.26-eco14-sweep` | `763454fe` | 3 | no |
| 2026-12-03 | `wbs/4.5-bank-v43` | `c7ce965c` | 109 | no |
| 2026-12-03 | `wbs/5.25-proof3-live` | `c362bcb3` | 6 | no |
| 2026-12-03 | `wbs/2.24-eco14-sim` | `949e8b92` | 1 | no |
| 2026-12-03 | `wbs/5.24-t137-daily-review` | `85528e4f` | 2 | no |
| 2026-12-03 | `wbs/5.18-t134-engine-academic-routes` | `46feeef4` | 1 | no |
| 2026-12-03 | `wbs/5.22-t138-checked-routes-exam-order` | `2a0ec44f` | 2 | no |
| 2026-12-03 | `wbs/5.20-t139-interest-vs-evidence` | `aa844663` | 1 | no |
| 2026-12-03 | `wbs/5.16-t199-real-rules` | `dfd1df03` | 3 | no |
| 2026-12-03 | `wbs/5.15-t107-engine2-finish` | `fe39e41a` | 2 | no |
| 2026-12-03 | `wbs/5.14-t130-levers-service-path` | `09492d60` | 3 | no |
| 2026-12-03 | `wbs/5.12-t133-grade-not-mastery` | `b275d219` | 3 | no |
| 2026-12-03 | `wbs/5.13-t132-unknown-cgpa` | `67e306b3` | 3 | no |
| 2026-12-03 | `wbs/6.10-degraded-paths` | `10b84eb9` | 0 | yes |
| 2026-12-03 | `wbs/6.12-t200-memory-leaks` | `071f4288` | 0 | yes |
| 2026-12-03 | `wbs/6.11-viewer-edit-loop` | `fe30558e` | 0 | yes |
| 2026-12-03 | `wbs/2.22-data-asks` | `42d02e0c` | 6 | no |
| 2026-12-03 | `wbs/2.11-data-quality-apply` | `39270baa` | 61 | no |
| 2026-12-03 | `wbs/2.19-egress-ui` | `32b49be2` | 8 | no |
| 2026-12-03 | `wbs/2.15-eval-registry` | `34637cd3` | 8 | no |
| 2026-12-03 | `wbs/2.14-adobe8` | `e41e9601` | 3 | no |
| 2026-12-03 | `wbs/2.13-green-line` | `ae8c44fd` | 4 | no |
| 2026-12-03 | `wbs/2.12-harden-image` | `d86f1753` | 8 | no |
| 2026-12-03 | `wbs/2.10-evals-on-base` | `354061ef` | 6 | no |
| 2026-12-03 | `wbs/2.9-pin-base` | `e21e7a15` | 4 | no |
| 2026-12-03 | `wbs/2.11-egress-and-pin` | `72b48c6a` | 8 | no |
| 2026-12-03 | `wbs/4.5-quick-check-v41` | `e78bd0ad` | 59 | no |
| 2026-12-03 | `wbs/2.17-profile-set` | `9de1abe2` | 4 | no |
| 2026-12-03 | `wbs/4.5-quick-check-supply` | `e9bc2821` | 26 | no |
| 2026-12-03 | `wbs/4.1-new-data` | `3e6b4da9` | 17 | no |
| 2026-12-03 | `wbs/2.12-learner-replay-receipts` | `2df0293e` | 4 | no |
| 2026-12-03 | `ops/tech-2-l3-question-coverage` | `f634239b` | 14 | no |
| 2026-12-03 | `wbs/4.2-bank-v38-release` | `f38d564b` | 16 | no |
| 2026-12-03 | `wbs/2.20-label-packs` | `059f6811` | 1 | no |
| 2026-12-03 | `wbs/6.4-merge-codex-rest` | `903d4263` | 0 | yes |
| 2026-12-03 | `wbs/5.lab-flexible-proof` | `6dedac67` | 1 | no |
| 2026-12-03 | `wbs/2.19-plux-eval-sets` | `197c71c6` | 2 | no |
| 2026-12-02 | `wbs/1.16-orchestrate-skill` | `86a17123` | 7 | no |
| 2026-12-02 | `wbs/6.4-merge-codex` | `a25d2c3f` | 0 | yes |
| 2026-12-02 | `wbs/4.1-course-skill-mapping` | `5b4fff8e` | 10 | no |
| 2026-12-02 | `codex/team-ops-branch-discovery` | `264177a2` | 0 | yes |
| 2026-12-02 | `codex/prd-v2-learning-loop` | `1d3e1a6f` | 0 | yes |
| 2026-12-02 | `wbs/6.6-backend-base` | `a084a0de` | 0 | yes |
| 2026-12-02 | `wbs/4.1-student-items` | `13435599` | 4 | no |
| 2026-12-02 | `wbs/3.1-engine-t2` | `4fb13935` | 43 | no |
| 2026-12-02 | `wbs/3.1-llm-v2-b` | `b005a296` | 19 | no |
| 2026-12-02 | `codex/prd-v2-eval-stack` | `5df5de7a` | 0 | yes |
| 2026-12-02 | `codex/prd-v2-delivery-tracker` | `021837e7` | 0 | yes |
| 2026-12-02 | `codex/prd-v2-programme-goal-matrix` | `d8a92a00` | 0 | yes |
| 2026-12-02 | `wbs/4.1-past-papers` | `27da04c8` | 13 | no |
| 2026-12-02 | `codex/prd-v2-cross-programme-practice` | `da17aaff` | 0 | yes |
| 2026-12-02 | `codex/prd-v2-data-reconcile` | `e3ba1c69` | 0 | yes |
| 2026-12-02 | `codex/prd-v2-verified-runtime` | `1fb97d76` | 0 | yes |
| 2026-12-01 | `wbs/2.8-t090-judge-compare` | `9754747e` | 15 | no |
| 2026-12-01 | `wbs/2.7-t089-agent-suite` | `1edb26c1` | 8 | no |
| 2026-12-01 | `wbs/2.7-t089-try-skeleton` | `0cfcb06e` | 11 | no |
| 2026-12-01 | `codex/prd-v2-source-intake` | `7eed9fa8` | 0 | yes |
| 2026-12-01 | `wbs/1.11-prd-v2-build` | `1ea453eb` | 211 | no |
| 2026-12-01 | `wbs/4.1-base-reconcile` | `e9a6d702` | 0 | yes |
| 2026-12-01 | `wbs/5.8-engine2-w1` | `03ab78c5` | 0 | yes |
| 2026-12-01 | `wbs/5.5-t043-grade-rules` | `195714df` | 0 | yes |
| 2026-12-01 | `wbs/2.5-prototype-1-1` | `57087021` | 0 | yes |
| 2026-12-01 | `wbs/5.3-t045-level-sweep` | `2ac2dbd3` | 10 | no |
| 2026-12-01 | `wbs/6.4-plux-agent` | `236bb452` | 1 | no |
| 2026-12-01 | `wbs/1.13-frontend-all` | `d2d5fe77` | 238 | no |
| 2026-12-01 | `wbs/5.3-t046-review-timing` | `08c599af` | 7 | no |
| 2026-11-30 | `wbs/6.5-course-change-pipeline` | `9ca0000c` | 2 | no |
| 2026-11-30 | `wbs/3.5-plux-evals` | `76e07bef` | 2 | no |
| 2026-11-30 | `wbs/1.20-local-main-archive` | `8694b383` | 196 | no |
| 2026-11-30 | `wbs/3.4-t041-deep-goal-collect` | `2fdcbc43` | 0 | yes |
| 2026-11-30 | `wbs/3.4-t041-corpus` | `d7f472e0` | 1 | no |
| 2026-11-30 | `wbs/6.3-prd-v2-agent-memory` | `67c563f0` | 1 | no |
| 2026-11-29 | `wbs/2.2-cohort-150` | `9286167f` | 0 | yes |
| 2026-11-19 | `wbs/6.2-voice-tts-demo` | `6020fc62` | 2 | no |
| 2026-11-18 | `wbs/2.5-find-nodes` | `89391be5` | 0 | yes |
| 2026-11-16 | `wbs/2.4-prototype-v1` | `3e221839` | 2 | no |
| 2026-11-16 | `wbs/2.1-synthetic-profiles` | `cc791a14` | 1 | no |
| 2026-11-15 | `wbs/5.2-t020-tier12` | `bc8476c3` | 6 | no |
| 2026-11-14 | `wbs/2.2-harness` | `6f2001e4` | 0 | yes |
| 2026-11-14 | `wbs/6.1-integration` | `07436cf5` | 113 | no |
| 2026-11-14 | `wbs/1.3-holo-card` | `345a14e3` | 77 | no |
| 2026-11-14 | `wbs/1.2-plan-you-screens` | `c47e7c4c` | 82 | no |
| 2026-11-14 | `wbs/1.1-ui-prototype` | `7a945c17` | 63 | no |
| 2026-11-13 | `wbs/6.1-llm-tracing` | `9581fc3e` | 0 | yes |
| 2026-11-13 | `wbs/7.1-tracing` | `7860df6d` | 0 | yes |
| 2026-11-13 | `wbs/2.3-architecture-v1` | `86589c58` | 0 | yes |
| 2026-11-12 | `shared/t003-attribution-off` | `79b9ae30` | 0 | yes |
| 2026-11-12 | `shared/anonymity-check-roll-email` | `dcd9abbe` | 0 | yes |
| 2026-11-11 | `wbs/3.2-site-scraper` | `cee91fb6` | 1 | no |
| 2026-11-11 | `wbs/3.3-source-registry` | `661e3ea0` | 1 | no |

## Branches new since 4 Dec (5 Dec refresh, base `7622ecb5`, not triaged)

| Stream | Branch | Tip | State | Fold into, by ticket |
| --- | --- | --- | --- | --- |
| 3 | `wbs/3.14-integration` | `c0117537` | 2026-12-05; main+502/-189 vs main, base-5 vs base; paths: evals/ frontend/ frontend/src kg/ prototype/api | — (not triaged) |
| 3 | `wbs/3.13-source-table` | `2015aa32` | 2026-12-05; main+130/-189 vs main, base-358 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 2 | `wbs/2.60-contract-audit-pack` | `dfbcea6a` | 2026-12-05; main+439/-189 vs main, base-54 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 2 | `wbs/2.17-feed-refresh-o` | `97ed0a26` | 2026-12-05; main+484/-189 vs main, base-5 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 1 | `wbs/1.11-board-checked-kinds` | `345ed383` | 2026-12-05; main+292/-1617 vs main, base-1916 vs base; paths: .claude/skills frontend/ frontend/src | — (not triaged) |
| 6 | `int/6.51-t257-admin-turns-c2` | `09f5010b` | 2026-12-05; main+440/-189 vs main, base-48 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 6 | `int/6.50-t256-admin-courses-c2` | `06a08dfe` | 2026-12-05; main+438/-189 vs main, base-50 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 5 | `int/5.48-t205-c2` | `5e1f3b66` | 2026-12-05; main+499/-189 vs main, base-5 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 5 | `int/5.37-answer-keys-c2` | `4cf16aa4` | 2026-12-05; main+440/-189 vs main, base-48 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 4 | `int/4.2-t233-course-columns-c2` | `01577654` | 2026-12-05; main+487/-189 vs main, base-1 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.6-rules-on-base` | `27708d35` | 2026-12-05; main+437/-189 vs main, base-51 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.13-source-table-c2` | `ea34de8a` | 2026-12-05; main+438/-189 vs main, base-50 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.12-dq-fixes-c2` | `858719bc` | 2026-12-05; main+437/-189 vs main, base-51 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.11-upsc-goal-c2` | `076a1f95` | 2026-12-05; main+440/-189 vs main, base-54 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.11-core-engg-data-c2` | `6b6125a8` | 2026-12-05; main+442/-189 vs main, base-46 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 3 | `int/3.10-quant-gaps-c2` | `4444906f` | 2026-12-05; main+443/-189 vs main, base-54 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 2 | `int/2.32-external-coverage-gate-c2` | `3ae43cb4` | 2026-12-05; main+437/-189 vs main, base-51 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 2 | `int/2.30-label-review-c2` | `ae7fe432` | 2026-12-05; main+437/-189 vs main, base-51 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 1 | `int/1.22-t207-calendar` | `45060e12` | 2026-12-05; main+485/-188 vs main, base-0 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| ? | `demo/board-1page` | `fd76f5c5` | 2026-12-05; main+31/-224 vs main, base-518 vs base; paths: prototype/api prototype/demo prototype/voice_local | — (not triaged) |
| 6 | `wbs/6.53-practice-signals` | `f377dea3` | 2026-12-04; main+136/-189 vs main, base-352 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 6 | `wbs/6.51-t257-admin-turns` | `b4cb946a` | 2026-12-04; main+79/-189 vs main, base-409 vs base; paths: kb/ kg/ kg/common kg/me kg/review | — (not triaged) |
| 6 | `wbs/6.50-t256-admin-courses` | `d1daa539` | 2026-12-04; main+77/-189 vs main, base-411 vs base; paths: kb/ kg/ kg/common kg/me kg/review | — (not triaged) |
| 6 | `wbs/6.42-e2e-demo` | `76493b0a` | 2026-12-04; main+1/-323 vs main, base-622 vs base; paths: prototype/api | — (not triaged) |
| 6 | `wbs/6.35-continuity-l` | `bd7c9b13` | 2026-12-04; main+1/-657 vs main, base-956 vs base; paths: prototype/ prototype/api | — (not triaged) |
| 6 | `wbs/6.34-b2d-rows` | `94a70112` | 2026-12-04; main+1/-657 vs main, base-956 vs base; paths: docs/backend evals/memory_switch evals/t010 prototype/api | — (not triaged) |
| 6 | `wbs/6.33-figure-rule` | `2e9d3519` | 2026-12-04; main+2/-410 vs main, base-709 vs base; paths: bank/ bank/families bank/out kg/ | — (not triaged) |
| 6 | `wbs/6.32-merge-gate-close` | `24a81bc7` | 2026-12-04; main+1/-654 vs main, base-953 vs base; paths: experiments/synth_e2e experiments/t020 | — (not triaged) |
| 4 | `wbs/4.5-v51-integration-check` | `a5178d42` | 2026-12-04; main+4/-403 vs main, base-698 vs base; paths: bank/ bank/families bank/out kg/ | — (not triaged) |
| 4 | `wbs/4.5-t234-eval-release` | `493f3d56` | 2026-12-04; main+54/-532 vs main, base-781 vs base; paths: bank/ bank/families bank/out bank/scripts kg/ | — (not triaged) |
| 4 | `wbs/4.2-t233-course-columns` | `b355c258` | 2026-12-04; main+2/-225 vs main, base-522 vs base; paths: kb/migrations kb/tests kg/ seed_data/kg | — (not triaged) |
| 4 | `wbs/4.15-t230-answer-keys` | `8e026a43` | 2026-12-04; main+268/-377 vs main, base-412 vs base; paths: bank/ bank/families bank/out kg/ | — (not triaged) |
| 4 | `wbs/4.13-note-vectors` | `8d0805c2` | 2026-12-04; main+1/-42 vs main, base-490 vs base; paths: ops/tasks seed_data/vectors | — (not triaged) |
| 4 | `wbs/4.1-t209-support-int` | `87b152c3` | 2026-12-04; main+133/-189 vs main, base-355 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 4 | `wbs/4.1-embed-768-defaults` | `5f3d1c07` | 2026-12-04; main+128/-189 vs main, base-360 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 3 | `wbs/3.12-dq-fixes` | `f24c8c2b` | 2026-12-04; main+3/-777 vs main, base-1073 vs base; paths: seed/rules | — (not triaged) |
| 3 | `wbs/3.11-upsc-goal` | `625e0321` | 2026-12-04; main+5/-225 vs main, base-524 vs base; paths: kg/packs kg/upsc seed_data/kg | — (not triaged) |
| 3 | `wbs/3.11-core-engg-data` | `1eaa88ab` | 2026-12-04; main+7/-191 vs main, base-483 vs base; paths: seed/core_engg | — (not triaged) |
| 3 | `wbs/3.10-quant-gaps` | `914c7d8c` | 2026-12-04; main+8/-191 vs main, base-490 vs base; paths: bank/families bank/scripts kg/cs | — (not triaged) |
| 3 | `wbs/3.1-eval-trust` | `0fd4d7b5` | 2026-12-04; main+71/-1492 vs main, base-1857 vs base; paths: evals/students experiments/ experiments/knowledge_graphs experiments/prototype-v1 kg/ | — (not triaged) |
| 1 | `wbs/1.22-t207-calendar` | `228d2aca` | 2026-12-04; main+1/-228 vs main, base-527 vs base; paths: app/ prototype/api | — (not triaged) |
| ? | `tl/merge-6.4` | `bbeaeda1` | 2026-12-04; main+165/-189 vs main, base-352 vs base; paths: evals/ evals/plux evals/students kg/ prototype/api | — (not triaged) |
| ? | `shared/decisions-4dec` | `f67cb596` | 2026-12-04; main+1/-1474 vs main, base-1884 vs base; paths: ops/tasks | — (not triaged) |
| 6 | `int/6.54-merge-4dec` | `99453f0d` | 2026-12-04; main+434/-189 vs main, base-54 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 6 | `int/6.52-evals` | `df6b0057` | 2026-12-04; main+31/-191 vs main, base-459 vs base; paths: evals/ evals/agent evals/compare evals/judge evals/plux | — (not triaged) |
| 6 | `int/6.51-data-small` | `f704aa0d` | 2026-12-04; main+170/-189 vs main, base-318 vs base; paths: bank/scripts evals/ evals/plux evals/students kg/ | — (not triaged) |
| 6 | `int/6.50-data-ext` | `27bc1af6` | 2026-12-04; main+397/-189 vs main, base-91 vs base; paths: bank/scripts evals/ kg/ kg/cs prototype/api | — (not triaged) |
| 6 | `int/6.29-habit-rollup` | `0877e386` | 2026-12-04; main+3/-191 vs main, base-487 vs base; paths: prototype/api prototype/web | — (not triaged) |
| 5 | `int/5.48-t205` | `a72476fa` | 2026-12-04; main+148/-189 vs main, base-355 vs base; paths: evals/ evals/plux evals/t205 kg/ prototype/api | — (not triaged) |
| 4 | `int/4.5-v51-integration-check` | `0ab255ec` | 2026-12-04; main+5/-191 vs main, base-485 vs base; paths: kg/ prototype/api | — (not triaged) |
| 4 | `int/4.4-graphs-all-goals` | `0e77462f` | 2026-12-04; main+54/-191 vs main, base-436 vs base; paths: kb/ kg/ kg/common kg/me kg/review | — (not triaged) |
| 4 | `int/4.2-t233-course-columns` | `d30a5218` | 2026-12-04; main+132/-189 vs main, base-358 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 4 | `int/4.13-note-vectors` | `a6ad2a26` | 2026-12-04; main+2/-40 vs main, base-488 vs base; paths: docs/prd_v2 ops/ ops/tasks | — (not triaged) |
| 3 | `int/3.6-rules-tables` | `a645c654` | 2026-12-04; main+12/-189 vs main, base-476 vs base; paths: ops/tasks seed/rules | — (not triaged) |
| 3 | `int/3.13-source-table` | `0eb146c8` | 2026-12-04; main+136/-189 vs main, base-353 vs base; paths: evals/ evals/plux kg/ prototype/api | — (not triaged) |
| 3 | `int/3.12-dq-fixes` | `afbc30bf` | 2026-12-04; main+139/-189 vs main, base-349 vs base; paths: evals/ evals/plux kg/ prototype/api seed/rules | — (not triaged) |
| 3 | `int/3.10-quant-gaps` | `49608a93` | 2026-12-04; main+139/-189 vs main, base-360 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 2 | `int/2.x-evals` | `80f2226f` | 2026-12-04; main+51/-191 vs main, base-439 vs base; paths: evals/ evals/agent evals/compare evals/plux evals/ps_bundle | — (not triaged) |
| 2 | `int/2.28-eco14-engine` | `eed1e0ea` | 2026-12-04; main+136/-189 vs main, base-360 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 2 | `int/2.23-proof-climb` | `7030c170` | 2026-12-04; main+137/-189 vs main, base-360 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 2 | `int/2.21-t204-d1-twins` | `8bb0507d` | 2026-12-04; main+3/-191 vs main, base-490 vs base; paths: prototype/api | — (not triaged) |
| 2 | `int/2.17-profile-set` | `a33b1311` | 2026-12-04; main+135/-189 vs main, base-356 vs base; paths: evals/ evals/plux evals/students evals/tests kg/ | — (not triaged) |
| 2 | `int/2.13-green-line` | `957093d4` | 2026-12-04; main+135/-189 vs main, base-355 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| 2 | `int/2.12-harden-image` | `8bfd08be` | 2026-12-04; main+133/-188 vs main, base-355 vs base; paths: evals/ evals/plux evals/tests kg/ prototype/api | — (not triaged) |
| ? | `demo/board-voice` | `2e4c2c79` | 2026-12-04; main+15/-224 vs main, base-518 vs base; paths: prototype/api prototype/voice_local | — (not triaged) |
