---
id: T004
type: task
owner: tech-3
status: superseded
superseded_by: [T124]
stream: 3
feeds: [2, 4]
assigned_by: product-lead
links: []
updated: 2026-11-11
---
# T004: Close the exam-paper OCR leak

> **Superseded on 2 Dec 2026 by [T124](T124-one-source-path-with-rights-checked.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

The privacy rule limits the outside OCR service to scanned notes (`wbs/3.1-kb-ingest`, `kb/tests/test_ocr_route.py`). Still to do: stop any run outside `plan()` that sent other types out (cse_kbv1 says Chandra ran on every CSE PDF and image); delete the service's outputs for non-notes pages from `KB_WORK_DIR`; ask the provider to delete what it holds; make the name-stripping step in cse_kbv1 step 3 run before anything enters `kg/`.

**Done when** No non-notes page has an outside-OCR output in the work dir, the deletion request is logged in `ops/insights/`, and the anonymity check passes on `kg/`.
