---
id: I-606
type: insight
owner: tech-lead
stream: 6
feeds: [6]
links: [T152, B-2d.3, N4]
updated: 2026-12-03
status: done (small cases; one run per cell except the reply arm; effort `high` not tested)
---
# I-606: tune plan, effort per call type (low against medium)

**Question.** For the main call types, does `medium` effort beat `low` on quality, latency or cost on the model we
ship (`openrouter/openai/gpt-5.6-terra`)? Script: `evals/t010/tune.py` (reuses `p2_facts`, `p1_context`,
`evals/behaviour`). Results: `evals/out/t010_tune_<arm>_<effort>.json`. Code-scored, no judge, model cache off.

## The table
| Call type | Cases | Effort | Quality | p50 ms | p95 ms | Output tokens (median / max) | Cost (call log) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `guard` | 20 messages (10 flag, 10 ok) | low | 20/20 exact | 1080 | 1280 | 18 / 19 | $0.012 |
| `guard` | same | medium | 20/20 exact | 1042 | 1211 | 18 / 19 | $0.012 |
| `memory_extract` | 12 chats, 19 calls | low | recall 0.857, 0 false facts | 1345 | 2037 | 58 / 70 | $0.024 |
| `memory_extract` | same | medium | recall 0.857, 0 false facts | 1205 | 1352 | 58 / 69 | $0.024 |
| `chat_summarize` | 6 chats, 11 changed facts | low | 11/11 new values kept | 6174 | 6895 | 505 / 693 | $0.073 |
| `chat_summarize` | same | medium | 11/11 | 5768 | 7129 | 496 / 709 | $0.074 |
| `reply` + `turn` | 10 live cases, 2 runs each | low | 10/10, then 8/10 | 2748, 2021 | 4151, 3602 | 69 / 152, 54 / 218 | $0.053, $0.024 |
| `reply` + `turn` | same | medium | 8/10, then 10/10 | 1911, 3376 | 3821, 4798 | 56 / 153, 69 / 157 | $0.054, $0.028 |

Reasoning tokens: median 0 on `guard` and `memory_extract` at both efforts, 43 against 67 on `chat_summarize`, 10 to 14
against 27 to 40 on `reply`. At these prompt sizes the model barely reasons at either setting.

## What it says
- **No measured gain from `medium` on any call type.** Quality is identical on three of four arms. On `reply` each
  setting passed 10/10 once and 8/10 once, so the spread is run-to-run noise (the router and the wording vary), not
  effort. The misses at `low` were v02 (reply lacked a question) and y02 (reply lacked "record" or "on file").
- Latency differences are inside the noise too (`memory_extract` p95 2037 against 1352 is the largest, on 19 calls).
- Cost is the same to the cent on `guard`, `memory_extract` and `chat_summarize`; `reply` costs differ by run, not by effort.
- So `low` is the pick everywhere: it is no worse and never slower in a way we can show.

## Recommended settings
`LLM_EFFORT_BY_CALL=route=low,chat_summarize=low,memory_extract=low,guard=low,reply=low,turn=low`
(today's default names three of these; the others fall to `LLM_REASONING_EFFORT=low`, so this line only makes it
explicit.) The student's own thinking pick (low, medium or high) still applies to `reply`/`turn` unless a per-call
setting wins, as `door.py` says.

**Token caps.** Observed output maxima: `guard` 19, `memory_extract` 70, `reply`/`turn` 218, `chat_summarize` 709.
Today's `LLM_MAX_TOKENS=700` and `LLM_MAX_TOKENS_BY_EFFORT=low=1200,...` sit well above all of them except
`chat_summarize`, which reached 709 at `medium` (over 700; `max_tokens_for` takes the larger of the two, so the real cap
is 1200 at `low` and nothing was cut). Keep them. There is no per-call-type cap in `config.py` today; adding one (for example `guard` at 64)
would save nothing measurable here, so it is not proposed.

## Spend
Call-log cost of all eight arms plus the two reply reruns: about $0.44. The provider's usage counter on the key lags
the log (it read $0.38 total growth since the ledger started at $2.73). Both are far under the $1.30 cap.

## Limits
Synthetic or small cases (20, 12, 6, 10). One run per cell except `reply`. `high` effort was not run. The fake `LLM_FAKE`
paths are not covered. Retrieval ran without vectors in the `reply` arm ("degraded: no_vectors"), so replies
saw no note passages; a run with vectors could differ. Student-facing quality (tone, usefulness) is not scored here.

`.env.example` and compose are unchanged: the coordinator edits them after review.
