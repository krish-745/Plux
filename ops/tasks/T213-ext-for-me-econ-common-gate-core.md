---
id: T213
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T126, T211, D014, D016, SCO-15]
assigned_by: product-lead
updated: 2026-12-03
---
# T213: External material for ME, Econ, common and GATE core

Run by: ext_orch

**Why:** ME, Econ and common have no `ext/` tree at all (gap report 2026-12-03, gap 3), though `C_Core_Mech` (3,059 PDFs) is the biggest External folder; 950 of their served items have no teaching source. The V2 zip adds GATE CE, CH, EE and EC (`H_Core_Engg`, 3,059 files) and more Core Mech (191 + 218 manual).

**Do:** build `kg/me/ext`, `kg/econ/ext`, `kg/common/ext` with the same `pipeline/ext_apply.py` path the cs, design and founder trees use: C_Core_Mech (both zips) → me; A5 finance, B2 statistics, V2 F2 econometrics and G4 Indian economy → econ; engineering maths (C1, V2 H2), communication (A7) → common. Map `H_Core_Engg` H3-H21 to the graph D016 and T126 name for core branches (ask the tech lead if none; don't invent a graph). Tag skills under D016's four-skill cap (`kg/ext.py:17,60-61`); move the ~46 Core Mech files now in cs only if the tech lead agrees.

**Selection rule (product lead, 3 Dec):** add a file only if it passes the five tests in the gap report §7 (PRD need, fills a gap, best per skill, no near-duplicate, earns its place on the retrieval gold set and bank-linking eval before and after each batch). Skipped files stay in the zips.

**Check first:** `kg/tests/test_ext_trees.py`: each of me, econ, common has `ext/sources.json` and resources whose `covers` point to real skill ids in that graph; every row passes T211's registry test.

**Done when:** the test passes, T224 shows non-zero held and linked counts for me, econ and common, and the share of their items with no teaching source drops (before: common 564, econ 225, me 161).

**Built (3 Dec, ext_orch):** Loaded: Econ 71, common 45, ME 27 teaching files (`kg/<g>/ext`). CE, CH, EE and EC are held for an owner. Items with no teaching source: Econ 190 → 181; common and ME unchanged. Branch `wbs/4.14-ext-combined` (9faf86ee) holds it, with question files identical to 5.27 `c96b348a`. DB checks pending: `/tmp/funda-orch-pl/DB-CHECKS-PENDING.txt`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
