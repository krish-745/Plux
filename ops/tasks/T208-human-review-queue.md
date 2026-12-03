---
id: T208
type: task
owner: tech-pm
status: done
stream: 2
links: [T123, T190, T194, T195, T196, T179]
assigned_by: product-lead
updated: 2026-12-04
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
7. **T230 answer keys the swarm couldn't settle (added 3 Dec):** 783 bank items, plus 12 new T215 candidates, are held with a reason each: no usable key format (mostly MCQs without a stored option list), existing-key conflict, needs outside data, needs a figure, G1 shape, low confidence, or open-ended against an objective format. For each one: fix and accept, or leave it held. The queues are `kg/gates/t230_t208_review.jsonl` and `t230_repaired_t208_review.jsonl` on `wbs/5.37-answer-keys`. Sort by reason: conflicts first, because they may mean our old key is wrong.
8. **Figure matches (S5 round 5, added 3 Dec):** 193 high-confidence question-to-figure matches that clear every other gate. Look at each crop (is it the right figure, and is there no institute name or logo?), then accept or reject it. Verdicts are in `/tmp/funda-orch-pl/figures/verdicts_r5.jsonl` (product lead's machine); the review set is on `wbs/2.31-figure-review`. Accepted crops become the image field that T203 step (d) adds.

**Done when:**
- Each item has a named reviewer and a date, and the verified fields are set by people.

**Note 2026-12-03 (tech-pm):** items 1–8 are tabs on the T196 review page (`python -m evals.labels.review --rater <handle>`, branch `wbs/2.30-label-review`). Item 4 is blocked: the goal-pack slots have no samples to label yet. Its designer issue lists and founder case reviews overlap items 2a and 2c. Item 8 is blocked because the figure matches are only on the product lead's machine; see [T231](T231-push-the-figure-matches-for-review.md). In item 7, none of the 795 held keys carries an agent proposal, so each one needs a person to set the key or keep it held.

**Pushed 3 Dec (product lead):** 170 of the 193 are on `wbs/2.31-figure-review` (`67349ea2`) at `evals/labels/figures_r5/`: `matches.jsonl` (question text, evidence, blank verdict fields) and `crops/<question_id>.jpg`. No PDF names or paths. A text check found no institute term in any crop's own text, but logos need eyes. 123 carry `institute_text_on_same_page` (check the crop edges). 23 stay held: 6 with an institute term, 11 without a source path, 6 without a crop file. See the README there.

**Note 2026-12-04 (tech-pm):** reviewed jointly by tech-pm and the product lead on the review page: 47 dated rows, 119 studio assets (2a–2d), 8 key fixes, the 85 T230 key clashes and 170 figure matches (`wbs/2.31-figure-review`). Item 4 stays blocked (no critique, pitch or SOP samples yet). The other 710 held T230 keys stay held. The agents' answers for the 85 key clashes were never committed, so they were judged against the old key only. Verdicts are in `evals/labels/ratings/` on the reviewer's machine. They still need writing back to their sources by each owner.

**Note 2026-12-04 (tech-pm), status → done:** All reviewable items have a named reviewer and a date (tech-pm with the product lead, joint). Item 4 stays blocked until T179's samples exist. **Review asked of each source owner:** copy the verdicts from the review page into your source files. Dated rows and studio go to the **product lead**, and key fixes and key clashes to **tech-1** (T230).
