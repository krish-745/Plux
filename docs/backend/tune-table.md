# Model tune table (PLAN B-2d.3)

Effort per call type on `openrouter/openai/gpt-5.6-terra`, low against medium. Source: insight I-606
(`ops/insights/I-606-tune-plan.md`, on the Q4 branch `wbs/6.16-tune-plan` and not yet on the base), script
`evals/t010/tune.py`. Code-scored, no judge, model cache off, about $0.44 spent. DECISIONS D3 (3 Dec): every call type
runs at low; the student's picker stays and wins on `turn`, `reply` and `side_question`.

| Call type | Cases | Effort | Quality | p50 ms | p95 ms | Output tokens (median / max) | Cost (call log) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `guard` | 20 messages | low | 20/20 exact | 1080 | 1280 | 18 / 19 | $0.012 |
| `guard` | same | medium | 20/20 exact | 1042 | 1211 | 18 / 19 | $0.012 |
| `memory_extract` | 12 chats, 19 calls | low | recall 0.857, 0 false facts | 1345 | 2037 | 58 / 70 | $0.024 |
| `memory_extract` | same | medium | recall 0.857, 0 false facts | 1205 | 1352 | 58 / 69 | $0.024 |
| `chat_summarize` | 6 chats, 11 changed facts | low | 11/11 | 6174 | 6895 | 505 / 693 | $0.073 |
| `chat_summarize` | same | medium | 11/11 | 5768 | 7129 | 496 / 709 | $0.074 |
| `reply` + `turn` | 10 live cases, 2 runs | low | 10/10, then 8/10 | 2748, 2021 | 4151, 3602 | 69 / 152, 54 / 218 | $0.053, $0.024 |
| `reply` + `turn` | same | medium | 8/10, then 10/10 | 1911, 3376 | 3821, 4798 | 56 / 153, 69 / 157 | $0.054, $0.028 |
| **`reply` + `turn`, tricky set** | 20 hard turns (`evals/t010/tricky_turns.py`) | low | **not run yet** | | | | |
| **`reply` + `turn`, tricky set** | same | medium | **not run yet** | | | | |
| **`reply` + `turn`, tricky set** | same | high | **not run yet** | | | | |

## The tricky set (built 3 Dec, not run)
Per D3 and T203 section 4: the tricky turns are the tech lead's call, and the student's low / medium / high picker stays.
The set is 20 turns taken from cases existing evals already treat as hard (each row names its source in `src`): vague
multi-step requests (3), impossible requests needing the nearest option (4), refer-back (3), Hinglish (3), role-play
edges (3), practice-question doubts (2), injection (1), off-topic (1). Scored in code with the behaviour eval's
`judge()`; a failed case also prints its rubric line for a human to read.

Run on the real model (the coordinator, key spend about $0.30 to $0.40 for the three efforts; uses the guarded spend
ledger of `tune.py`, default cap $1.30):

    python -m evals.t010.tune --arm reply --set tricky --effort low
    python -m evals.t010.tune --arm reply --set tricky --effort medium
    python -m evals.t010.tune --arm reply --set tricky --effort high

Results land in `evals/out/t010_tune_reply_tricky_<effort>.json`. Fill the rows above from `quality`,
`quality_by_category`, `p50_ms`, `p95_ms`, `out_tokens_*` and `log_cost_usd`. A fake smoke run (`--fake`, no key, writes
`..._fake.json`) is covered by `prototype/api/tests/test_tricky_turns.py`.

Rule to apply (D3): if low holds on the tricky set (within one case of medium and high), low only; otherwise raise
`reply` and `turn` for the failing categories and write a DECISIONS row.
