---
date: 2026-11-14
handle: tech-pm
stream: 2
branch: wbs/2.2-harness, wbs/7.1-tracing, wbs/6.1-llm-tracing
task: T018 (open); built first slices of T016, T017 for their owners
feeds: [3, 5, 6, 7]
---
# Handoff: Langfuse tracing (D015)

## What changed
- **D015, agreed by both leads:**
  - Langfuse traces LiteLLM calls, evals and backend surfaces. It is off unless `LANGFUSE_*` keys are set, and the submitted build has no keys.
  - No prompt text is sent by default.
  - The brain's supply-chain rule was amended to match (fact:b7a481483a7f74bd5f9f4b5b replaces fact:a9d4d27f5d5cee276ae61975).
- **Evals (`wbs/2.2-harness`, cc0d6c6, 1ea348c):**
  - `evals/tracing.py` turns every `python -m evals` run into one trace with pass, measured and wired scores.
  - Setup steps are in `evals/langfuse/README.md`.
  - 6 tests.
- **Backend (`wbs/7.1-tracing`, 7860df6, T017):** `app/tracing.py` plus one trace per API request. 7 tests.
- **Gateway (`wbs/6.1-llm-tracing`, 9581fc3, T016, stacked on 7.1):** every LiteLLM call is a generation nested under its request. 4 tests.
- **Tasks:** T016, T017 and T018 are on main, with dated notes.
- **Server brief:** a prompt for the Langfuse server on a teammate's Mac, with Silo storage and Tailscale only. It was given to the teammate setting it up, and the server isn't up yet.

## Half-done
- **7.1 and 6.1 are built on `wbs/5.1-research`,** so the overlap check FAILs on all three branches until 5.1 reaches main. The session watcher that would have rebased and merged them ends with this session.
- **Not built:**
  - `kb/src/kb/llm.py`: its prompts hold exam OCR text, and its branch is in an overlap FAIL;
  - workers, admin edits, frontend events and the egress test: the app only serves `/health`;
  - T018: waits on T012.
- **No trace has reached a live Langfuse yet.**

## Next
1. **When `wbs/5.1-research` lands on main** (`git merge-base --is-ancestor a880c0b origin/main`):
   - rebase 7.1 onto main, then 6.1 onto 7.1;
   - run `tests/test_tracing.py`, `tests/test_llm_tracing.py`, `tests/test_health.py` and ruff;
   - run the overlap check;
   - merge if everything is green.
2. **When the server is up:** put the keys in `.env.local`, do one real `python -m evals` run, and check the trace lands.
3. **T012, then T018.**

## Notes for other streams
- **Stream 5:** 79 tests error on Windows. Alembic rejects the `%` in URL-encoded temp paths. Logged on T017.
- **Everyone:** the global LiteLLM on one laptop is 1.108.1. The advisory-safe pin is 1.106.2.
- **Possible drift to resolve:** D007 on `wbs/3.1-kb-ingest` sends exam papers to Datalab, which clashes with the CLAUDE.md never-list. The tech lead and tech-3 should reconcile the two.
