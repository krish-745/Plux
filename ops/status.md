---
id: status
type: status
updated: 2026-11-10
---
# Status

The one live snapshot of where we are. Agents update it in place when a number or a stage changes; history lives in Git.

## Phase

```yaml
submission_deadline: 2026-12-06
phase: explore   # explore = research, ideas and experiments until the MVP; core = finalise and improve the product
mvp_definition: "Three students, one loop, one simulated semester (docs/product.md 10.2)"
```

In **explore**, every task is a small research piece or spike, and it ends with a written finding (an `ops/insights/` or `ops/decisions/` file) whether it worked or not. We switch to **core** when the MVP runs; both PS leads make that call.

## Workstreams

Set by D007. One owner per stream; paths in `ops/streams.yaml`; branches `wbs/<stream>.<package>-<slug>`; one Entire trail per stream. Run `scripts/overlap-check.sh` at every standup.

| WBS | Stream | Trail | Owner | Feeds | Branches | Target level | Now | Evidence for "now" |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Product and UI | [#4](https://entire.com/et/funda/-/trails/4) | product-lead | all | none yet | 3 | PRD v0.2 on main | `docs/product.md` |
| 2 | Truth (evals, KB quality) | [#5](https://entire.com/et/funda/-/trails/5) | tech-pm | 3, 4, 5, 6, 7 | none yet | 2 | Not started | T005 |
| 3 | Sources and catalogue | [#1](https://entire.com/et/funda/-/trails/1) | tech-3 | 2, 4 | `wbs/3.1-kb-ingest`, `wbs/3.2-site-scraper`, `wbs/3.3-source-registry` | 2 | KB V1 phases 0-1 done; three extractors to fold into one | T009, D001-D004, D006 |
| 4 | Graph and retrieval | [#2](https://entire.com/et/funda/-/trails/2) | eng (tech-1 or tech-2) | 2, 5, 6 | `wbs/4.1-skill-graph` | 2 | CSE (incl. AIDS) graph built; two schemas to merge | T006, D004, D005 |
| 5 | Algorithms | [#3](https://entire.com/et/funda/-/trails/3) | research (tech-1 or tech-2) | 4, 6, 7 | `wbs/5.1-research` | 2 | Planner phases 0-3 built (parse, tagging, app skeleton) | T007 |
| 6 | The Professor | [#6](https://entire.com/et/funda/-/trails/6) | tech-lead | 2, 3, 4, 7 | none yet | 2 | One wrapper exists in `kb/` | T008 |
| 7 | Runtime and platform | [#7](https://entire.com/et/funda/-/trails/7) | tech-3 (from about 17 Nov) | 1, 2 | none yet | 1 | Not started | D007 |

## Ambition levels

Pick a level per stream on purpose. The mistake is mixing them: polishing motion (level 3) while the basics still sometimes break (level 1).

| Level | Name | What it means here | Mindset | You know you're here when |
| --- | --- | --- | --- | --- |
| 1 | Floor | [#4](https://entire.com/et/funda/-/trails/4) | Meets every PS requirement and runs on a clean machine | **Make it work.** Cut anything not required; boring tech; no polish | `docker compose up` works, the core journey runs for one goal, every hard-constraint box is ticked |
| 2 | Contender | [#5](https://entire.com/et/funda/-/trails/5) | Correct and evidenced; a judge can't find a hole | **Make it right.** Evals, sources, edge cases, real student evidence behind every feature | Evals green on all profiles; 20+ coded interviews; every fact traceable |
| 3 | Winner | [#1](https://entire.com/et/funda/-/trails/1) | One memorable moment per rubric line; the story lands in 4 minutes | **Make it unforgettable.** Taste, motion, narrative; ruthless editing of the demo | Strangers remember a specific moment a day later; a usability test with 5+ students is smooth |
| 4 | Beyond | [#2](https://entire.com/et/funda/-/trails/2) | Adobe could imagine piloting it | **Make it matter.** Distribution, fit, a credible next step | A judge asks "what would it take to run this with real students?" |

## Counts

| What | Count |
| --- | --- |
| Interviews coded | 0 |
| Survey responses | 0 |

## Open questions

| Question | Owner |
| --- | --- |
| Role, areas and first task for tech-1 (joined 2026-11-09 as "Tech") | product-lead |
| Role, areas and first task for tech-2 (joined 2026-11-10 as "Tech") | product-lead |
| Role, areas and first task for tech-3 (joined 2026-11-10 as "Tech"; says web scraping, personalisation, knowledge base) | product-lead |
