---
date: 2026-11-16
handle: tech-3
branch: wbs/3.1-kb-ingest
feeds: [2, 4, 6]
---

# Handoff: prototype copy with the 6.1 model door, memory, thinking, Langfuse and the gold eval

## What changed
- **`experiments/prototype-v1/`:** a working copy of the 2.4 prototype. It's a mini repo root, so the code is unchanged and its imports work: `prototype/`, `app/`, `engine/data`, `experiments/{kg,prototype_1}`, `kg/`, `kb/migrations`.
  - Run it from that folder: `sh prototype/up.sh` (or `trace`). The app is on :3000.
- **The 6.1 model door** is in `prototype/api/modeldoor/`, ported from 6.1-integration `professor/llm`. Every model call goes through it:
  - cache, daily cap, Retry-After retries, a call log with cost
  - per-call effort, plus a per-request effort from the dock's Low/Medium/High switch
  - thinking capture
  - `prototype/api/llm.py` is now a thin shim over the door.
- **6.1 memory:**
  - typed student memories with a privacy gate (`memory.py`, ported unchanged)
  - conversation memory: recent turns by token budget plus a running summary (`context.py`)
  - memory add, edit and delete on the You page
- **Dock:** a "Show how it thought" fold on medium/high replies.
- **`experiments/funda-lab-infra/`:** a copy of the Langfuse v4.80 + Silo lab stack. Identifiers are scrubbed, and Langfuse runs on :3100 so it doesn't clash with the app. `.env` is not committed.
  - `prototype/link-langfuse.sh` wires the prototype to it.
- **Gold eval:** `prototype/evals/gold_professor.py` scores the Professor on `evals/kb/gold/queries.jsonl` (read only).
  - Layer 1 is the lookup, free; layer 2 is end to end with the model.
  - The baseline and what the outcomes mean are in `prototype/evals/README.md`.
  - `test_gold_lookup.py` is the ratchet.
  - Replies now carry `sources` (the file sha256 and pages behind an explanation).
- **Tests:** `prototype/api/tests`, 76 passing.

## Findings
- **The Professor never made anything up** on the 50 gold rows. But it scores 0 hits:
  - **Coverage:** 32 of 50 targets aren't in the prototype's notes.
  - **Lookup:** it misses all 5 rows whose gold page it holds, because `find_skill` needs the skill's name word for word.
  - **No course-facts path,** though the data is right for 7 of 8.
  - **No path to past questions or rules.**
- **GPT-6 Luna via OpenRouter shares a readable reasoning summary on only about half of medium/high calls.** The rest are encrypted only. Saved to the brain.
- **The 2.4 prototype image was missing `tenacity`,** so every model call failed. Fixed in this copy only; the 2.4 branch still has the bug.
- **The lab's Langfuse runs in v4 events-only mode:** scores can be written but not listed through the API, and dataset-run items are off.

## Half done
- **The UI hasn't been clicked through in a browser:** the effort switch, the thinking fold and the memory editor. The Chrome extension wasn't connected. The pages and APIs are checked.
- **The `gold_row` scores in Langfuse aren't verified** (see above). The outcomes are written on the spans instead.
- **Port changes to 2.4 and 6.1:** the `tenacity` fix in `prototype/api/requirements.lock`, and the `sources` field.

## Do first next time
1. **Click through the dock and the You page** at :3000 with `sh prototype/up.sh trace` running.
2. **Course-facts intent:** alias → `kg_courses.credits`. It's the cheapest gold gain, 7 rows.
3. **Annotation queue:** push the 15 declined or misrouted gold rows into Langfuse's `professor-eval` queue for human labels.

## Feeds
- **Stream 2** (prototype, tech-pm): the `tenacity` fix, `sources` on replies, and the gold baseline.
- **Stream 4** (graph, tech-1): note coverage. Only 3 of 15 topic gold pages are in `kg_notes`.
- **Stream 6** (Professor, tech-lead): the door, memory and context ported and tested in a prototype setting. The thinking-summary rate is about 50%.
