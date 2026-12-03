---
id: I002
type: insight
date: 2026-11-10
owner: tech-3
task: T001 Phase 1 (steps 1.2, 1.4, partial)
---

# OCR benchmark, first pass

Setup: 30 gold pages, seed-fixed and stratified (3 curriculum, 5 slides, 3 recent papers, 5 scanned notes, 8 scanned old papers, 2 scanned slides, 4 photos). The 11 pages with a text layer use that layer as the reference, scored by word F1 (order-insensitive). The 19 scanned or photo pages need a hand-corrected reference and have none yet.

## Results

| Engine | Pages scored | Word F1 | Cost | Time per page |
| --- | --- | --- | --- | --- |
| RapidOCR (local, CPU, Apache-2.0) | 11 text-layer pages | 0.85 mean (slides 0.80–0.94, papers 0.70–0.81, curricula 0.89–0.95) | 0 | about 5 s |
| Chandra `fast` (hosted) | 3 public curriculum pages | 0.96 / 0.84 / 0.85 | 0.3 ¢/page | about 3.6 s |
| Chandra `accurate` (hosted) | same 3 pages | 0.90 / 0.84 / 0.85 | 0.75 ¢/page | about 4.2 s |

$10 buys about 3,300 `fast` pages or about 1,300 `accurate` pages.

## What this does and doesn't show

- On these 3 pages Chandra shows no word-F1 gain over RapidOCR. The metric ignores tables, equations and layout, which is where Chandra is expected to win. Judging that needs the scanned gold pages with hand-corrected references.
- Character error rates are inflated by table markup and reading order, so word F1 is the headline number. Papers score lowest, so they need the better engine.
- 3 of the 4 photo files are not valid images (`LoadImageError`). They go to the reprocess list.
- Only public curriculum pages were sent to Chandra. No exam papers or lecture notes have left the machine.

## Next

1. The stream owner corrects the 19 draft transcriptions (drafts from local OCR) in `KB_WORK_DIR/gold`.
2. Rerun both engines on the full 30 and pick the route: Chandra `fast` for the highest-priority scanned pages, local OCR for the rest. The route stays provisional until Datalab's retention terms are known.
3. Set `KB_CHANDRA_MAX_PAGES` after the decision. Do not set it above 3,000 for `fast`.

## Addendum: scanned pages (references written by the stream's agent, 2026-11-10)

I read the page images and wrote reference transcripts for 3 of the 19 scanned gold pages, kept in `KB_WORK_DIR/gold/reference/`. Local RapidOCR scored:

| Page | Kind | Word F1 |
| --- | --- | --- |
| `pyq_scanned_01` | Old exam paper, low-quality scan, equations | 0.44 |
| `pyq_scanned_02` | Old exam paper, clean scan, printed | 0.87 |
| `notes_scanned_02` | Handwritten notes with a table and formulae | 0.22 |

- Local OCR is acceptable on clean printed pages. It drops spaces and mangles equations on poor scans, and it fails on handwriting.
- About 2.2k pages are scanned notes, which are mostly handwritten. Those, the phone photos and the poor-quality exam scans need a stronger engine than RapidOCR.
- 3 of 4 photo files are not valid images. Nothing is scored on them.
- The three references are too few for a bar. The other 16 scanned pages are still unreferenced.

Open: whether Chandra may receive exam papers and notes. Until Datalab's data-handling terms are checked, those pages stay local and the comparison on scanned pages is not run.

## v2: gold set rebuilt, Chandra scored (tech-3, 2026-11-13)

The Nov 10 gold files were never found on any machine, so the gold set was rebuilt in `KB_WORK_DIR/gold` (outside Git). The page IDs match v1, but the pages behind them are new.

**What changed from v1**

- **PDFs only.** 100 of 525 JPGs in the source data are random bytes, including all 4 gold photos, so photos are out.
- **CS, ME and HS only, and only documents with Chandra output**, because those are the departments the pipeline OCRs (`KB_OCR_DEPTS`). No curriculum is OCR'd, so 3 lab-manual pages replace the 3 curriculum pages.
- **Course spread.** Courses are spread within each category first; the 25 pages cover 20 courses. Page 1 of slides, notes and tutorials is skipped (cover pages), and a page needs at least 300 characters of OCR text, not counting figure captions.
- **No handwriting.** The one handwritten notes page was dropped: CS/ME/HS have a single scanned notes document. Handwriting is therefore untested.
- **Result:** 25 pages. 11 have a text layer (5 slides, 3 recent papers, 3 lab manuals) and 14 are scanned (8 old papers, 4 tutorials, 2 slides).

**References for scanned pages.** Claude (Opus 5.5) read each page image and transcribed it before seeing the Chandra draft, then reconciled the two against the image. Rules: math in `$...$`; tables as pipe tables; no figure captions, logos, watermarks, running headers or footers, or page numbers; line-end hyphens joined. Open points for tech-3 are in `reference/STATUS.md`.

**Scorer.** `ocr_bench.norm()` now ignores Markdown and LaTeX style, not just whitespace. Identical pages scored as low as 0.54 before because table dividers, `$`, `\times`, bullets and dot leaders were counted as words. Tests are in `kb/tests/test_ocr_bench.py`.

### Results: Chandra `fast` (chandra-fast-v2), word F1

| Pages | n | Mean word F1 | Notes |
| --- | --- | --- | --- |
| Scanned old exam papers | 8 | 0.992 | Misses: "passion" read as "passien", a whole header dropped (HS101), a course code dropped (CS372) |
| Scanned slides | 2 | 1.000 | Clean digital slides saved as images |
| Scanned tutorials | 4 | 0.925 | Two truss pages score 0.84 to 0.86 only because Chandra includes the IIT Patna logo text, which the references leave out |
| **All scanned** | **14** | **0.974** | Bar 0.85: met |
| Text-layer pages | 11 | 0.977 | Against checked references; 0.773 against the raw text layer. Bar 0.90: met |
| **All pages** | **25** | **0.975** | |

**The text layer is not ground truth.** It was wrong or incomplete on 7 of the 11 text-layer pages, so those references were checked against the page images too, using the text layer (not Chandra) as the draft:

- `pyq_text_01`, `pyq_text_02`, `pyq_text_03`: the text layer is an old scanner OCR ("L2xB" for "12x8", "intemet", out-of-order blocks). One of them misses a whole question.
- `slide_text_02`: the text layer turns the equations into stray symbols.
- `slide_text_04`, `lab_text_02`, `lab_text_03`: the text layer skips text inside figures (rotated labels, diagram labels, three character grids).

Chandra's own misses on these pages: it "corrects" the slide's spelling "Aggregration", reads `.asciiz "CS2102"` as `.asciir "CS2100"`, and leaves out the diagram labels on `slide_text_02`.

The scorer had a bug from the first fix: its HTML-tag rule treated code such as `Year<2005) ... >` as a tag and deleted the text between. It now matches real tags only, and also ignores code-fence languages and LaTeX `aligned` environments.

**Limits**

- 13 of the 14 scanned pages are clean prints or digital slides, so 0.974 overstates Chandra on poor scans.
- The references were drafted by a model, so a misreading that Chandra and Claude share would go unnoticed.
- Local RapidOCR was not rerun on v2.
- The OCR run (`KB_OCR_ROUTE=all`) has since sent CS/ME/HS documents, including exam papers, to Datalab. The "Open" item above is out of date: record whether that was approved.

**Next**

1. tech-3 signs off the open points in `reference/STATUS.md`.
2. Rerun RapidOCR on v2 for the route comparison.
3. Add poorer scans to the gold set; nearly all 25 pages are clean, so these scores are near the ceiling.
