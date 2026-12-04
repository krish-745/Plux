# T126 close-delta report

## Candidate and refs

- Branch: `wbs/4.4-t126-close-delta`
- Base: `b06a99df7a1cb7f15a6dd0d23e2ca8ec1450b813`
- Candidate implementation commit: `cd1a6242430257b66fc745dc90961d6b140f92eb`
- Integrated commits:
  - GOALFIX `1b4011efa8dd53bc8c2481b64d0ae6a72ae4291b` → `dc62a5184c0bc035ef64d99ee5ae233cfd114178`
  - Summary importer/migration 023 `c4eaa8ae5e49d743e7458953817b0eba13910bc3` → `36abc82071f40613c99cfd5cc19f90f87adce9f7`
  - Overlay guards `5915ffb9f071d23a710b67f58428897cfec61fca` → `bea59ca29f1f11431c53ba187b7a79971e5418c9`
  - FDLOC `a73734da914e249130ef644169fee59eabcbaa07` → `79074a72d5e9e7b994338dcd840fe7cc61cf00ec`
  - T234 graph-only delta reviewed: `cda887e3aff7601d3a6963336f6bcf71cf7e3ee3`; both reviewed removals were already absent from source.
- Candidate bank source is the b06a99df v54 bank. Its tuple fingerprint is `6f1d1ebd704c790663cbbe4cc04ad6e51b1cd19e6131330c6673c159dda7b435`; v54 bank SHA remains `fd4347577c6468616b0bdb7a92e62f2c61b5d5edb170a924233fe64b6d7cfd2a`.
- Graph-only overlay produced v55 manifest SHA `8c1e8242a58e94d99292baf06f62a90dc2c780392c41b848ba8edefdac526d3c`, candidate normalized seed SHA `d5a9b7a048fbcbcc9a37e806f69fbacbb5349c25ae7be77430da1fed9632b7e2`, candidate bank SHA `254e7df88eb16d4bd0084f66dae8ff4705f4002d70fcee1df1219527d6510eae`, and graph SHA `ba44819d1ee14cc8cee18e4ff6244464810c170656794554461ef0550a25966c`. Structural match, guarded export, and clean reload completed; 66 graph seed files were written and bank seed files remained unchanged.

## Load and coverage

- Disposable DB: `127.0.0.1:5475/kb`. Candidate seed loaded; 30 summaries imported as approved with `reviewed_by=tech-pm`. Loaded vectors: 25,307 items and 2,301 parts. DB is available read-only to downstream lanes.
- Goal links present: MS 9/9, Quant 241/241, UPSC 15/15 (common 2, CS 5, Econ 8). Manifest readiness still reports UPSC 1/2 because that check counts common-partition edges only.
- Known issue: FDLOC higher-studies one-node locator gap remains for CS `goal_ms`.

## Focused checks and gates

- FDLOC focused test: 1 passed, 8 deselected. The initial schema mismatch was corrected by joining the current course/topic/skill name tables.
- `kg/test_release.py`: 15 passed.
- `kg/test_goal_seed_export.py`: 1 passed.
- `kb/tests/test_node_summaries_file.py`: 5 passed.
- G1: 14,718 passed / 1,930 failed (common 1,085; CS 102; Design 1; Econ 175; Founder 0; ME 677).
- G3 manifest: 2,276 passed / 12 against-key failures. Committed/recomputed legacy pin counts: common 738/736, CS 905/905, Design 255/255, Econ 76/69, Founder 40/40, ME 46/45.
- G4: passed; 10,015 code receipts verified, with 467 manifest entries lacking matching code receipts.
- Retrieval eval via the configured LiteLLM route did not reach scoring. At the default query timeout all 146 queries fell back. With a temporary 15-second timeout, 113 vectors returned and 33 remained missing (32 API connection errors); the eval exited before hit@3 or leak metrics. The target comparison 72/86, fallback score, and leak score therefore remain unverified. An earlier endpoint-mismatch attempt was discarded; it made no DB writes.
- Second clean build and disposable existing-DB upgrade: skipped by user decision.

## Changed paths

Candidate implementation commit paths:
- `kb/src/kb/node_contract.py`
- `kg/releases/bank_v55.json`
- `kg/review/t126/lossless_bank_overlay.py`
- `seed_data/kg/common/kg_edges.json`
- `seed_data/kg/common/kg_goals.json`
- `seed_data/kg/common/kg_nodes.json`
- `seed_data/kg/cs/documents.json`
- `seed_data/kg/cs/kg_courses.json`
- `seed_data/kg/cs/kg_edges.json`
- `seed_data/kg/cs/kg_goals.json`
- `seed_data/kg/cs/kg_nodes.json`
- `seed_data/kg/cs/kg_resources.json`
- `seed_data/kg/design/documents.json`
- `seed_data/kg/design/kg_courses.json`
- `seed_data/kg/design/kg_edges.json`
- `seed_data/kg/design/kg_nodes.json`
- `seed_data/kg/design/kg_resources.json`
- `seed_data/kg/econ/kg_edges.json`
- `seed_data/kg/founder/documents.json`
- `seed_data/kg/founder/kg_courses.json`
- `seed_data/kg/founder/kg_edges.json`
- `seed_data/kg/founder/kg_nodes.json`
- `seed_data/kg/founder/kg_resources.json`
- `seed_data/kg/me/kg_edges.json`
- `reports/close-delta-report.md` (this report)

## Execution and coordination notes

- The repository guide requested an `entire brain brief`; it returned hosted-connected metadata with `no_egress=false`. The output does not establish whether that invocation itself made an outbound request.
- The TUI handoff to the T126 coordinator thread failed with an active-writer error; delivery is unconfirmed. Candidate and blocker details are provided in the closeout response.
