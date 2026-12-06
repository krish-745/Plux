# Knowledge base

The course catalogue, the academic rules and the learning resources the knowledge graph is built from. Everything here is text. The folder has no PDFs, slides, images or spreadsheets, and it does not include the raw collection.

## What is in this folder

| Path | What it holds |
| --- | --- |
| `courses.csv` | One row per course in the graph, taken from the final seed data (`prototype/seed_data`): code, title, programmes, department, type (core, elective, open elective, external), semester, semester offered (odd, even, both), LTPC, credits, mode (offline, online, blended, or "not published" where the seed has no value), prerequisites, syllabus topics, and the skills the course teaches (first 10 plus a count). Institute courses use anonymised codes (`CSX08` style). Open-course entries are marked `external`. An empty cell means the seed has no value. |
| `academic_rules.md` | The B.Tech ordinance and revised curriculum rules, as one document. |
| `learning_resources/external/` | Text of open learning material: lecture notes, course pages, textbooks, documentation and Q&A posts. Files named `recovered-*` hold items the graph uses that were found in the original archives. |
| `learning_resources/lecture_notes/` | Lecture notes from the knowledge graph, taken from OCR of scanned notes. |
| `learning_resources/internal_ocr/` | OCR text of institute course material, limited to courses in the graph. |

## What was kept and what was left out

Kept: text of the material the graph uses. Resources that can only be linked, not copied, have no text here.

Left out:
- Original files such as PDFs, slides and past papers.
- Past-paper text, and the student work found in the notes.
- About 100 tutorials and assignments the graph refers to but that we could not locate.
- Scanned PDFs with no text layer.
- Scraped material the graph does not use.
- Data tables and notebook outputs.

## Rows and licences

Every learning-resource row has `doc_id`, `source`, `title`, `licence_id`, `nc`, `status`, `url`, `sha256` and `text`.

- `ship`: an open licence.
- `ship_nc`: a non-commercial licence, with `nc = true`. Check the licence before reuse.
- `unverified`: a licence we could not confirm.
- `internal`: institute material with no published licence.

The `sha256` ties a row to its entry in `data/sources.csv`.

## Anonymisation

Text was scrubbed before it was written. Emails, phone numbers, roll-number patterns, Devanagari text and institute names were removed or replaced. Real course codes were replaced with the anonymised codes. Home-directory paths and replacement characters were removed.

## Rebuilding and checking

The build scripts are in `scripts/kb/`.

- `python scripts/build_knowledge_base.py --check` verifies the folder against the seed on one or more git refs, and needs no raw files.
- `python scripts/build_knowledge_base.py --build --ext-dir DIR --int-dir DIR --rules-md FILE` rebuilds the folder from the raw collection.
- `python -m pytest scripts/kb` runs the tests.
