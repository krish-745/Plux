---
id: I-402
type: insight
date: 2026-11-12
stream: 4
owner: tech-1
feeds: [3, 4]
links: [D002, T006, I-401]
---
# The embedder sees a third of our note text: embed notes in windows

**Question.** Group-and-tag (`pipeline/GROUP_AND_TAG.md`) made topic-sized notes of up to 600 words. `kb/cse_kbv1.md` §5 and §6 embed small child chunks instead of whole notes. Do we need to cut the notes again, or can each note be embedded as one vector?

**Setup.** 2026-11-12. All 1,248 notes in `work/06_text/notes.json`, tokenised with the tokenizer of `sentence-transformers/all-MiniLM-L6-v2` (the D002 default, `kb/src/kb/retrieval.py`). Its `max_seq_length` is 256 tokens (`sentence_bert_config.json`): text past that is dropped before embedding.

**Results**

| Measure | Value |
| --- | --- |
| Median note | 374 words, 729 tokens |
| 90th percentile / longest | 1,249 / 3,347 tokens |
| Notes over 256 tokens | 1,119 of 1,248 (90%) |
| Share of all note tokens past 256 | 67% |
| Tokens per word | 2.08 (OCR text, LaTeX, code) |

**Findings**
1. One vector per note leaves about two thirds of the note text out of dense search. A note whose answer sits in its second half cannot be found by meaning, only by keyword.
2. The notes do not need re-chunking. They stay the unit that is tagged, reviewed and shown. Only the vectors change: cut each note into windows of about 200 tokens, overlapping by 50, and embed each window. A hit on any window returns the whole note (cse_kbv1's "small-to-big").
3. Word counts mislead here: at 2.08 tokens per word, "150 words" is about 310 tokens, which is already over the limit. Cut by tokens, not words.
4. Cost: about 6,470 windows for all 1,248 notes, 5 MB as `halfvec(384)`. Well inside the size budget (I-401).

**Recommendation (confidence: high for the measurement, medium for the window size).**
- T006 stores note vectors per window (`note_id`, window number, vector), not one per note. Whether the windows live in `chunks` with a `note_id` or in their own table is the notes-and-chunks question in `kg/SCHEMA.md`.
- The context header (cse_kbv1 §5: course · module · skills · kind) counts against the 256 tokens, so the text part of a window is about 200 tokens minus the header.
- Window size and overlap are kept only if recall@5 on the gold set (cse_kbv1 §10) is at least as good as one vector per note. If D002's model changes, re-run this check: a model with a longer limit may not need windows.

**Not tested:** retrieval quality with windows against one vector per note (needs the gold set). The questions in `work/06_text/questions.json` were not measured.
