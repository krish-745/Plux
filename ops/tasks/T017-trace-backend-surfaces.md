---
id: T017
type: task
owner: tech-3
status: superseded
superseded_by: [T157]
stream: 7
feeds: [1, 2]
assigned_by: tech-pm (D015, agreed by both leads)
links: [D015, T016]
updated: 2026-11-13
---
# T017: Trace the backend surfaces, with tracing off in the submitted build (D015)

> **Superseded on 2 Dec 2026 by [T157](T157-harden-the-image.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**What:**
- **FastAPI middleware:** one trace per API request (route, status, latency, pseudonymous student id as `user_id`). Put the trace id in the JSON logs (architecture section 14).
- **Workers:** each event (`evidence_recorded`, `kb_changed`, ...) gets a trace that links to the request that caused it.
- **Admin edits:** trace the steps edit → impact preview → re-check.
- **Frontend interactions** reach Langfuse only through FastAPI. The browser never calls Langfuse.
- **Runtime image:**
  - the `langfuse` package may ship, but no keys do;
  - `.env.example` does not list the Langfuse variables.
- **CI egress test:** run the demo with tracing off. It must see no host except the provider.

**Done when:**
- with keys set, a demo journey (sign-up, a lesson, a quiz, a plan change) shows up as linked traces in Langfuse;
- with no keys, the egress test passes and startup time doesn't change;
- the image-size check still passes.

## Notes

- 2026-11-13 (tech-pm): filed for stream 7, which starts about 17 Nov. The contract to copy is `evals/tracing.py` (off switch, probe, masking).
- 2026-11-13 (tech-pm, both leads' yes): first slice on `wbs/7.1-tracing` (7860df6), stacked on `wbs/5.1-research`. It adds `app/tracing.py` (env only, off without keys, a 2-second probe, masking, errors swallowed), one trace per API request in `app/main.py` (route template, method, status and latency only, with `/health` skipped), and a `tracing` extra in `pyproject.toml`. 7 tests in `tests/test_tracing.py`. Not done yet: workers, admin edits, frontend events and the CI egress test. `app/main.py` only serves `/health` today. It merges once `wbs/5.1-research` is on main, and tech-pm is watching for that. Status left to the owner.
- 2026-11-13 (tech-pm): on Windows, 79 tests on `wbs/5.1-research` error before any change. Alembic's config parser rejects the `%` in URL-encoded temp paths (`invalid interpolation syntax`). That needs a fix on stream 5's branch, not here.
- 2026-11-14 (tech-pm): **AUTO-MERGE PENDING.** `wbs/7.1-tracing` (7860df6) and `wbs/6.1-llm-tracing` (9581fc3) are pushed and ready. They merge into main as soon as `wbs/5.1-research` (a880c0b) lands: rebase 7.1 then 6.1 onto main, rerun `tests/test_tracing.py`, `tests/test_llm_tracing.py`, `tests/test_health.py`, ruff and `scripts/overlap-check.sh`, merge if all pass. Whoever lands 5.1 first can do this; otherwise tech-pm's next session will. Do not merge before 5.1 (cross-stream stacking FAILs the overlap check).
