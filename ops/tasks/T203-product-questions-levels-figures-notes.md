---
id: T203
type: task
owner: product-lead
status: doing
stream: 1
approver: product-lead
links: [T136, T105, T054, O4, O8, D019]
assigned_by: tech-lead
updated: 2026-12-03
---
# T203: Three product and data questions from the tech lead

The tech lead wants the product lead's view on each before deciding. Until then the current behaviour stays.

## 1. The Advanced level (O4, T136): checklist item, the tech lead decides after your view
- Two versions exist. `03` §3.2: **one hard pass plus one timed pass**. `04e` §5: **two different hard passes, one of
  them timed or mixed**.
- Which one should a student have to meet to be called Advanced, from the student's side (what "Advanced" should
  mean to them)? T136 gathers tech-2's measurements (I-506, I-507) for each option.
- Meanwhile the live proof preset stays `d017` (Merge-3); D019 is open too.

## 2. The figure rule (T105, R-039): do written descriptions of figures count?
- 1,093 questions that depend on a figure are hidden today (`e9a6d702`). Bank v34 (`eae1d07e`) accepts a written
  description of the figure in place of the image, which brings 632 of them back.
- Question: is a written description good enough for a student to answer fairly, or must the image itself be shown?
  It's a data and product call. T054's merge windows are held on it, so a quick answer unblocks tech-pm.

## 3. Notes coverage (O8, R1): which courses get notes first
- Notes exist for 10 of 364 CS courses; design and founder goals have none. Without notes, answers say "no notes yet
  for this course".
- Question: which courses get notes written first? The tech lead's suggestion: the courses in the demo goals' first
  two semesters. Your call on the order and who writes them.

**Done when:** each question has the product lead's answer recorded here or as a decision row.

## 4. The model's thinking level (added 3 Dec): your opinion, please
The tech lead wants your view on how much the model should "think" per reply (low, medium or high effort).
**What we measured** (`gpt-5.6-terra`, 3 Dec, $0.44, insight I-606 on branch `wbs/6.16-tune-plan`):

| Call | What it does | Low | Medium |
| --- | --- | --- | --- |
| guard | flags injected or off-topic messages | 20/20 | 20/20 |
| memory | pulls facts to remember | found 86%, 0 wrong | same |
| summary | folds an old chat | kept 11/11 changed facts | same |
| reply | the answer the student reads | 10/10 then 8/10 | 8/10 then 10/10 |

**Why medium didn't win:** the tests were too easy (low already scored full marks), and on short tasks the model
doesn't use the extra thinking at all (0 extra thinking tokens on guard and memory; about 25 more on replies).
**Next:** a harder test (about 20 tricky turns: vague multi-step requests, impossible requests with the nearest option,
messy Hinglish, "why did my plan change" with several causes), low vs medium vs high on replies, about $0.20.
**Questions for you:** (a) do students keep the low/medium/high "thinking" picker in the chat dock, or does the app
choose? (b) which tricky turns matter most to you for the harder test?

## Product lead's answers (3 Dec)
- **1. Advanced:** two different hard passes, one of them timed or mixed (`04e` §5).
- **2. Figures:** the product lead wants the figures themselves shown where the source images exist, cropped locally (no exam paper goes to any outside service). DATA is checking which source files we have; the answer follows here.
  - DATA found (3 Dec): the 1,093 stay in the DB, seed and graph with their skills; only serving skips them (`kb/src/kb/retrieve.py:56`). The v34 descriptions are the OCR model's own "Figure:" blocks. The OCR page images (about 4,196, `work/<graph>/02_ocr/`) were never committed and aren't on the DATA machine; questions carry no page reference, and there is no image field yet. Showing images needs that folder from the OCR run (tech-1), a question-to-image match (an earlier attempt matched 0 of 1,088 with confidence), an image field and seeded images.
  - Later on 3 Dec: the product lead is running the figure crop on the original PDFs themselves, locally, in a separate session (DATA's kit: `/tmp/funda-orch-data/research/figure-run/`). The images and the match come from that run; nobody else starts one.
  - Run 1 matched (S5, 3 Dec): run 1 covered 793 PDFs (ME 358, HS 428, CS 7). Of the 1,093, 28 match a crop with high confidence, all ME; 17 of those are clear of other gates and can serve once a person checks each image. 557 come from PDFs not in run 1. 441 of 446 CS past papers are unresolved; the old build dropped "unsolvable" questions, figure ones included, and those records are lost. A person must look at every crop before it ships (institute names and logos).
  - Next, in order: (a) count bank questions per CS past-paper PDF by hash, to find the papers that lost questions; (b) the product lead OCRs only those, plus the ME and HS PDFs behind the 557 (same kit and layout as run 1); (c) rerun the match over both runs; (d) step 2 for DATA and the tech lead: an image field in the data model, G1 and the seed stamp accept a checked image, and the item payload returns it.
  - Figures in Plux's answers (P2, raised 3 Dec): once the above lands, Plux can show a cited figure from a note or an outside book while talking. It's ticketed by the external-material orchestrator (below), for both internal and external sources.
  - Receipts: `/tmp/funda-orch-pl/reports/S5-figure-match.md`, `/tmp/funda-orch-pl/figures/matches.csv`, `/tmp/funda-orch-pl/ocr-batch2/OCR-BATCH2.md`.
  - Rounds 2 to 4 (3 Dec): 67 high and 167 medium of the 1,093 (`/tmp/funda-orch-pl/reports/S5-figure-match-r4.md`). The product lead wants far more: round 5 runs a Luna swarm that judges question-to-figure matches by meaning and lists the PDFs still needing OCR. **tech-pm looks at every matched image** before it serves.
- **3. Notes coverage:** DATA is counting notes per course for the goals; the order follows here. Still open: the product lead's call on which courses get notes first.
  - **Decided (3 Dec, delegated by the product lead to general_orch):** rank courses by served questions on skills that have no teaching source at all (the T224 gate number), and fill from the internal More Data zip (T215) and outside material (T213) before writing new notes. Order: (1) ME and Econ core courses on the demo goals, which have past papers and held questions now getting keys; (2) common maths, which every goal shares; (3) Quant, whose 63 skills have no material; (4) CS beyond GATE core. Design and Founder use outside guides and Studio assets, with no notes authored.
  - Counted on bank v53 (courses with notes of courses seeded): Mechanical about 15 of 36 (2,307 notes), Economics about 9 of 44 (480), CS about 15 of 372 (977), common about 12 of 78 (1,218), Design 0 of 41, Founder 0 of 52.
  - 3 Dec: the product lead's direction is that notes aren't the only source. Outside material (books, guides and lecture notes we scraped) should fill the gaps: put in the graph, linked to the bank, retrievable and citable by Plux. Today only CS, Design and Founder hold any (10,608, 453 and 141 files, last changed 21 Nov). ME, Econ and common hold none, and Plux answers only from notes. Quant, a Deep goal (SCO-17), has no graph or material at all. A separate external-material orchestrator audits this end to end and files its own tickets (`/tmp/funda-orch-pl/EXTERNAL-ORCH-PROMPT.md`). Whether Plux may answer from outside material stays the tech lead's call.
- **4. Thinking level:** (a) students keep the low/medium/high picker in the chat dock. (b) The tricky turns are the tech lead's call, chosen from what the data, evals and course branches show.
