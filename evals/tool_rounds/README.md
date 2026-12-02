# Tool calls per turn (PLAN B-2d.7, DECISIONS Loop-1)

How many model calls and tool calls does a chat turn really use when the cap is out of the way? The run on
3 Dec raised the cap from 4 model calls and 5 tool calls to 10 and 12, then sent 88 real turns through
`POST /api/professor/turn`.

**Setup.**
- Model: `gpt-5.6-terra` through OpenRouter, effort low.
- The cache was off, so every turn paid for its own calls.
- The run used a throwaway stack (`-p mergerest`).
- `serve.py` raised the cap inside the running app only. The code default is still 4 and 5.
- The turns:
  - the 38 behaviour cases (45 turns);
  - 15 journey turns (explain, why, hint, progress, what next) for students S026, S004 and S055;
  - 28 plan-change turns (hours, move, drop, swap, exams, skip, undo, minor, failed quiz) for S026 and S004.
- Each case started from a clean chat.

**What counts.**
- **Model calls** are only the tool loop's calls, the `turn` call type. A turn answered by a fixed path never enters the loop, so it has 0.
- **Repeats** are a second call to the same tool with the same arguments in one turn.
- **Cost** is the model door's own log (`llm.llm_calls.cost_usd`). Every chat call came with a cost.
- Embedding calls carry no cost in the log, so they are estimated from their tokens at the list price of $0.13 per million.

## Results

| Turn kind | Turns | Entered the loop | Model calls: mean / p95 / max | Tool calls: mean / p95 / max | Repeats | Hit the cap | Seconds: mean / p95 / max | Cost: mean / total |
| --- | ---: | ---: | --- | --- | ---: | ---: | --- | --- |
| Behaviour | 45 | 31 | 1.07 / 2 / 2 | 0.69 / 2 / 2 | 0 | 0 | 3.5 / 6.6 / 7.2 | $0.0056 / $0.253 |
| Journey | 15 | 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 | 3.1 / 4.6 / 4.7 | $0.0037 / $0.056 |
| Plan change | 28 | 23 | 1.29 / 3 / 4 | 0.64 / 3 / 3 | 0 | 0 | 4.4 / 11.7 / 15.2 | $0.0055 / $0.153 |
| **All** | **88** | **54** | 0.95 / 2 / 4 | 0.56 / 2 / 3 | **0** | **0** | 3.7 / 7.1 / 15.2 | $0.0052 / **$0.462** |

- **Model calls per turn, all 88 turns:** 34 turns used 0, 27 used 1, 25 used 2, 1 used 3 and 1 used 4.
- **Tools used:** `check_change` 23 times, `propose_change` 19 and `look_up` 7.
- **Total spend:** $0.462 for chat, plus about $0.0002 for embeddings. The hard stop was set at $2.80.

## What it says

1. **Turns end on their own, well under the old cap.** With room for 10 calls, no turn went past 4, and only 1 of 88 used 4. The 4-call turn was "yes" after a swap request (S004): it ran `look_up` twice with different arguments, then `check_change`, then answered.
2. **No loops.** No turn called the same tool with the same arguments twice, and none got near the raised cap.
3. **Time, not call count, is the real limit.** The slowest turns took 11.7 s and 15.2 s with only 2 to 4 calls. The time per call varies more than the number of calls does.
4. **Journey turns never use tools.** Explain, why, hint and next are answered by the fixed and learn paths.

## Suggestion for the Loop-1 follow-up row (tech lead decides)

- Keep a ceiling of **4 model calls** (3 tool rounds plus the forced reply) and **5 tool calls**. That covers every turn seen, with headroom.
- Add a **time budget per turn**, for example "no new tool round after 10 s; answer with what you have".
- Add a **repeat guard**: refuse a second call to the same tool with the same arguments in one turn. No repeat appeared here, so it's insurance.

## Limits

- 88 turns from scripted cases, for 4 students. Real students may ask longer, multi-step questions.
- The repeat guard can't be tested here, because no repeats happened.
- One model at effort low, so another model or effort needs its own run.
- Plan-change wording was written for this run. There are no Adobe chat cases in the repo.

## Rerun

From `prototype/`, with the key in an env file that is never committed:

```
docker compose -p mergerest --env-file <your .env> -f compose.yaml -f ../evals/tool_rounds/override.yaml up -d --build db api
docker exec -w /srv mergerest-api-1 python /exp_evals/tool_rounds/driver.py > results.jsonl
docker compose -p mergerest -f compose.yaml -f ../evals/tool_rounds/override.yaml down -v
```

`driver.py` stops when total spend reaches $2.80, and also stops if any chat call comes back with no cost.
`results.json` holds the summary and every turn.
