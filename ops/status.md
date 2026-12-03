---
id: status
type: status
updated: 2026-11-10
---
# Status

The one live snapshot of where we are. Agents update it in place when a number or a stage changes; history lives in Git.

## Knowledge graph data decision

On 2026-12-03, the product lead confirmed that all data for the final product knowledge graph has already been obtained and no more data will be collected. Continue knowledge graph and deep-goal work with the available data; do not wait for T124, a new approved source list, or further collection. Existing source, licence and privacy restrictions still apply. See T034 and T041.

## Phase

```yaml
submission_deadline: 2026-12-06
phase: explore   # explore = research, ideas and experiments until the MVP; core = finalise and improve the product
mvp_definition:  # the team sets this
```

In **explore**, every task is a small research piece or spike, and it ends with a written finding (an `ops/insights/` or `ops/decisions/` file) whether it worked or not. We switch to **core** when the MVP runs; both PS leads make that call.

## Workstreams

Not set yet. One owner per stream, with the streams it feeds.

| Stream | Owner | Feeds | Target level | Now | Evidence for "now" |
| --- | --- | --- | --- | --- | --- |
| Knowledge base (T001) | tech-3 | diagnose, plan, tutor, practice | 2 | Phases 0-1 done, 2-3 in progress | `ops/tasks/T001-kb-v1.md`, `ops/decisions/D001-kb-v1-stack.md` |

## Ambition levels

Pick a level per stream on purpose. The mistake is mixing them: polishing motion (level 3) while the basics still sometimes break (level 1).

| Level | Name | What it means here | Mindset | You know you're here when |
| --- | --- | --- | --- | --- |
| 1 | Floor | Meets every PS requirement and runs on a clean machine | **Make it work.** Cut anything not required; boring tech; no polish | `docker compose up` works, the core journey runs for one goal, every hard-constraint box is ticked |
| 2 | Contender | Correct and evidenced; a judge can't find a hole | **Make it right.** Evals, sources, edge cases, real student evidence behind every feature | Evals green on all profiles; 20+ coded interviews; every fact traceable |
| 3 | Winner | One memorable moment per rubric line; the story lands in 4 minutes | **Make it unforgettable.** Taste, motion, narrative; ruthless editing of the demo | Strangers remember a specific moment a day later; a usability test with 5+ students is smooth |
| 4 | Beyond | Adobe could imagine piloting it | **Make it matter.** Distribution, fit, a credible next step | A judge asks "what would it take to run this with real students?" |

## Counts

| What | Count |
| --- | --- |
| Interviews coded | 0 |
| Survey responses | 0 |

## Open questions

| Question | Owner |
| --- | --- |
| D007 reverted D006: every scanned page (exam papers too) goes to Datalab. Confirm the privacy trade-off | tech lead |
| Role, areas and first task for tech-1 (joined 2026-11-09 as "Tech") | product-lead |
| Role, areas and first task for tech-2 (joined 2026-11-10 as "Tech") | product-lead |
| Role, areas and first task for tech-3 (joined 2026-11-10 as "Tech"; says web scraping, personalisation, knowledge base) | product-lead |
