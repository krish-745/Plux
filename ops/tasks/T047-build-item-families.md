---
id: T047
type: task
owner: tech-1
status: open
stream: 4
feeds: [5, 2, 1]
assigned_by: tech-pm
links: [QB-01, R-264, R-027, R-047, D019, T043]
updated: 2026-12-01
---
# T047: Build the question-bank item families (templates that make fresh questions with computed answers)

**Why:** PRD v2 describes item families (QB-01, `04` §4.3; mechanism in `04f` §2) and introduces them as new work. They are how the bank grows without giving up the "code decides" rule: a template plus a small program makes unlimited unseen variants and code works out the key. Existing families are in `bank/families/`. The v34 audit found that 71 of the 119 Software and AI priority goal-unit entries had fewer than three machine-checked questions (`04` §4.3, D019).

**Spec, not copied here:** `04f` §2 gives the `Family` interface (`generate`, `render`, `solve`, `distractors`, `check`), `04f` §1 says why family variants may go live, and R-264 in `05c` gives the acceptance check.

**Do:**
1. Build the family interface with seeded generation, a sandbox (no network, no I/O in `solve`), and an independent `check` wherever a second computation exists.
2. Build a first batch of families for the goal-needed topics that have the fewest questions today. Start from the examples in QB-01: a tree insert, a SQL query on a seeded table, a probability, a contrast ratio. Pick the rest from the readiness table (R-027, KG-02) so the families go where the gaps are.
3. Each family sets `tests` (skill weights summing to 1, DAT-04), `format` and `raw_difficulty` (4 to 16, `04e` §5), so levels and proof can use it.
4. Put the variants through the same gates as every question (QB-02). Label them with the family id and version.
5. Print how many topics now have 3 or more machine-checked questions (the share behind the QB-04 switch, D019).

**Done when:**
- Each family's 20 pinned seeds pass.
- `solve` and `check` agree on 1,000 seeds per family.
- A family that tries to reach the network fails its test.
- The readiness table shows the topics lifted by families, with the new count per goal.
- Tech-pm adds the planted-fault tests for families to the gates fixture (`04f`); the owner does not need to.

**Not in scope:** generated hints (T048), person review of the bank (G8), questions Plux writes in conversation (practice only, weight 0.3).

## PRD v2 delivery check

**Item families and prerequisite-signalling variants**

**Rows:** R-132 R-240 R-264 R-265. **Owner:** tech-1; tech-2 consumes graph/evidence contract.
- Goal/boundary: fresh variants with code keys, collect/generate where verified resource gaps matter. Reuse `bank/families/*`; don't treat a second variant after a visible solution as independent transfer. Code generation/check is local and seeded, human audits suspicious families.
- Paths/base: graph reconciliation branch and T057 release loader; T034 edges and T041 source permissions; no runtime planner writes.
- Check B→S: 20 pinned seeds, solve vs independently implemented check on 1,000; independent tiny enumeration or planted wrong solver; no family can call network; priority queue reproducible by goal weight × direct dependents, signal references rejected if not direct. On a real released question select a planted distractor and log the misconception; teach-back on a proposed edge stays gated.
- Handoff: Data/Mastery. Family IDs, fixed bands, check receipts and item release/version to T052/T070; fallback complete purely synthetic families before source data.

## First v34 coverage batch

Build on the v34 seed at `2086d6b0`. Fix the candidate's goal membership for the comparison and target ten previously unchecked units per route at goal weight ≥0.7. Preserve the short sourced lesson and worked example alongside the exercises. Use local deterministic keys, separate solution checks and distinct scenarios. Count a unit only when at least three eligible items reach the versioned bank. Keep the standard family difficulty spread and report level coverage independently.

- **Software** — HTTP/HTTPS, ACID, trie, Kadane's algorithm, memoization and tabulation, JavaScript closures, Python generators, subsets, processes and threads, promises.
- **AI** — k-nearest neighbours, naive Bayes, logistic classification, dropout, early stopping, PCA, boosting, matrix-factorisation embeddings, feature selection and named-entity recognition.

Baseline is 18/61 Software and 30/58 AI priority units at three machine-checked items. First target is 28/61 and 40/58 on those same denominators. The v34 recount found 70 distinct thin units, 63 with zero tags. The other seven had no structurally clean unchecked objective question. Keep the rest of the fixed priority list in the generation queue. T034 owns past-paper recovery and T057 owns the audited release.

## v35 first-batch result

Added 120 original deterministic exercises and 20 cited lessons. Each of the 20 target skills gained two exercises in each difficulty band. Audited Software at 28/61 and AI at 40/58 priority units with at least three machine-checked questions. Reproduce the packaged checks with `python -m kg.package_generated priority_software priority_ai --check` and `python -m kg.course_notes --check`. Both families use fixed authored cases. The broader seeded family interface and its 20-seed, 1,000-seed and sandbox gates remain open under R-264.

## v37 priority coverage

The audit now reports 61/61 Software and 58/58 AI priority units with at least three machine-checked questions. The second batch drafts six cases each for the remaining 50 distinct skills and packages 179 verified cases. Executable checks cover 59. Two separate Codex blind solves support 120 additional cases through prompt-bound receipts. Both solvers flagged one ambiguous item, which is held with the unverified cases. Reproduce with `python -m bank.families.priority_remaining.gen` and `python -m kg.package_generated priority_remaining --verified-only --check`. Keep the broader R-264 generator requirements open.
## Loaded bank readiness, 2026-12-01

Runtime `2904cc38` runs `python -m evals.bank_readiness` on one read-only snapshot of the seeded planner database. It counts distinct machine-checked or higher quiz questions with a usable grading key and no missing figure, using the planner’s quick formats. Two PostgreSQL 16.16 reports matched. A trust demotion inside a rolled-back transaction also confirmed that proposed items cannot contribute. The command reports the wider count across all gradable quiz formats as well.

| Programme | Goal | All mapped targets with ≥3 quick quizzes | Targets weighted ≥0.7 with ≥3 quick quizzes |
| --- | --- | ---: | ---: |
| CSE | Software engineer | 6/21 | 1/14 |
| CSE | AI engineer | 6/44 | 1/22 |
| AI and Data Science | Software engineer | 6/20 | 1/13 |
| AI and Data Science | AI engineer | 7/50 | 1/26 |
| Mechanical | Software engineer | 15/28 | 15/28 |

The strongest route reaches 53.6%, below the 60% D019 switch threshold. The broader v33 manifest lists 69/316 AI and 47/253 Software units with three machine-checked items across its goal maps. Its existing three manifest checks passed. The candidate retains fast-K pending the release decision and proof-quality replay.
