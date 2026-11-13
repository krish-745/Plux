---
id: T017
type: task
owner: tech-3
status: open
stream: 7
feeds: [1, 2]
assigned_by: tech-pm (D015, agreed by both leads)
links: [D015, T016]
updated: 2026-11-13
---
# T017: Trace the backend surfaces, with tracing off in the submitted build (D015)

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
