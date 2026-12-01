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

**Why:** PRD v2 describes item families (QB-01, `04` §4.3; mechanism in `04f` §2) but marks them [new], so none is built. They are how the bank grows without giving up the "code decides" rule: a template plus a small program makes unlimited unseen variants and code works out the key. The bank today has about 4,900 questions, all `proposed`, none person-checked, and most topics a goal needs have fewer than the 2 to 3 questions the proof rule asks for (`04` §4.3, D019).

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
