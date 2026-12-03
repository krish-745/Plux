---
id: T226
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T120, T212, T220]
assigned_by: product-lead
updated: 2026-12-03
---
# T226: Retrieval when the graph resolves but the scope has no material

**Why:** when graph resolution finds skills but none has linked material, retrieval silently searches the whole visible graph, with no `no_scope` reason in the trace (`kb/src/kb/ground.py`, lines 96-112; `kb/src/kb/retrieve.py`, lines 371-375; backend audit 3 Dec §D). Answers then cite material from unrelated skills, and nobody can tell why. This matters more as external material lands (T212).

**Do:** return an explicit `no_scope` result with the resolved skill IDs, and let the caller choose: an honest "no material yet" or a widened search marked as widened. Record the reason in the trace.

**Check first:** a `kb/tests` case with a resolved skill and no material asserts the `no_scope` reason and no silent widening.

**Done when:** the test passes and the retrieval-port eval (`evals/retrieval_port/`) has an empty-scope slice.
