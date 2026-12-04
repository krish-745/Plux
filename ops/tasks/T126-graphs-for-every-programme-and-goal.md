---
id: T126
type: task
owner: tech-1
status: done
stream: 4
replaces: [T006, T015, T019, T034]
links: [D013, D014, D016]
assigned_by: product-lead
updated: 2026-12-05
---
# T126: Graphs for every programme and goal

> **Product decision, 2026-12-03:** The available data is the complete data set for the final product knowledge graph. Proceed with graph and deep-goal work using it; do not wait for T124, an approved source list or further data collection. Continue applying existing rights, provenance and privacy restrictions.

**Why:** The v34 graphs cover CSE, AI & DS, ME and Econ. Goal graphs, deep goals and the merged graph are open.

**Do:**
1. Merge the two skill graphs into one (old T006).
2. ME at CSE quality (old T015). No ME-only goal nodes for now: Mechanical students reach the shared goals through the shared skill pool (PRD `10b` D2).
3. Add goal skills and external resources, and build Founder and Design (old T019, D016). D016's open product questions go to the product lead.
4. Build the graph for the six deep goals (old T034); content packs are [T179](T179-deep-goal-content-packs.md).
5. One displayable node contract: every node a screen shows has a name, a summary, a source locator and its graph. `ground()` returns only id, level, kind, graph, name and rank today.
6. Reconcile 4.1's broader note links (144 more CSE and 143 more AI & DS skills than v37) by note id and source, not by overwriting.

**Done when:**
- Each graph is in the T103 release with its gates, and G-EDGE's human sample is recorded (T123).

**Added 2 Dec (product lead, PRD `10b`):** notes first (O8, D1): courses on the three demo journeys (software switcher, quant, founder) and the eight Adobe cases, plus the shared first year; then CSE and AI&DS core; then ME and Economics.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T006, T015, T019, T034 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

## Close-out
- Pushed `wbs/4.4-graphs-all-goals` at `c94c46db`, seven commits on `6.4` (`b06a99df`): goal-link guard equivalent to `dc62a518`, summary importer and migration 023, overlay guards, Founder/Design locators from the Skill Map row, and `bank_v55.json`.
- Evidence: MS 9/9; UPSC 15/15; Quant 241/241. Thirty approved summaries reviewed by `tech-pm`. `kg/test_release`: 15 pass; goal seed: 1 pass; summary import: 5 pass; G4: 10,015 receipts pass; G-EDGE: 200/200 sensible (T258, `ops/handoffs/2026-12-05-tech-pm-t258-g-edge-labels.csv`; one labeller, no agreement figure).
- Candidate fingerprints: `graph_sha=ba44819d1ee14cc8cee18e4ff6244464810c170656794554461ef0550a25966c`; `bank_sha=254e7df88eb16d4bd0084f66dae8ff4705f4002d70fcee1df1219527d6510eae`.
- Known issues: retrieval hits@3 60 (bar 72), in_pool 66 (bar 80), leaks 0/60; identical on pure 6.4 `b06a99df`, so pre-existing. Weak graphs: Founder 4/13, Design 4/13, Econ 7/10. 446 CS nodes lack source locators (no linked note source; resources are not displayable under rights policy). G1 1,930 fail and G3 12 disputed, identical to 6.4.
- Skipped by decision: second clean build, live-upgrade test, note-link reconciliation rerun. Adobe display check ran on fallback retrieval (9/12) before vectors; locator gaps improved 11 to 4.
- Still owed by others: merge into `6.4`/main via E18 (tech lead); T230 has 258 v56 tuples open.