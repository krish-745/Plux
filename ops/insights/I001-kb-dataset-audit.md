---
id: I001
type: insight
date: 2026-11-10
owner: tech-3
task: T001 Phase 0 (Gate A memo)
---

# KB dataset audit (Gate A)

Source: `kb inventory` on the full raw data (7,066 files, 15 GB). Numbers only. Nothing was sent to any API.

## After dedup (canonical files, exclusions removed)

| Bucket | Files | PDF pages | Text-layer pages | Pages needing OCR |
| --- | --- | --- | --- | --- |
| Structured course resources | 1,356 | 57,558 | 36,606 | 20,952 (5,157 are BOOK) |
| Old question papers | 2,566 | 4,768 | 693 | 4,075 |
| Papers after 2018 | 1,409 | 2,911 | 2,330 | 581 |
| Curricula | 46 | 3,113 | 3,002 | 111 |
| Flat scraped copies not in the structured tree | 3 | 3,426 | 3,367 | 59 |
| Rules | 3 | 14 | 14 | 0 |

- 7,035 files hashed, 5,389 unique. The flat `academic Scraped Files` copy is almost entirely duplicate (3 unique files).
- **OCR need excluding BOOK: about 20.6k pages.** Of these, about 10.3k are lecture slides, 4.1k old papers, 2.2k notes and 0.6k recent papers. Including BOOK adds 5.2k.
- Not counted: 50 images (JPG/JPEG) and image-only slides inside `.pptx`/`.ppt` (95 + 15 files). They need OCR as well.

## Exclusions and flags

- Excluded automatically: 31 junk or video files, 6 personal documents (CV, resume, cover letter), 1 script containing a personal path.
- 57 files are `review_needed` (names containing report/experiment/personal). The stream owner decides.
- 36 errors: 24 zips fail to open (BadZipFile), 6 PDFs fail to open, 4 render errors, 2 broken page trees. These go to a reprocess list.
- 63 files in the structured tree have no parsable course code.

## Decisions needed (Gate A)

1. **OCR budget and order.** Proposed order: PYQ and question banks, tutorials and assignments, notes, lecture slides. Chandra gets the head of the list up to a page cap set from its real per-page price (pending a web check), and local OCR on the GPU takes the rest.
2. **BOOK policy.** Proposed: use the existing text layer only, no OCR, dev-only, never shipped.
3. **The 57 review-needed files** and the exclusion list above.
4. **Bad zips and PDFs:** try repair once, then log and skip.

## Provider facts (web check 2026-11-10; unverified items are marked)

| Topic | Finding |
| --- | --- |
| Chandra hosted API price per page | **Not found.** Read https://datalab.to/pricing before setting `KB_CHANDRA_MAX_PAGES` |
| Chandra free credit | Sources conflict: billing docs say a monthly allowance ($10 with a personal email, $20 with a work email, resets every 30 days); the repo README says about 5,000 pages a month. Check the account dashboard |
| Chandra data retention and training | **Not stated** in the docs. Ask Datalab or read the ToS before sending any institute material |
| Chandra open weights | Modified OpenRAIL-M: free for research, personal use and startups under $2M, and not for competing with Datalab's API. Not safe to assume for anything that ships |
| OpenRouter free models | 50 requests a day, rising to 1,000 a day after buying $10 of credit (lifetime). Providers are chosen to avoid logging "when possible" |
| Gemini free tier | Limits and training terms **not verified**. Check https://aistudio.google.com/rate-limit |
| PaddleOCR-VL / PP-StructureV3 | Apache-2.0. Needs a GPU. An 8 GB card looks feasible in one third-party report. WSL2 and throughput not verified, so measure in Phase 1 |
| Embedding models | BGE-M3 and bge-small-en-v1.5 are MIT; all-MiniLM-L6-v2 is Apache-2.0. Serving behind LiteLLM (Ollama or TEI on CPU) not yet researched |

Consequences for the plan:

- A 1,000-requests-a-day LLM budget is tight for Phases 5 and 7, so batch several items per call.
- Chandra's retention terms are unknown, so the first OCR benchmark should use only public material (curricula and rules), not PYQs or lecture notes.
