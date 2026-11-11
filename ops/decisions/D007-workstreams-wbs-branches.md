---
id: D007
type: decision
date: 2026-11-11
owner: product-lead
status: agreed
evidence: docs/product.md section 9; branch audit in ops/handoffs/2026-11-11-product-lead-branch-reorg.md
---

# D007: Seven streams, WBS branches, one trail per stream

**Problem.** On 2026-11-11 four branches were building the knowledge base in parallel (two graph schemas, three course extractors, three source lists) while no one owned the planner, mastery, the Professor, the runtime or the UI.

## Streams

Every path and artefact belongs to exactly one stream (`ops/streams.yaml`). Others may read it, never edit it; they file a task to its owner.

| WBS | Stream | Owner | Owns |
| --- | --- | --- | --- |
| 1 | Product and UI | product-lead | Research, features, priorities, design, all frontend code |
| 2 | Truth | tech-pm | Every eval and gold set, the knowledge-base quality gate, schema review, ops hygiene |
| 3 | Sources and catalogue | tech-3 | Raw data, licences, the one source registry, OCR and extraction, courses, rules, minors, calendar |
| 4 | Graph and retrieval | tech-1 | Skill-graph schema, skill-to-card links, question and note links, chunks, embeddings, AGE and pgvector, retrieval API |
| 5 | Algorithms | tech-2 | Rule checker, planner, diagnostic, mastery model, next step, adaptation, forecast, the Fork |
| 6 | The Professor | tech-lead | The one LLM gateway, conversation, memory, context per call, lesson generation, open-answer grading, guardrails |
| 7 | Runtime and platform | stream 3's owner from about 17 Nov | API, shared records, events, Board runtime, admin, time machine, Docker, egress test, CI |

Seams: stream 3 writes rules as data and stream 5 checks them. Stream 4 owns the schema and stream 2 reviews it. Stream 2 owns gold sets; each stream owns its unit tests. Stream 6 owns the only LLM wrapper. One Postgres: stream 7 runs it, streams 3 and 4 own their tables.

Reporting: tech-pm reports to product-lead. Research and the engineers report to tech-lead. tech-pm gates on evals, tech-lead on architecture, product-lead on what gets built.

## Branches

- Name: `wbs/<stream>.<package>-<slug>`, for example `wbs/4.2-retrieval-api`. One work package per branch, one stream per branch.
- Before a new branch, run `scripts/overlap-check.sh`. It fails when two open branches touch the same stream's paths.
- Old names were archived as tags `archive/2026-11-11/<old-name>`; nothing was lost.

## Entire

- One project trail per stream. Every `wbs/` branch is linked to its stream's trail as a change.
- tech-pm posts eval results on a change as `entire trail finding`. A regression finding blocks the merge; who merges and how is in D008 (until Entire's gates are switched on, that block is a convention).
- Decisions go to `ops/decisions/` and to the brain with `entire brain remember "<one sentence> (Dxxx)" --path <category.sub.type>`.
- Agents start with `entire brain brief "<task>" --json` and `entire trail show` for their stream.
