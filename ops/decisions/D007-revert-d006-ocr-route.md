---
id: D007
type: decision
date: 2026-11-12
owner: tech-3
status: agreed by the stream owner; tech lead to confirm
source: tech-3 session on 2026-11-12
reverts: D006 (commit ca890e3, 2026-11-11)
---

# D007: Revert D006 and send every scanned page to Datalab

**Decision:** every scanned page and photo goes to Datalab (Chandra `fast`), whatever its document type, exam papers included (`KB_OCR_ROUTE=all`). Local RapidOCR is now only a fallback (`KB_OCR_ROUTE=d002` restores the D002 split). There is no page cap (`KB_CHANDRA_MAX_PAGES=-1`). The stream owner swaps Datalab keys as limits are hit, and the run resumes. Scope for this run: CS (including AI), ME and HS (`KB_OCR_DEPTS=CS,ME,HS`): 6,182 pages, about $18.55. Earlier OCR output from the Windows machine is not reused.

**Why:** local OCR is poor on scans and photos, and on CPU it would take hours. Datalab reads them far better.

**Accepted risk:** scanned exam papers, answer scripts and photos can show a student's handwritten name, and all of them now leave the machine for Datalab. `docs/anonymity.md` covers what we ship, not build-time services, so no submission rule is broken, but it is a privacy cost D006 was there to avoid.

**Check:** `kb/tests/test_ocr_route.py` pins the D002 routing, the department filter and the cap.
