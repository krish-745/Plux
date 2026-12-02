---
id: T016
type: task
owner: tech-lead
status: superseded
superseded_by: [T152]
stream: 6
feeds: [2, 3]
assigned_by: tech-pm (D015, agreed by both leads)
links: [D015, T008]
updated: 2026-11-13
---
# T016: Trace every LiteLLM call through the gateway (D015)

> **Superseded on 2 Dec 2026 by [T152](T152-memory-context-and-the-model-door.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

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
- 2026-11-13 (tech-pm, both leads' yes): built on `wbs/6.1-llm-tracing` (9581fc3), stacked on `wbs/7.1-tracing`, which sits on `wbs/5.1-research`. `complete_json`, `complete_text` and `embed` each open a generation or embedding observation under the request trace, with model, tokens and errors, and no text unless `FUNDA_TRACE_CONTENT=1`. It uses our own observations, not LiteLLM's callback: the callback's nesting is undocumented and our mask can't reach it. 4 tests in `tests/test_llm_tracing.py`. Not done yet: `kb/src/kb/llm.py` (prompts hold exam OCR text, and its branch is in the overlap FAIL) and the Professor turn's 7 steps (no code yet). It merges once `wbs/5.1-research` is on main, and tech-pm is watching for that. Status left to the owner.
- 2026-11-14 (tech-pm): **AUTO-MERGE PENDING.** `wbs/7.1-tracing` (7860df6) and `wbs/6.1-llm-tracing` (9581fc3) are pushed and ready. They merge into main as soon as `wbs/5.1-research` (a880c0b) lands: rebase 7.1 then 6.1 onto main, rerun `tests/test_tracing.py`, `tests/test_llm_tracing.py`, `tests/test_health.py`, ruff and `scripts/overlap-check.sh`, merge if all pass. Whoever lands 5.1 first can do this; otherwise tech-pm's next session will. Do not merge before 5.1 (cross-stream stacking FAILs the overlap check).
