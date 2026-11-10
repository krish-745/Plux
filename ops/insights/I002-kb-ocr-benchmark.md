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
