---
id: T226
type: task
owner: tech-1
status: done
stream: 4
approver: tech-lead
links: [T120, T212, T220, T229]
assigned_by: product-lead
updated: 2026-12-04
---
# T226: Retrieval when the graph resolves but the scope has no material

**Why:** when graph resolution finds skills but none has linked material, retrieval silently searches the whole visible graph, with no `no_scope` reason in the trace (`kb/src/kb/ground.py`, lines 96-112; `kb/src/kb/retrieve.py`, lines 371-375; backend audit 3 Dec §D). Answers then cite material from unrelated skills, and nobody can tell why. This matters more as external material lands (T212).

**Do:** return an explicit `no_scope` result with the resolved skill IDs, and let the caller choose: an honest "no material yet" or a widened search marked as widened. Record the reason in the trace.

**Check first:** a `kb/tests` case with a resolved skill and no material asserts the `no_scope` reason and no silent widening.

**Done when:** the test passes and the retrieval-port eval (`evals/retrieval_port/`) has an empty-scope slice.

## Progress (tech-1, 2026-12-04)

- Built on `wbs/4.2-t226-no-scope` (6c7574ee): `ground()` returns `fallback="no_scope"` with the resolved skill ids and no passages, and writes the reason to `retrieval_events`. `widen=True` gives the wider search, rows marked `in_scope` False. Tests in `kb/tests/test_ground.py`; `empty_scope` slice (e01-e04) in `evals/retrieval_port/`.
- **Decision (tech-1, 2026-12-04):** the caller's choice is "no notes, say so, answer from the model", not a silent search of other skills' notes. That reply path is T229 (stream 6, `prototype/api/professor.py`): on `no_scope` it shows the not-grounded label, carries no citations and stores the flag. T226 does not touch it.
- Open for T229: `prototype/api/retrieval_port.passages()` returns only a list, so `no_scope` does not reach the Professor yet. It needs to pass the reason through.
- Full retrieval-port eval passed: shipped hits@3 72/86, leaks 0/60, empty-scope failures 0/4. `kb/tests/test_ground.py`: 32 passed. Merged into `wbs/6.4-unified-backend` as `5539aa8f` with tech lead approval; integration tests: 61 passed, one existing `me` test failure reproduced on the untouched base.
