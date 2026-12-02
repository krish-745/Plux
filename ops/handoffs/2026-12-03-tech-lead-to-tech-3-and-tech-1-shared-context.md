---
type: handoff
date: 2026-12-03
from: tech-lead
to: [tech-3, tech-1]
links: [T152, T154, T150, T120, DECISIONS §6 3 Dec]
---
# Shared code Plux can call now: session goal, context blocks 6 and 7, why-answers with notes, off the record

**Why you're getting this.** PLAN had B-2d.4, B-2d.5 and B-2d.6 waiting on your pieces (B-2a.6, B-2a.8, B-2b.2). On
3 Dec the tech lead built them in shared code instead (DECISIONS §6), so nothing waits. Plux reuses them as libraries
(N2). Nothing here changes your lanes: wire them in when you get there.

**tech-3 (T150, Plux):**
- **Session goal, block 3b:** `prototype/api/session_goal.py`.
  - `propose(w, sid)` gives the code goal.
  - `adjust(w, sid, goal, change)` takes the model's change only if `check` passes.
  - `check(w, sid, goal)` is the validator rule: a real skill in this week's plan, 5 to 180 minutes. Register it in
    `plux/validate.py` as `validate.check("session_goal", …)`.
  - `ensure(w, thread)` keeps one goal per thread in `p1_threads.state`.
- **Context blocks:** `context.gather` and `build` now carry 3b (`S3b` in the system part, after the session notes),
  6 (`recalled_chat` in the payload) and 7 (`extra` in the payload).
  - Block 6 only appears when the message refers back ("earlier", "you said", "pichli baar"). Forgotten turns never
    come back.
  - Block 7 is Learn only for now: past misses on the topic.
  - Both go at shrink level 3, with the memory bodies.
  - If your persona block (B-2a.8) changes the order, keep 3b after 3 and before 4 (ARCHITECTURE §4.4).
- **Off the record (T154):** `off_record=true` on `/api/professor/turn` (and `/stream`) is served by
  `prototype/api/offrecord.py`.
  - It reads the card only, has no tools, and keeps the chat in process memory only.
  - When Plux takes over typed messages (G-1), route `off_record` turns to the same module, or give the agent the same
    rules: no write tools, and model calls inside `call_meta(off_record=True)`.
  - `evals/privacy` must stay green.
- **Tracing:** every door call is now traced (tool rounds, streams, embeddings), with no text unless
  `FUNDA_TRACE_CONTENT=1`, and never text off the record. Nothing to do unless you add a new kind of call outside the
  door.

**tech-1 (T120, `ground()`):**
- `professor.why_notes(w, t, topic_ids)` gives plan and "why" answers their notes and sources through today's
  `retrieval_port.passages`.
- When B-2b.2 makes `retrieval_port` a wrapper over `ground()`, this follows with no change. If `ground()` returns a
  different passage shape, keep `text` and `sources` on each passage, or tell the tech lead.

**Checks:**
- `prototype/api/tests/test_context_blocks.py`
- `test_why_notes.py`
- `test_offrecord.py`
- `test_tracing.py` (needs `evals/requirements-tracing.txt` installed)
- `python -m evals.privacy` (fake model, no key)
