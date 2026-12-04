---
id: T237
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: [T179, T213, T214, T217, T218, T230, T033, T194, T185, T193, T110, T101]
feeds: [2, 4, 5, 6]
assigned_by: tech-3 (proposed; tech lead confirms)
updated: 2026-12-04
---
# T237: Land the data branches on the base

**Why:** Most of the V2 data is already built, but it sits on branches. The base (`wbs/6.4-unified-backend`, 903d4263) still serves only six goals. It has no goal packs, no UPSC material, and no outside material for ME, Econ or common (`kg_resources` is 0 for all three). It has no NPTEL catalogue and no dated exam data. Until these land, the app can't show any of it, and the Data and KB score (15%) only sees what's on the base. This ticket is the checklist. Each line already has its own ticket and owner; nothing new is built here.

**What's waiting, and where (checked 4 Dec across all 245 branches):**

| Data | Branch | Ticket |
| --- | --- | --- |
| Goal packs for Quant, UPSC, MS, GATE, Designer and Founder (`kg/packs/*.json`, 16 notes) | `wbs/1.20-deep-goal-packs` | T179 |
| UPSC sources: 582 rows in 26 sub-areas (`kg/upsc/ext`); ME 27, Econ 71 and common 45 outside sources; Quant links and the v56 bank recut | `wbs/4.14-ext-combined` | T213, T214, T217 |
| Answer keys for 1,603 held items (ME and Econ past papers) | release overlay | T230 |
| NPTEL catalogue: 1,054 courses, 216 matched to our courses (`seed/rules/online_course.jsonl`, `online_match.jsonl`) | `wbs/3.6-rules-tables` | T033 |
| Dated data: GATE 2027 dates, the NPTEL enrolment window, scholarships, projects (`seed/dated/`) | `wbs/5.23-dated-data` | T194 |
| Quant formats (`engine/data/goal_quant_formats.yaml`) | `wbs/5.36-quant-formats` | T218 |
| GATE mock forms 1 to 3 (`bank/mocks/out/gate_form_*.json`) | `codex/prd-v2-*` branches | T193, T110 |
| 136 profiles (the base has 64) | `wbs/2.17-profile-set`, `wbs/5.35-t185-cohort-loader` | T185 |

**Do:**
1. At the 17:00 or 22:00 window, take these in the table's order. Packs and outside material go first, because the UPSC, Quant and GATE goals read them.
2. For each one, run its own ticket's "Done when" check on the base after the merge.
3. Write a one-line result under each ticket, then tick the line here.

**Check (run on the base after each window):**
```
for p in kg/packs/quant.json kg/packs/upsc.json kg/packs/gate.json kg/upsc/ext/sources.json \
         kg/me/ext/sources.json kg/econ/ext/sources.json seed/rules/online_course.jsonl \
         seed/dated/exams.jsonl engine/data/goal_quant_formats.yaml bank/mocks/out/gate_form_1.json; do
  git cat-file -e origin/wbs/6.4-unified-backend:$p 2>/dev/null && echo "ok  $p" || echo "MISSING  $p"; done
```

**Done when:** the check prints no MISSING line, `kg_resources` on the base is non-zero for me, econ and common, and the base has 100 or more profiles.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
