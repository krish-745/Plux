---
id: I-p11-a1-baseline
date: 2026-11-17
stream: 2
by: tech-pm
step: prototype 1.1, A1 (R0 repair and baseline)
---

# Prototype 1.1 A1: the baseline after the 4.1 re-sync

## What changed

- `kb/`, `kg/` and `pipeline/` synced from `wbs/4.1-knowledge-graphs` at e05d5a84 (adds migration 009, slots and L-T-P-C).
- `prototype/api/db.py` loads all five graphs in order: `common`, `cs`, `me`, `founder`, `design`. Each is loaded in its own transaction on first start. A reset drops the volume (`up.sh reset`).
- `tenacity==9.2.1` is in the api lock.
- `experiments/prototype_1/llm_openrouter.py` is left out of the api image. Nothing in the image imports it.

## Fresh volume: all five graphs load

`up.sh reset` then `up.sh`: the stack starts and the API reports healthy. Nodes per graph: common 4,127, cs 13,579, me 3,685, founder 301, design 193.

| Graph | Questions | Gradable (have an answer) | Notes | Resources | Skills | `needs` edges |
| --- | --- | --- | --- | --- | --- | --- |
| common | 2,362 | 1,670 | 981 | 0 | 412 | 0 |
| cs | 1,746 | 1,746 | 926 | 8,183 | 1,782 | 2,728 |
| me | 801 | 0 | 1,475 | 0 | 1,019 | 0 |
| founder | 0 | 0 | 0 | 179 | 69 | 69 |
| design | 0 | 0 | 0 | 98 | 71 | 71 |

What this means:
- **Founder and Design have no gradable questions.** Their goals can be planned, but the check can't test them. Onboarding should treat them as mapped for planning and say plainly that there's nothing to check yet.
- **ME has 801 questions and none with an answer.** An ME student can't be checked on ME topics until tech-1's answers land.

## Tests and evals

- `pytest prototype/api/tests`: 38 passed. Earlier failures came from parallel runs sharing `funda_test`. `P1_TEST_DB` now gives each run its own database.
- `python -m evals.onboarding` (cap 8, 63 students), run twice with the seed fix: the two runs are identical. 42 of 63 students had an unmapped goal swapped. Questions max 8. Every first week fits the student's hours.
- **E1 depends on which graph the planner reads.** The first baseline (RMSE 0.2529 with the check vs 0.2547 without, 0.7% better) read a stale git-ignored `experiments/kg/base`. On the current graph (`kg/cs`, the same data Postgres holds), disk and Postgres agree exactly: **0.2478 with the check vs 0.2434 without, so the check is 1.8% worse than no check** on the topics it asked. On every topic of the subject: 0.2348 vs 0.2383 (1.5% better). The bar is 20%. This is the baseline B2 and later steps compare against.
- A fresh clone has no `experiments/kg/base`. With `P1_KG_FROM_PG` on (the default), the app and the evals read only Postgres, so this stale-copy trap can't happen there.

## Embeddings with only the PS's variables

One real call each, through LiteLLM, with only `LLM_API_KEY` set (no `LLM_API_BASE`; the provider is OpenRouter):
- `openrouter/openai/text-embedding-3-small`: works, 1,536 dimensions.
- `openrouter/openai/text-embedding-3-large` with `dimensions=256`: works, so the R7b sweep's cut sizes are available on the same key.

So `EMBEDDING_MODEL` plus the judge's `LLM_API_KEY` is enough. No second key is needed. The choice of model stays with the tech lead (R7c).

## The tested model

The prototype was tested with `LLM_MODEL=openrouter/openai/gpt-6-luna`. The README names it.
