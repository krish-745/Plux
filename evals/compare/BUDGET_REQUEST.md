# T090 Live Comparison Budget Request

We are asking the **tech lead** to approve a **$12.00 per-run spend cap** for one live 12-cell model comparison run across our 6 call types. Nothing runs live until you approve and fill in `evals/compare/budget.approved.yaml`.

**Sharper option:** `Sol / high` alone is about a third of the cost ($2.82). If you want to keep `Sol / high` for red-team use only (`docs/prd_v2/06-measures-and-evals.md` §6.4), the 11-cell estimate drops to **$5.88** and we ask for an **$8.00** cap instead.

## 1. Scope: 12 cells and 6 call types

- **Models and prices** (per 1M tokens, from OpenAI's pricing page as read on 19 Nov; re-check before publishing):
  - **Luna:** $0.20 in / $1.20 out
  - **Terra:** $2.00 in / $12.00 out
  - **Sol:** $4.00 in / $20.00 out
- **Efforts:** `none`, `low`, `medium`, `high` (3 models × 4 efforts = 12 cells).
- **Note on `none`:** `prototype/api/config.py` and `evals/compare/cells.py` currently accept only `low`, `medium`, `high`. Step 0 probes every `(model, effort)` pair first; any rejected pair is marked `supported: false` and reported, never silently swapped.
- **Call types (6):** `explain` (plan-change explanation), `hint` (first-step hint), `route` (chat intent router), `reply` (Plux chat turn), `side_question` (note-grounded Q&A), and `admin_digest` (cohort summary).
- **Systems compared per case:** our guided system + plain-model baseline (2 live calls per case). The no-model baseline makes 0 model calls ($0).

## 2. Token assumptions (**ESTIMATE**)

There are **no real live token numbers** in `evals/out/` yet. The saved `evals/cost_latency/run.py` summary (`evals/out/cost_latency.json`, 2026-11-17) is fake-mode only: 3 fake calls (`hint`, `explain`, `side_question`) totalling 432 input / 66 output / 0 reasoning tokens at $0.

All numbers below are **ESTIMATE** figures for **5 cases per call type × 2 live systems = 10 calls per call type per cell** (60 calls per cell, 720 calls across 12 cells). Reasoning tokens are billed at the output rate and estimated per call as: `none` = 0, `low` = 200, `medium` = 800, `high` = 2,000.

### Estimated tokens and cost by call type (**ESTIMATE**, across all 12 cells)

| Call type | In / call | Out / call | Total in (120 calls) | Total out (120 calls) | Total reasoning (120 calls) | Est. cost (12 cells) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `explain` | 700 | 180 | 84,000 | 21,600 | 90,000 | $1.4086 |
| `hint` | 450 | 120 | 54,000 | 14,400 | 90,000 | $1.2670 |
| `route` | 350 | 80 | 42,000 | 9,600 | 90,000 | $1.1890 |
| `reply` | 1,200 | 220 | 144,000 | 26,400 | 90,000 | $1.5858 |
| `side_question` | 1,500 | 250 | 180,000 | 30,000 | 90,000 | $1.7000 |
| `admin_digest` | 900 | 250 | 108,000 | 30,000 | 90,000 | $1.5512 |
| **Total (6 call types)** | **5,100** | **1,100** | **612,000** | **132,000** | **540,000** | **$8.7016** |

### Estimated tokens and cost by cell (**ESTIMATE**, 60 calls per cell)

| Model | Effort | Calls | In tokens | Out tokens | Reasoning tokens | Total tokens | Est. cost (USD) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Luna | none | 60 | 51,000 | 11,000 | 0 | 62,000 | $0.0234 |
| Luna | low | 60 | 51,000 | 11,000 | 12,000 | 74,000 | $0.0378 |
| Luna | medium | 60 | 51,000 | 11,000 | 48,000 | 110,000 | $0.0810 |
| Luna | high | 60 | 51,000 | 11,000 | 120,000 | 182,000 | $0.1674 |
| Terra | none | 60 | 51,000 | 11,000 | 0 | 62,000 | $0.2340 |
| Terra | low | 60 | 51,000 | 11,000 | 12,000 | 74,000 | $0.3780 |
| Terra | medium | 60 | 51,000 | 11,000 | 48,000 | 110,000 | $0.8100 |
| Terra | high | 60 | 51,000 | 11,000 | 120,000 | 182,000 | $1.6740 |
| Sol | none | 60 | 51,000 | 11,000 | 0 | 62,000 | $0.4240 |
| Sol | low | 60 | 51,000 | 11,000 | 12,000 | 74,000 | $0.6640 |
| Sol | medium | 60 | 51,000 | 11,000 | 48,000 | 110,000 | $1.3840 |
| Sol | high | 60 | 51,000 | 11,000 | 120,000 | 182,000 | $2.8240 |
| **Total (12 cells)** | | **720** | **612,000** | **132,000** | **540,000** | **1,284,000** | **$8.7016** |

## 3. Cap requested

- **All 12 cells:** $8.7016 estimated + 30% margin ($11.31) → **$12.00 per-run cap**.
- **Without `Sol / high` (11 cells):** $5.8776 estimated + 30% margin ($7.64) → **$8.00 per-run cap**.
- The margin covers retries (`LLM_MAX_RETRIES=2`), longer prompts, and any price drift since 19 Nov.

## 4. What the run records

Every call goes through `ModelDoor` (`prototype/api/modeldoor/door.py`) and logs:

- model ID, effort, call type, latency (`latency_ms`), and attempts;
- `input_tokens`, `output_tokens`, `reasoning_tokens`, and billed `cost_usd`;
- `cached`, `fake`, `ok`, `error`, and `finish_reason`;
- comparison report metrics per cell and call type: code-check pass rates, lift over plain model and no-model baselines, latency, cost, and any `supported: false` cells.

No prompt or reply text leaves the machine unless `FUNDA_TRACE_CONTENT=1` is set on synthetic data.

## 5. What stays fake until approval

- `LLM_FAKE=1` stays on for all local and CI evals.
- `evals/compare/budget.py` blocks live mode whenever `evals/compare/budget.approved.yaml` is missing, exceeds `per_run_cap_usd`, or omits any supported `(model, effort)` pair.
- `live_provider()` stays a stub until approval is granted. No keys are committed and no model-quality claims are made from fake runs.

## 6. Approval fields (`evals/compare/budget.approved.yaml`)

Match the schema in `evals/compare/budget.example.yaml` (and the grid limits `cell_budget.max_tokens`, `cell_budget.max_cost_usd`, `run_cap_usd` in `evals/compare/compare.example.yaml`):

```yaml
approver_role: tech lead
per_run_cap_usd: 12.00   # or 8.00 if Sol/high is excluded
approved_cells:
  - {model: <exact-luna-model-id>, effort: none}
  - {model: <exact-luna-model-id>, effort: low}
  - {model: <exact-luna-model-id>, effort: medium}
  - {model: <exact-luna-model-id>, effort: high}
  - {model: <exact-terra-model-id>, effort: none}
  - {model: <exact-terra-model-id>, effort: low}
  - {model: <exact-terra-model-id>, effort: medium}
  - {model: <exact-terra-model-id>, effort: high}
  - {model: <exact-sol-model-id>, effort: none}
  - {model: <exact-sol-model-id>, effort: low}
  - {model: <exact-sol-model-id>, effort: medium}
  - {model: <exact-sol-model-id>, effort: high}
```

## Decision (tech lead)

**Approve this budget request (`$12.00` for 12 cells, or `$8.00` for 11 cells without `Sol / high`) with exact model IDs in `budget.approved.yaml`? [ ] YES  [ ] NO**

---

*Refs: R-173 (`docs/prd_v2/05b-requirements-p1-p2.md:91`), §6.4 (`docs/prd_v2/06-measures-and-evals.md`), `prototype/api/modeldoor/door.py`, `prototype/api/config.py`, `evals/cost_latency/run.py`, `evals/out/cost_latency.json`, `evals/compare/budget.example.yaml`, `evals/compare/compare.example.yaml`.*
