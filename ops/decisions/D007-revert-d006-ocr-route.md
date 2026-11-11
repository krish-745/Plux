---
id: D007
type: decision
date: 2026-11-12
owner: tech-3
status: agreed by the stream owner; tech lead to confirm
source: tech-3 session on 2026-11-12
reverts: D006 (commit ca890e3, 2026-11-11)
---

# D007: Revert D006 and send every photo to Datalab again

**Decision:** OCR routing goes back to D002. Scanned NOTES pages and every photo (any document type) go to Datalab (Chandra `fast`); scanned PDF pages of exam papers, tutorials and other types stay on local RapidOCR. The stream owner set no page cap (`KB_CHANDRA_MAX_PAGES=-1`). This run covers only the CS (including AI), ME and HS departments (`KB_OCR_DEPTS=CS,ME,HS`).

**Why:** local OCR on photos is poor, and Datalab reads them far better.

**Accepted risk:** photos of exam papers and tutorials can show a student's handwritten name, and those photos now leave the machine for Datalab. `docs/anonymity.md` covers what we ship, not build-time services, so no submission rule is broken, but it is a privacy cost D006 was there to avoid.

**Check:** `kb/tests/test_ocr_route.py` pins the D002 routing, the department filter and the cap.
