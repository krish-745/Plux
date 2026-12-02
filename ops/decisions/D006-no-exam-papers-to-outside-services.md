---
id: D006
type: decision
date: 2026-11-11
owner: product-lead
status: agreed
narrows: D002
evidence: kb/tests/test_ocr_route.py on wbs/3.1-kb-ingest
---

# D006: Only scanned notes may leave the machine for OCR

**Problem.** `kb/src/kb/extract/ocr.py` sent every image to Chandra (an outside OCR service) whatever its document type, so photos of exam papers and tutorials, which can carry a student's handwritten name, left the machine. PS 2.1 allows only public, openly licensed or consented data, and Datalab's retention terms are unconfirmed.

**Decided.**

1. Document type alone decides the route. Only `NOTES` may go to an outside OCR service. Exam papers, answer scripts, tutorials, question banks, and images of any other or unknown type use local OCR.
2. A test pins the allow-list (`kb/tests/test_ocr_route.py`). Widening it needs a new decision.
3. Any run outside `plan()` that sent other types out stops now.

**Follow-up** in T004: delete the outside service's outputs for non-notes pages from the work directory, ask the provider to delete what it holds, and confirm the name-stripping step runs before anything enters `kg/`.
