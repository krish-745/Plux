---
id: T214
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T041, T211, T217, SCO-16, SCO-17, 03g]
assigned_by: product-lead
updated: 2026-12-03
---
# T214: Quant and UPSC reading material from the V2 zip

Run by: ext_orch

**Why:** Quant's goal and items exist but no Quant item links to a teaching source; UPSC had no material in the first zip (gap report 2026-12-03, gap 5 and §4). The V2 zip brings `F_Quant` F1-F11 (1,526 files: chapters, lecture notes, wiki, psets and exams with solutions) and `G_UPSC` G1-G13 (722 files; G6 Science and technology is empty). Its `_index/subarea_map.csv` maps sub-areas to the 164 V6 micro-skills.

**Do:** load F_Quant as resources on `goal_quant` skills in `kg/cs/ext` (and on Econ skills where a sub-area is econometrics); load G_UPSC for the off-catalogue UPSC track (02:84) on the graph the tech lead names for it. Map V6 micro-skills to graph skill ids with a reviewed table (`kg/ext/v6_skill_map.csv`); unmapped micro-skills are listed, not guessed. Carry licence per row (T211). No new collection (product lead, 3 Dec: the data we hold is complete).

**Selection rule (product lead, 3 Dec):** add a file only if it passes the five tests in the gap report §7 (PRD need, fills a gap, best per skill, no near-duplicate, earns its place on the retrieval gold set and bank-linking eval before and after each batch). Skipped files stay in the zips.

**Check first:** `kg/tests/test_v2_quant_upsc.py`: every F1-F11 and G1-G13 sub-area with files has ≥ 1 resource on a real skill; every Quant card in `evals/students/cards_deep_goals.yaml` has ≥ 1 linked source.

**Done when:** the test passes and T224 shows the Quant and UPSC rows with held, linked and licensed counts.

**Built (3 Dec, ext_orch):** 12 Quant sources (135 files) loaded into CS. 177 of 240 goal_quant skills have external material; 63 are listed in `/tmp/funda-ext/out/B3/quant_skill_without_external_material.txt`. 582 UPSC sources staged in `kg/upsc/ext`, which nothing serves until a graph owns UPSC. Branch `wbs/4.14-ext-combined` (9faf86ee) holds it, with question files identical to 5.27 `c96b348a`. DB checks pending: `/tmp/funda-orch-pl/DB-CHECKS-PENDING.txt`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
