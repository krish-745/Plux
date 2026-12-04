---
id: T126-reviewed-summary-import
type: task
owner: tech-3
status: todo
stream: 3
links: [T126, T236]
assigned_by: tech-1
updated: 2026-12-04
---
# Import reviewed T126 summary status

T236's human review adds `status` and `by` to reviewed rows in `kg/node_summaries/summaries.jsonl`. On the T126 branch, `kb/tests/test_node_summaries_file.py::test_file_shape` rejects these fields, and `kb/src/kb/node_contract.py::load_summaries` inserts every row as `proposed` and ignores its review metadata. Both files are owned by stream 3 under `ops/streams.yaml`.

Update the validator and import path to preserve the human decisions and reviewer provenance, without promoting unreviewed rows or overwriting independently reviewed database records. Handle rejected decisions consistently with the database schema. Add focused tests for reviewed and unreviewed rows, re-import behavior, and the visible summary status. Coordinate any required database migration with the tech lead.

The 85 decisions are in the T236 exports on main. Review-status changes must reflect those human decisions only.
