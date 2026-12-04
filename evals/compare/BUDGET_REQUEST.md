# T090 Live Comparison Budget Request

We are asking the **tech lead** to approve an **$8.00 per-run spend cap** for one live **11-cell** model comparison run (excluding `Sol / high`, which `docs/prd_v2/06-measures-and-evals.md` §6.4 reserves for red-team use only) across our 6 call types plus Step 0 probes. Nothing runs live until you approve and fill in `evals/compare/budget.approved.yaml`.

**12-cell option:** If you want to include `Sol / high` ($2.8306 alone) in this benchmark as well, the 12-cell estimate rises to **$8.7221** (+30% margin = **$11.34**) and the cap is **$12.00**.

## 1. Scope: 12-cell grid (11 cells by default) and 6 call types

- **Models and prices** (per 1M tokens, from OpenAI's pricing page as read on 19 Nov; re-check before publishing):
  - **Luna:** $0.20 in / $1.20 out
  - **Terra:** $2.00 in / $12.00 out
  - **Sol:** $4.00 in / $20.00 out
- **Grid:** {Luna, Terra, Sol} × {`none`, `low`, `medium`, `high`} = 12 cells (`R-173`). Default ask runs **11 cells** (excludes `Sol / high` per §6.4).
- **Note on `none`:** `evals/compare/cells.py` accepts `none`, `low`, `medium`, `high`; the door (`prototype/api/config.py`, EFFORTS) knows only low/medium/high, so `none` means no effort is sent. Step 0 probes every cell in scope first (1 probe per cell); any rejected `(model, effort)` pair — including `none` where unsupported — is marked `supported: false` and reported, never silently swapped.
- **Call types (6):** `explain` (plan-change explanation), `hint` (first-step hint), `route` (chat intent router), `reply` (Plux chat turn), `side_question` (note-grounded Q&A), and `admin_digest` (cohort summary).
- **Systems compared per case:** our guided system + plain-model baseline (2 live calls per case). The no-model baseline makes 0 model calls ($0).

## 2. Token assumptions (**ESTIMATE**)

There are **no real live token numbers** in `evals/out/` yet. The saved `evals/cost_latency/run.py` summary (`evals/out/cost_latency.json`, 2026-11-17) is fake-mode only: 3 fake calls (`hint`, `explain`, `side_question`) totalling 432 input / 66 output / 0 reasoning tokens at $0.

All numbers below are **ESTIMATE** figures for **5 cases per call type × 2 live systems = 10 eval calls per call type per cell** (60 eval calls/cell) **plus 1 Step 0 probe per cell** (61 calls/cell; **671 calls** for the default 11-cell run, or **732 calls** for the 12-cell option). **Step 0 probes share the same per-run cap.**

Reasoning tokens are billed at the output rate and estimated per call as:
- Eval calls: `none` = 0, `low` = 200, `medium` = 800, `high` = 2,000.
- Step 0 probe calls (`50` in / `20` visible out): `none` = 0, `low` = 50, `medium` = 150, `high` = 300.

### Estimated tokens and cost by call type + probes (**ESTIMATE**, default 11 cells, 671 calls)

| Call type | Calls | In / call | Out / call | Total in | Total out | Total reasoning | Est. cost (11 cells) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `explain` | 110 | 700 | 180 | 77,000 | 19,800 | 70,000 | $0.9446 |
| `hint` | 110 | 450 | 120 | 49,500 | 13,200 | 70,000 | $0.8250 |
| `route` | 110 | 350 | 80 | 38,500 | 8,800 | 70,000 | $0.7590 |
| `reply` | 110 | 1,200 | 220 | 132,000 | 24,200 | 70,000 | $1.0938 |
| `side_question` | 110 | 1,500 | 250 | 165,000 | 27,500 | 70,000 | $1.1900 |
| `admin_digest` | 110 | 900 | 250 | 99,000 | 27,500 | 70,000 | $1.0652 |
| `step0_probe` | 11 | 50 | 20 | 550 | 220 | 1,200 | $0.0139 |
| **Total (11 cells, default)** | **671** | | | **561,550** | **121,220** | **421,200** | **$5.8915** |

### Estimated tokens and cost by cell (**ESTIMATE**, 60 eval calls + 1 Step 0 probe = 61 calls per cell)

| Model | Effort | Calls | In tokens | Out tokens | Reasoning tokens | Total tokens | Est. cost (USD) | Scope |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Luna | none | 61 | 51,050 | 11,020 | 0 | 62,070 | $0.0234 | default |
| Luna | low | 61 | 51,050 | 11,020 | 12,050 | 74,120 | $0.0379 | default |
| Luna | medium | 61 | 51,050 | 11,020 | 48,150 | 110,220 | $0.0812 | default |
| Luna | high | 61 | 51,050 | 11,020 | 120,300 | 182,370 | $0.1678 | default |
| Terra | none | 61 | 51,050 | 11,020 | 0 | 62,070 | $0.2343 | default |
| Terra | low | 61 | 51,050 | 11,020 | 12,050 | 74,120 | $0.3789 | default |
| Terra | medium | 61 | 51,050 | 11,020 | 48,150 | 110,220 | $0.8121 | default |
| Terra | high | 61 | 51,050 | 11,020 | 120,300 | 182,370 | $1.6779 | default |
| Sol | none | 61 | 51,050 | 11,020 | 0 | 62,070 | $0.4246 | default |
| Sol | low | 61 | 51,050 | 11,020 | 12,050 | 74,120 | $0.6656 | default |
| Sol | medium | 61 | 51,050 | 11,020 | 48,150 | 110,220 | $1.3876 | default |
| **Subtotal (11 cells, default)** | | **671** | **561,550** | **121,220** | **421,200** | **1,103,970** | **$5.8915** | **main ask** |
| Sol | high | 61 | 51,050 | 11,020 | 120,300 | 182,370 | $2.8306 | optional (red-team only) |
| **Total (12 cells, optional)** | | **732** | **612,600** | **132,240** | **541,500** | **1,286,340** | **$8.7221** | **option** |

## 3. Cap requested

- **Default ask (11 cells, excl. `Sol / high`):** $5.8915 estimated (incl. 11 Step 0 probes at $0.0139) + 30% margin ($7.66) → **$8.00 per-run cap**.
- **Optional (all 12 cells, incl. `Sol / high`):** $8.7221 estimated (incl. 12 Step 0 probes at $0.0205) + 30% margin ($11.34) → **$12.00 per-run cap**.
- Step 0 probes share this per-run cap. The 30% margin covers retries (`LLM_MAX_RETRIES=2`), longer prompts, and any price drift since 19 Nov.

## 4. What the run records

Every call goes through `ModelDoor` (`prototype/api/modeldoor/door.py`) and logs:

- model ID, effort, call type, latency (`latency_ms`), and attempts;
- `input_tokens`, `output_tokens`, `reasoning_tokens`, and billed `cost_usd`;
- `cached`, `fake`, `ok`, `error`, and `finish_reason`;
- comparison report metrics per cell and call type: code-check pass rates, lift over plain model and no-model baselines, latency, cost, and any `supported: false` cells.

`FUNDA_TRACE_CONTENT=1` controls **telemetry (Langfuse trace) content only** — when off, traces store sizes rather than prompt or reply text. Live provider calls still send the synthetic prompts to the model provider regardless of that flag.

## 5. What stays fake until approval

- `LLM_FAKE=1` stays on for all local and CI evals.
- `evals/compare/budget.py` blocks live mode whenever `evals/compare/budget.approved.yaml` is missing, `run_cap_usd` exceeds `per_run_cap_usd`, or any `supported: true` `(model, effort)` pair is omitted from `approved_cells`.
- `live_provider()` stays a stub until approval is granted. No keys are committed and no model-quality claims are made from fake runs.

## 6. Approval template (to be filled by the tech lead)

The template below matches `evals/compare/budget.example.yaml`, `evals/compare/budget.py`, and `evals/compare/cells.py` (with equal per-cell limits `cell_budget.max_tokens`, `cell_budget.max_cost_usd`, and `run_cap_usd` in `evals/compare/compare.example.yaml`).

**Important:** `<exact-luna-model-id>`, `<exact-terra-model-id>`, and `<exact-sol-model-id>` are **placeholders** — the tech lead must replace them with the exact approved provider model IDs in `evals/compare/budget.approved.yaml`. `budget.py` checks every `supported: true` cell against `approved_cells`; `none` cells stay `supported: false` in the grid unless `prototype/api/config.py` and Step 0 confirm support (if enabled, add those `effort: none` entries here).

```yaml
# To be filled by the tech lead and saved as evals/compare/budget.approved.yaml
approver_role: tech lead
per_run_cap_usd: 8.00    # default 11-cell cap (set 12.00 to include Sol/high)
approved_cells:
  # Replace placeholders below with exact approved provider model IDs.
  # List every supported: true (model, effort) pair. Add effort: none rows only if supported.
  - {model: <exact-luna-model-id>, effort: low}
  - {model: <exact-luna-model-id>, effort: medium}
  - {model: <exact-luna-model-id>, effort: high}
  - {model: <exact-terra-model-id>, effort: low}
  - {model: <exact-terra-model-id>, effort: medium}
  - {model: <exact-terra-model-id>, effort: high}
  - {model: <exact-sol-model-id>, effort: low}
  - {model: <exact-sol-model-id>, effort: medium}
  # Optional 12-cell run only (excluded by default per 06 s6.4):
  # - {model: <exact-sol-model-id>, effort: high}
```

## Decision (tech lead)

**Approve the default 11-cell budget (`$8.00` cap, excl. `Sol / high`), or the 12-cell option (`$12.00` cap), with exact model IDs filled in `evals/compare/budget.approved.yaml`? [ ] YES (11-cell, $8)  [ ] YES (12-cell, $12)  [ ] NO**

---

*Refs: R-173 (`docs/prd_v2/05b-requirements-p1-p2.md:91`), §6.4 (`docs/prd_v2/06-measures-and-evals.md`), `prototype/api/modeldoor/door.py`, `prototype/api/config.py`, `evals/cost_latency/run.py`, `evals/out/cost_latency.json`, `evals/compare/cells.py`, `evals/compare/budget.py`, `evals/compare/budget.example.yaml`, `evals/compare/compare.example.yaml`.*
