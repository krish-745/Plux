---
id: T190
type: task
owner: tech-pm
status: done
stream: 2
approver: tech-1
links: [T103, T110, T196]
assigned_by: product-lead
updated: 2026-12-04
---
# T190: Review the learning-loop question drafts

**Why:** Merge-7 keeps about 500 question drafts from `codex/prd-v2-learning-loop` out of the shipped bank until people review them.

**Do:**
1. Codex lanes run the code checks first (key, format, duplicates against v37, source) and sort drafts into pass, fix and drop.
2. People review the passing drafts in batches; each item records a reviewer handle and a verdict.
3. Reviewed items enter the stream 4 release as candidates ([T103](T103-one-stream-4-release-on-the-base.md)); tech-1 signs.

**Done when:**
- Every draft has a code verdict and, if kept, a person's verdict; kept items are in the release with trust set to match.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/4.4-learning-loop-review`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note 2026-12-03 (tech-pm):** Reminder for the **product lead** and tech-1: the roughly 500 learning-loop question drafts are still unreviewed. They stay out of the bank until people review them (Merge-7), and T110 can't close the learning-loop decision until then.

**Note 2026-12-03 (tech-pm), updates my reminder above:** under DECISIONS Merge-8 (tech lead, 2 Dec), machine-checked generated questions now enter the bank tagged `trust = machine-checked`, so they no longer wait outside it. The human review still matters: it is what moves them up to reviewed trust. **Product lead** and tech-1: please schedule it.

**Note 2026-12-03 (product lead):** reassigned to tech-pm for the people review. The code checks, blinded review pack and ship gate are built (`wbs/2.21-t190-draft-checks` a89ecb21). The stream 4 sign-off on 3 Dec allows only code-pass drafts, as practice, never proof, after people review them. See [T196](T196-human-label-sprint.md).

**Note 2026-12-04 (tech-pm), status → done:** People review done: all 494 drafts reviewed jointly by tech-pm and the product lead, 406 approved as practice and 88 rejected (`wbs/2.30-label-review`, `evals/t190/out/ship`). Left for the release owner, **tech-1**: load the 406 into the next bank release with trust set to match. That step isn't a people task, so it moves to tech-1 and this task closes.
