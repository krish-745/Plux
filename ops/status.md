---
id: status
type: status
updated: 2026-11-17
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
| 1 | Product and UI | [#4](https://entire.com/et/funda/-/trails/4) | product-lead | all | `wbs/1.1-ui-prototype` | 3 | PRD v0.2 on main | `docs/product.md` |
| 2 | Truth (evals, KB quality) | [#5](https://entire.com/et/funda/-/trails/5) | tech-pm | 3, 4, 5, 6, 7 | `wbs/2.1-synthetic-profiles`, `wbs/2.2-harness` | 2 | T005 done: harness, events.yaml, 63 students, simulator X00, first CSE quality report (I-404). Next: gold sets (T012), trail findings (T013, blocked on access) | T005, I-404 |
| 3 | Sources and catalogue | [#1](https://entire.com/et/funda/-/trails/1) | tech-3 | 2, 4 | `wbs/3.1-kb-ingest`, `wbs/3.2-site-scraper`, `wbs/3.3-source-registry` | 2 | KB V1 phases 0-1 done; three extractors to fold into one | T009, D003-D004 |
| 4 | Graph and retrieval | [#2](https://entire.com/et/funda/-/trails/2) | tech-1 | 2, 5, 6 | `wbs/4.1-skill-graph` | 2 | CSE (incl. AIDS) graph built; two schemas to merge. ME graph started: D014 agreed; parts 1, 3, 4 built on the branch | T006, T015, D004, D013, D014 |
| 5 | Algorithms | [#3](https://entire.com/et/funda/-/trails/3) | tech-2 | 4, 6, 7 | `wbs/5.1-research` | 2 | Planner phases 0-3 built (parse, tagging, app skeleton) | T007 |
| 6 | The Professor | [#6](https://entire.com/et/funda/-/trails/6) | tech-lead | 2, 3, 4, 7 | none yet | 2 | One wrapper exists in `kb/` | T008 |
| 7 | Runtime and platform | [#7](https://entire.com/et/funda/-/trails/7) | tech-3 (from about 17 Nov) | 1, 2 | none yet | 1 | Not started | D007 |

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
| Agree D008 (how ideas reach the PRD, who merges): product-lead said yes 2026-11-12 | tech-lead |
| Who owns `pipeline/` (31 files on `wbs/4.1-skill-graph`, no stream in `ops/streams.yaml`)? And should `wbs/3.1-kb-ingest` merge before `wbs/4.1`, which copies its `kb/` files? | tech-lead |
| Card list (PRD Appendix A). Default: 37 listed, about 35 after two cuts. Other choice: dropping Working in a design tool, Networks, Picking a segment, Getting users and Statistics leaves 32, near the PS's 20 to 30, with thinner journeys. Stream 2's `evals/students/cards.yaml` and stream 5's card sample follow this list | product-lead, tech-lead |
| AI engineer as its own journey. Default: yes, sharing 7 cards with Software engineer. Other choice: folding it in removes the cheapest explore-then-converge demo | product-lead, tech-lead |
| Which 12 cards go deep on the Board. Default: the list in PRD 10.1 (SCP-13) | product-lead |
| Medium evidence earns half points. Default: yes. Other choice: the prototype pays 10 either way | product-lead, tech-lead |
| Mock rounds in the MVP. Default: text-based, rubric-scored. Other choice: leaving them out weakens the PS's placement-readiness example | product-lead, tech-lead |
| Cut-offs for strong and medium grades. Default: set from the institute's grading scale | product-lead, tech-lead |
| Build-order dates. Default: PRD 10.2 slices (17 Nov, 23 Nov, 29 Nov, 4 Dec) | product-lead, tech-lead |
| Where Board answers are checked: the prototype works them out in browser TypeScript, which grading and the leak check can't trust. Default: grade on the server, the browser only draws (T008 note, ProfessorTurn_v1 Q10) | tech-lead, product-lead |
| The ME OCR (T015 part 9) sends exam papers and solutions to Datalab, against the CLAUDE.md never-list. tech-1 overrides it, as was done for CSE. Default: go ahead with Datalab. Other choice: ME text from local extraction only, with thinner coverage | product-lead, tech-lead |
| Goal nodes for ME: should ME get goals, and which? None are built until this is decided (T015) | product-lead |
| `scripts/anonymity-check.sh` fails on `Co-Authored-By` lines in old commits on main (`a83367c`, `2d61429`, `22cfc8d`, `9ba7ecf`, `01cada0`). Clearing them means rewriting main's history before a submission push | tech-lead |
| One-day build (2026-12-01): who takes T033 (minor and rule tables)? It blocks two of Adobe's eight cases, and T044 waits on it. Default: stays with tech-3, after the agent skeleton. Other choice: move it to tech-1 | product-lead, tech-lead |
| One-day build cut list: the Board and trail rows (R-037, R-043, R-044, R-045) are in nobody's day. Default: the demo shows the MVP 1.1 screens. Other choice: add a person to them today from `wbs/1.3-holo-card`. Ladder drops first: voice, then S3 memory, then talk and roleplay lanes. tech-pm restates this at W2 (21:00) | product-lead, tech-lead |
| One-day build: the Advanced-level conflict in T045 | tech-lead |
| T090 live model comparison: approve a spend cap? $8 for 11 cells (Sol/high kept for red-team only) or $12 for all 12; estimates only. Detail: `evals/compare/BUDGET_REQUEST.md` on `wbs/2.8-t090-judge-compare`. Nothing runs live without this yes | tech-lead |
| T054 base merge: keep the R-039 figure filter? It hides 1,093 questions that mention a figure and adds 4 prototype test failures on `wbs/4.1-base-reconcile` (`e9a6d702`). Default: hold that merge until this is decided; the base stays at `38d630cd`. Other choice: merge it, and change those 4 tests to expect fewer subjects | product-lead, tech-lead |
| T054: which backend is active, `wbs/6.4-unified-backend` / `6.6-backend-base` (`247c83ca`) or the prototype API? It unblocks T056, T059 and T062. Default: the prototype API on `38d630cd` until you choose | tech-lead (with tech-3) |
| A Mechanical student with a software goal (the PRD lead student, and the first persona in PS Appendix A). D016 says she is served from the CSE skill pool, but the prototype 1.1 plan listed that case as empty and plans her degree on CSE courses until the one-world-per-programme step (C0). Default, for speed: C0 stays after core and the demo leads with a CSE student. Other choice: bring C0 into the 29 Nov slice, about 2 days in stream 5 `make_world`. Also open from D016: which CS courses a non-CS student may register for. Detail: `docs/architecture/prototype-1-1-part8-review-and-revised-order.md` point 7b, on `wbs/2.5-prototype-1-1` | product-lead, tech-lead, with tech-2 |
