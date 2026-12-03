# Backend (branch `wbs/6.4-unified-backend`)

The unified backend: one Postgres database, the 4.1 JSON seed at size 768, the model on OpenRouter through LiteLLM,
and the 6.5 course-change pipeline. Owner: tech lead.

| File | What it holds |
| --- | --- |
| [tech-stack.md](tech-stack.md) | What runs today: services, ports, database layout, model, libraries |
| [status.md](status.md) | What was built (30 Nov), what was checked, how to run it, fixes from the 1 Dec lab session |
| [audit-2026-12-01.md](audit-2026-12-01.md) | Why retrieval fails (R1-R8), LiteLLM gaps (L1-L10), the PS check, leaks (P1-P9), and §6: the fix list in order |

## Where the fix list stands (1 Dec, evening)

The numbers are the audit's §6 items and its R / L / P codes.

**Done and on this branch**
- R2, R3, R5 (part of §6 item 4): one name for the embedding model across kb and memory, floors measured at 768, a
  fairer embedding wait and a warm start. Commit `199c4e8`.
- §6 item 16: `Co-Authored-By` lines removed from the branch's commits before the first push.

**In progress (being written now, not yet committed)**
- P1 (§6 item 5): kb's question embeddings go through the model door, so they are logged, capped and counted.
- P2-P8: a `degraded` record (`prototype/api/degraded.py`). Search, embedding, memory, job and slot fallbacks are
  counted, and the admin status shows them with the jobs that gave up.
- P7: when the database is down, the LLM concurrency limit still holds per process instead of being skipped.
- Data sent to the provider (audit §5): emails, phone numbers, roll numbers, a stated name and secrets are removed
  before every model call (`prototype/api/modeldoor/redact.py`).
- Tests for all of the above: `prototype/api/tests/test_llm_leaks.py`.

**Planned, not started**
Everything else in the audit's §6, in its order. The first three are hard PS requirements: the README model line,
one clean-machine `docker compose up` under 5 GB, and a reset that restores everything.
