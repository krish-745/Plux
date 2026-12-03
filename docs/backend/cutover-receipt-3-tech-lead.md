# T151 receipt 3 · integration, memory, privacy and reset

This records the Professor baseline and the Plux candidate on the same code and isolated Postgres database. The candidate used the agent path with `PLUX_AGENT_TOOLS=1` and `PLUX_LANES_L=0`. All model calls used fake mode. For Plux memory tests, a scripted model chose the tool and the real HTTP route ran it.

## Results

**Receipt 3 remains unsigned.** Plux must share durable memory with the Professor, apply shared Forget to every candidate copy, and enforce session ownership before cut-over.

- **Save and recall.** Professor PASS. The seeded fact was present in memory before Forget. Plux local save and recall PASS. Shared memory FAIL. The PostgreSQL memory store had no Plux record for the saved fact, and Plux's recall tool did not return the fact saved through the Professor.
- **Forget one and Forget all.** Professor PASS. Both scans found zero copies after deletion. Plux local Forget PASS. It removed both the active and superseded in-process entries for the fact. Shared Forget FAIL. There was no durable Plux memory ID for single deletion. The shared Forget-all API returned 200 while Plux still recalled the saved fact.
- **Off the record.** Both routes PASS. Their requests returned replies, stored no canary text, and added no counter rows naming the student. Plux refused a scripted memory tool call even with the side-lane hint.
- **Student isolation.** Both routes PASS for memory content. The other student's prompt, lookup and reply did not reveal the canary. Professor session ownership PASS with HTTP 404. Plux session ownership FAIL. It accepted the other student's turn ID as a session ID and returned 200 without exposing the other student's memory. Session validation and replay remain open.
- **Reset.** Both routes PASS in the same seed-reset test. The test made catalogue and plan edits and saved memories through both routes before reset. Reset removed Plux's memory and ledger rows, restored Postgres counts, the catalogue, and seed plans, and left the second reset with the same state.

The checks above ran on commit `56ea2af1`, based on local integration commit `3bf9450b`. The combined Postgres run reported `4 passed in 348.94s (0:05:48)`. The test run verifies the receipt and the passing paths. The open gates above are failures in candidate parity.

## How to repeat

- Privacy eval: `python -m evals.privacy --route professor --db funda_t_n2` or `python -m evals.privacy --route plux --db funda_t_n2`. The command returns nonzero if any gate fails. Run against a dedicated eval database.
- Postgres tests: `test_cutover_receipt.py` runs both privacy evals and the latency smoke test. `test_reset_all.py` makes edits and sends a memory-saving chat on each route before reset.
- Candidate code and tests: `56ea2af1`. See `evals/privacy/run.py`, `prototype/api/tests/test_cutover_receipt.py`, and `prototype/api/tests/test_reset_all.py`.

## Receipt 5 harness

`python -m evals.cutover.latency --turns 20 --warmup 2 --db funda_t_n2` records full response time for each route and reports p50 and p95 in milliseconds. It alternates route order and discards warmup turns. The numbers cover fake-model runs. Real-model latency and cost still need a separate run approved by the tech lead.

The smoke run measured five turns per route after one warmup. The Professor measured 234.45 ms p50 and 237.48 ms p95. Plux measured 410.06 ms p50 and 417.10 ms p95.
