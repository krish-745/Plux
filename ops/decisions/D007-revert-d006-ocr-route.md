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

## Update 2026-11-12 (later): every page, figure descriptions, readable .md

- **Scope:** every page of the CS/ME/HS PDFs, not just scanned ones, plus photos and slide decks: 15,483 pages in 1,665 requests, about $20.60 at `fast`. Text-layer pages are included so their diagrams get described.
- **How:** each PDF is sent in chunks of up to 25 pages with `paginate=True` and fenced synthetic image captions, then split back into pages. This took 29 pages in 6 s, against 22 pages a minute for per-page PNGs.
- **Mode:** a spike on 3 diagram pages compared four settings. `fast` with images on describes figures at the same 0.133¢ a page; `balanced` (0.40¢) also describes vector diagrams on slides, but its scanned-drawing captions were worse; `chart_understanding` added cost and changed nothing.
- **Output:** one `.md` per document under `~/funda-kb-work/md/`, mirroring the source tree, with `<!-- page N -->` markers and `> **Figure:**` blocks. The first per-page run (550 pages, no captions) is kept in `ocr_v1_nocaptions/`.

## Update 2026-11-12: More Data folder

The extra B.Tech folder (semesters 3–7: ME, HS, CS, CE, MH) goes through the same Datalab route.
- Books are included there on purpose (tech-3), as is students' own lab and project work.
- Output is sorted by department, course and type under `md/More Data/B.Tech`, outside the repo.
