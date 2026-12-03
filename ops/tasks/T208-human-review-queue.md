---
id: T208
type: task
owner: tech-pm
status: open
stream: 2
links: [T123, T190, T194, T195, T196, T179]
assigned_by: product-lead
updated: 2026-12-03
---
# T208: The human-review queue for today's data work

**Why:** Agents built and code-checked these, but by our rule only people verify, review and label. Nothing below reaches students as verified until a person signs it.

**Do** (assign reviewers; agents never fill these):
1. **T194 dated rows:** 47 public rows. Check each date and window against its official page, then set `verified_by`. The checklist is `seed/dated/REVIEW.md` on `wbs/5.23-dated-data`.
2. **T195 studio assets:** 30 planted screens, 10 AX scenarios, 20 founder cases and 57 scripts with rubrics. Do a quality review and sign off. The checklist is `bank/scripts/REVIEW.md` on `wbs/1.19-studio-assets`.
3. **T123 key changes:** 5 proposed key corrections and 3 exact replacements. Accept or reject each one. They are in `bank/receipts/t123_repairs.jsonl` on `wbs/2.11-dq-round2`, under the rows marked for review.
4. **T179 packs:** fill the empty `labels` slots in `kg/packs/*.json` on `wbs/1.20-deep-goal-packs`.
5. **T196 label sprint:** G-EDGE (50 direct prerequisite edges per programme, with 45 judged sensible) and G-TAG (18 of 20). Also the rubric labels for the κ gates (50 per task type). EVALS' label packs are on `wbs/2.20-label-packs`.
6. **T190 drafts:** a people review of the code-pass drafts before they ship as practice. This is the gate on `wbs/2.21`.

**Done when:**
- Each item has a named reviewer and a date, and the verified fields are set by people.
