---
date: 2026-11-15
handle: tech-pm
stream: 2
branch: wbs/2.4-prototype-v1
task: T022 (D015 tracing for prototype 1)
feeds: [6, 7]
---
# Handoff: Langfuse tracing live for prototype 1

## What changed
- Prototype 1 sends traces to the team Langfuse (funda-lab, project funda-dev, Langfuse 4.80):
  - one trace per API request;
  - every model call nested inside it (llm.route, llm.prof_reply, llm.text), with model and token counts.
- Dev only, via `prototype/compose.tracing.yaml`. The plain compose and the submitted image carry no keys and no langfuse.
- `/api/admin/status` says whether tracing is on and why. Tests always force tracing off; the egress test passes.
- First real data:
  - 9 simulated weeks (S028, S026, S013) with model-written explanations;
  - 13 Professor eval cases (`prototype/eval_professor.py`), each scored answered / on_topic / by_model / latency / intent;
  - a human annotation queue `professor-eval` with a BOOLEAN score `correct`.

## Half-done
- Each eval case lands as two traces (`eval.professor` holds the scores, `POST /api/professor/turn` holds the prompts). TestClient runs the app on another thread and drops the context. Fix: pass the trace context through, or call the turn in-process. Add a test that a case's scores and its `llm.*` calls share one trace.
- The `correct` marks in `professor-eval` aren't done.

## First next time
1. Fix the two-traces split, with the test above.
2. Mark the 13 cases. Then decide whether to add a model-judge Evaluator.
3. Findings from the run:
   - S026 has no notes on BSTs, recursion or quicksort ("outside what I have on file");
   - a "20-minute plan" request gets the template with 4 minutes;
   - the explanation prompt is about 18k chars per call.

## Notes
- Langfuse v4 events-only mode: read through `/api/public/v2/observations`. The `/traces`, `/sessions` and `/scores` list endpoints return 404.
- Content tracing (`FUNDA_TRACE_CONTENT=1`) is on locally; D015 allows it for synthetic students only.
- The Tailscale host is reachable from inside Docker Desktop on Windows.
