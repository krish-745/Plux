---
id: T228
type: task
owner: tech-lead
status: done
stream: 6
approver: tech-lead
links: [T120, T150, T151, T200, T212, T220, T221]
assigned_by: product-lead
updated: 2026-12-04
---
# T228: The Plux endpoint uses the decided retrieval and the decided memory

**Why:** the backend audit (3 Dec, `/tmp/funda-orch-pl/reports/S10-backend-audit.md`) found the shipping Plux endpoint off the decided design:
- **Retrieval:** `/api/plux/turn` calls `search_notes`, a word-overlap search over cached JSON notes (`prototype/api/plux/kgdata.py`, lines 34-89; `plux/tools.py`, lines 206-209). It doesn't use the decided path: graph first, FTS plus vectors with RRF, frontier rerank, cite the best page (`kb/src/kb/ground.py`, `retrieval_port`). Professor uses the decided path, and Plux doesn't. The consolidation is only on `wbs/4.3-ground-on-base` (`ae6fbd88`).
- **Memory:** Plux HTTP has no off-the-record entry, and its in-memory ledger Forget leaves the original body in `rows` (reproduced offline). The decided forget cascade and off-record (PRD `03f`, lines 178-179; T154 and T200) are merged only on the Professor path. Unified validator, stores and the Postgres ledger are on `wbs/3.6-plux-on-base` (`8e12dba2`) only.

Without this, none of the external-material work (T212, T216, T221) reaches Plux's answers, and Forget isn't real on the endpoint students use.

**Do (merge order from the audit §C):** port T150's stores, validator and transactional ledger onto the merged agent (D2). Point Plux's note and passage tools at `retrieval_port`, with student graph scope. Add off-record and the real forget cascade to the Plux endpoint.

**Check first:** a Plux route test asserting the turn's citations come from `retrieval_port` with skill scope; a test that Forget on the Plux endpoint leaves no body in any store; a test that an off-record turn writes nothing.

**Done when:** those tests pass on the base, and the retrieval-port eval runs through the Plux endpoint.

4 Dec: the Plux endpoint uses the decided retrieval and memory, with route tests (`tests/test_plux_retrieval_memory.py`), merge 68aed5e5.
