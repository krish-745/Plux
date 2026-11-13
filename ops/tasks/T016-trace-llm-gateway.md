---
id: T016
type: task
owner: tech-lead
status: open
stream: 6
feeds: [2, 3]
assigned_by: tech-pm (D015, agreed by both leads)
links: [D015, T008]
updated: 2026-11-13
---
# T016: Trace every LiteLLM call through the gateway (D015)

**What:**
- **Switch on Langfuse tracing in the one LiteLLM gateway,** `app/llm/`, and in `kb/src/kb/llm.py` until the two merge.
- **Reuse the contract in `evals/tracing.py`** (on `wbs/2.2-harness`, cc0d6c6):
  - off unless keys are set;
  - a 2-second reachability probe;
  - `enable_litellm()`, which sends metadata only by default.
- **Name each call:**
  - pass the call type, the prompt version, the student session id (pseudonymous) and the lesson or turn id as LiteLLM metadata (`generation_name`, `trace_id` or `existing_trace_id`, `session_id`, `tags`, `version`);
  - the Professor turn's 7 steps become child observations under one turn trace;
  - record schema repairs, cache hits and fallbacks as scores or levels.

**Done when:**
- with keys set, one Professor turn shows up as one trace: the steps nest under it, and each LiteLLM call is a generation with model, tokens, cost and latency;
- with no keys, `kb/tests/test_llm.py` still passes, and a new test proves no Langfuse import and no network call;
- no prompt text is sent unless `content=True`.

## Notes

- 2026-11-13 (tech-pm): the LiteLLM pin has to stay the advisory-safe version. One laptop had 1.108.1 installed globally. The callback needs `langfuse>=4.7,<5`; we pin 4.18.0.
