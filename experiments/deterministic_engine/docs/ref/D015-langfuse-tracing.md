---
id: D015
type: decision
date: 2026-11-13
owner: tech-pm
status: agreed (tech lead and product lead, reported by tech-pm on 2026-11-13)
source: tech-pm session on 2026-11-13; evals/langfuse/README.md on wbs/2.2-harness (cc0d6c6)
amends: the brain rule "LiteLLM logging callbacks stay off" (fact:a9d4d27f5d5cee276ae61975, from 710da25)
---

# D015: Langfuse traces LiteLLM calls, evals and backend surfaces, off unless keys are set

**Decision:**
- **What gets traced.** Langfuse, self-hosted by the team, traces:
  - every LiteLLM call, through LiteLLM's `langfuse` callback;
  - every eval run;
  - every backend surface: API requests, Professor turns, engine calls, workers, admin edits, and frontend interactions sent through the API.
- **Off by default, everywhere.**
  - Tracing turns on only when `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_HOST` are all set and the server answers.
  - With any of them missing, `langfuse` is not imported and no call is made.
  - `FUNDA_TRACING=off` turns it off even when the keys are set.
- **The submitted build carries no Langfuse keys.**
  - `.env.example` does not list them. The README may mention them as a dev option.
  - The CI egress test runs with tracing off, and it must still see no host except the provider (PS section 5).
- **Prompt text stays off by default.**
  - LiteLLM's callback sends model, tokens, cost, latency and errors (`litellm.turn_off_message_logging = True`).
  - Prompt and reply text go only with an explicit `content=True`, and only on runs that use synthetic data.
  - Never sent, even to our own server: exam page images, OCR text from exam papers or answer scripts, audio, or anything about a real student.
- **The browser never calls Langfuse.** Frontend interaction events go to FastAPI, and FastAPI traces them.
- **Where it runs:** the server lives on a teammate's Mac, with Silo as its S3 storage, reached only over the team's Tailscale network. There is no public address and no Langfuse Cloud.
- **The reference implementation is `evals/tracing.py`.** It covers the off switch, the 2-second reachability probe, masking and the LiteLLM hook, and its tests are in `evals/tests/test_tracing.py`. Streams 6 and 7 can import it or copy its contract into `app/`.

**Why:**
- **We can't see what the model and the backend actually do.** Evals print pass or fail, but not which prompt, context, retrieval or step caused a failure.
- **Langfuse gives us that, and it fits the brief.** It shows traces, scores over time and run-against-run comparisons. Default-off plus no keys in the submission keeps PS section 5 intact.

**What changes:**
- The brain rule "LiteLLM logging callbacks stay off" now reads: "LiteLLM's Langfuse callback is allowed under D015 (default off, no keys in the submission, no prompt text by default). Every other logging callback stays off."
- Tasks:
  - T016 (stream 6): the LiteLLM gateway and `kb/src/kb/llm.py`;
  - T017 (stream 7): backend surfaces, the runtime image and the egress test;
  - T018 (stream 2): retrieval and OCR gold sets as Langfuse dataset runs.

**Check:**
- `python -m pytest -q evals/tests/test_tracing.py` checks:
  - no keys means no network call;
  - a dead server never fails the run;
  - one trace per run, with scores;
  - masking;
  - LiteLLM sends no prompt text by default.
- The CI egress test (T017) re-checks the shipped build.

## Update 2026-11-13 (tech-pm)

The backend gateway (`app/llm/client.py`) traces each model call with its own generation observation, not LiteLLM's `langfuse` callback. The callback's nesting under a request is undocumented, and `app/tracing.mask` can't reach it. A test checks the nesting. The callback stays available in `evals/tracing.enable_litellm()` for dev scripts.
