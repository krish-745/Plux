---
id: T145
type: task
owner: tech-pm
status: doing
stream: 2
approver: product-lead
replaces: [T092]
links: [T109]
assigned_by: product-lead
updated: 2026-12-04
---
# T145: Judge calibration with human labels

**Why:** T090's judge has no labels, so it can't score anything. PRD §6.3 needs κ ≥ 0.6 on about 50 labelled replies per judged type.

**Do:**
1. The product lead and the team label about 50 replies per judged type. People do it, not agents.
2. Tech-pm runs the κ check with T090's judge sheet.
3. Open answers stay code-marked (E8). The judge never grades them.
4. Live comparison runs need the tech lead's approval (N4).

**Done when:**
- κ is recorded per type, and the judge counts only where κ ≥ 0.6.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T092 (kept for history, marked superseded).

**Note 2026-12-03 (product lead):** reassigned to tech-pm, with the product lead approving. The packs are ready; see the note in [T196](T196-human-label-sprint.md).

**Note 2026-12-04 (tech-pm), status → doing:** Joint labels done (T196). **Asked of the product lead:** label the T145 and Plux packs once more on your own, without looking (`python -m evals.labels.review --rater product-lead`, `wbs/2.30-label-review`, about 10 minutes). κ can then be scored.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (tech-pm):** The product lead's independent pass is done on the T145 pack and the Plux sets (65 items, labelled without seeing tech-pm's answers). Raw agreement with tech-pm's labels: T145 pilot 15 of 18, guard 13 of 26 (50%, the weak spot: 15 allow / 11 block by the product lead), help copy 1 of 1, Hindi 2 of 2, side-span 17 of 18; 48 of 65 overall (74%). **κ is not scored:** the scorer needs at least 50 items per type and the largest set has 26, so every κ is null and no gate can be called from these. Guard needs more items or a rubric look; held-out answers stay sealed and untouched. An earlier bulk first-choice file from the product-lead handle was set aside (not used) before this pass.

**Note 2026-12-05 (tech-pm orchestrator):** Left: kappa still unscored (needs 50+ items per type; guard agreement 50%). Waits on: product lead for more labels, or a smaller-n decision.
