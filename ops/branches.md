# Branch map

Read this before you branch. It names the one base and every live branch, so nobody builds the same thing twice or builds on a frozen line. `scripts/base-check.sh` reads the `integration_base:` line below.

integration_base: origin/wbs/6.4-unified-backend

- **Base:** `wbs/6.4-unified-backend`, the one backend base (tech lead's N1, recorded in [D021](decisions/D021-one-backend-base.md), confirmed by Merge-1 on 2 Dec). Every lane merges into it at the 12:00, 17:00 and 22:00 IST windows, with the tech lead's yes (E18). The tech lead's register and plan live on that branch: `docs/backend/DECISIONS.md`, `docs/backend/PLAN.md`, and the merge record `docs/backend/merge-audit-codex-2026-12-02.md`.
- **Main** holds PRD v2 (`docs/prd_v2/`), `ops/` and the frontend once it lands. The base merges into main at submission (PLAN B-4.3).
- **Frozen:** `wbs/2.5-prototype-1-1` (prototype 1.1, `38d630cd`). Its work is in 6.4 since Merge-1. Never branch from it: `base-check.sh` fails a branch that carries it without the base, except the allowlisted ones below.
- **Lab branches** `wbs/<stream>.lab-<slug>` are for testing ideas and never merge; `base-check.sh` fails any branch that carries a lab commit. tech-2 works this way ([brief](handoffs/2026-12-02-tech-2-companion.md)).
- **Never** name a branch `codex/...`. Branches are `wbs/<stream>.<package>-<slug>` (D007).

Refresh at every merge window (tech-pm, [T181](tasks/T181-nobody-works-blind.md)): `bash scripts/branch-map.sh` prints each branch's date, ahead/behind main and the base, and the frozen-base flag. Update the tables by hand from its output.

## Live branches by stream (2 Dec, base tip `a25d2c3f`)

**Refreshed 2 Dec 2026** from `scripts/branch-map.sh --since 2026-11-25` after `git fetch --prune` (tech-pm, [T181](tasks/T181-nobody-works-blind.md)). Next refresh at the 12:00 IST window. Counts below are commits not on 6.4, by ancestry.

"Fold into" is where the work lands. Nothing merges whole when the table says "port by path".

| Stream | Branch | Tip | State | Fold into, by ticket |
| --- | --- | --- | --- | --- |
| 6 tech-lead | `wbs/6.4-unified-backend` | `a25d2c3f` | The base. Merge-1 took `codex/prd-v2-eval-stack` (merge `4acbef08`); the merge gate is open (B-1.6 to B-1.9) | Close the gate ([T101](tasks/T101-merge-prototype-1-1-into-the-base.md)) |
| 6 tech-lead | `wbs/6.4-merge-codex` | `a25d2c3f` | Same commit as 6.4 | Retire the alias ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.6-backend-base` | `a084a0de` | 426 commits behind 6.4 after Merge-1 | Retire ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.5-course-change-pipeline` | `9ca0000c` | Three commits on 6.4 (`41af2eca`, `e30f9fc4`, `6959c0a9`); two commits are still not on 6.4, even as patches (`git cherry`: `a88d6f56`, `9ca0000c`); the tech lead decides what to do with them | Retire ([T102](tasks/T102-retire-the-duplicate-and-superseded-backend-branches.md)) |
| 6 tech-lead | `wbs/6.3-prd-v2-agent-memory` | `67c563f0` | 04i decisions; on 6.4 via B-0.3 | Main, with the PRD catch-up ([T182](tasks/T182-prd-v2-catches-up-with-the-tech-leads-register.md)) |
| 2 tech-pm | `wbs/2.5-prototype-1-1` | `38d630cd` | Frozen; in 6.4 since Merge-1 | Retire after the merge gate ([T101](tasks/T101-merge-prototype-1-1-into-the-base.md)) |
| 2 tech-pm | `wbs/2.7-t089-agent-suite`, `wbs/2.7-t089-try-skeleton` | `1edb26c1`, `0cfcb06e` | Prototype 1.1 base (allowlisted); 21 commits not on 6.4 | Port the suite by path ([T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md)) |
| 2 tech-pm | `wbs/2.8-t090-judge-compare` | `9754747e` | Prototype 1.1 base (allowlisted); 28 commits not on 6.4 | Port judge and shrinker by path ([T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md)) |
| 3 tech-3 | `wbs/6.4-plux-agent` | `236bb452` | Plux skeleton on the old line (209 conflicts) | Port by path onto 6.4 ([T108](tasks/T108-port-the-plux-skeleton-onto-the-base.md)) |
| 3 tech-3 | `wbs/3.5-plux-evals` | `6d03528b` | Merges clean; seed path broken | [T109](tasks/T109-port-the-agent-and-eval-harnesses-onto-the-base.md) |
| 3 tech-3 | `wbs/3.1-kb-ingest` (contains `3.1-engine-t2`, which contains `3.1-llm-v2-b`) | `ebbbd87f` | Old line, 744 behind 6.4. On 2 Dec: an STT harness and the reflex lane (voice, E14 defers it), and a tool set of 14 typed tools against 04h's 12 | Compare, then pick paths with the tech lead ([T108](tasks/T108-port-the-plux-skeleton-onto-the-base.md)); speech waits for E14 ([T176](tasks/T176-phase-l-voice.md)); the tool change goes to T149 A3 |
| 3 tech-3 | `wbs/3.6-rules-tables` | `1a455d68` | Rule and minor tables, T033 steps 1–4 and 6 | Onto 6.4 for the Adobe cases ([T033](tasks/T033-minors-rules-online-credit.md), [T121](tasks/T121-data-behind-the-adobe-cases.md)) |
| 3 tech-3 | `wbs/3.4-t041-deep-goal-collect`, `wbs/3.3-source-registry`, `wbs/3.2-site-scraper` | `2fdcbc43`, `661e3ea0`, `cee91fb6` | Specs and tooling | [T124](tasks/T124-one-source-path-with-rights-checked.md) |
| 3 tech-3 | `wbs/3.4-t041-corpus` | `d7f472e0` | Quarantined: sources in Git, rights open | Never merge; [T124](tasks/T124-one-source-path-with-rights-checked.md) |
| 4 tech-1 | `wbs/4.1-knowledge-graphs` | `4658f0cc` | Stream 4 trunk (v34 graphs, newest families); 16 commits not on 6.4 (checked 2 Dec). 6.4 now carries Codex's v35 to v37, a separate lineage | One stream 4 release onto 6.4 ([T103](tasks/T103-one-stream-4-release-on-the-base.md)) |
| 4 tech-1 | `wbs/4.1-student-items`, `wbs/4.1-past-papers` | `13435599`, `27da04c8` | Merge clean in rehearsal | Same release; T071 stays off ([T103](tasks/T103-one-stream-4-release-on-the-base.md)) |
| 4 tech-1 | `wbs/4.1-base-reconcile` | `e9a6d702` | Older v33 snapshot; its tip is an ancestor of 6.4 (0 commits not on it) and 6.4 serves `/api/ground`; the R-039 figure filter is on 6.4 too (`a1405718`, `8eb2dd3c`); the rule itself is [T105](tasks/T105-settle-the-figure-rule.md) | Port the router ([T120](tasks/T120-ground-on-the-base.md)); figure rule ([T105](tasks/T105-settle-the-figure-rule.md)) |
| 4 tech-1 | `wbs/4.1-course-skill-mapping` | `5b4fff8e` | Mapper on the old course-change path; 888 behind 6.4 | Port the mapper onto 6.4's pipeline ([T106](tasks/T106-port-the-course-skill-mapper-onto-the-base-pipeline.md)) |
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
