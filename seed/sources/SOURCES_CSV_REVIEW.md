# data/sources.csv: what is in it, what is not

Built by `seed/sources/build_data_sources.py` (`python -I seed/sources/build_data_sources.py`), checked by `seed/sources/test_data_sources.py`. It reads `seed_data/` and the local scrape folders (`FUNDA_EXTERNAL`, default `Downloads/funda-interiit/External Scrapped Data`), which are not shipped. The older `build_sources.py` no longer writes `data/sources.csv`.

**Rule:** a source gets a row only if a row in `seed_data/` (or the academic rules those rows rely on) points to it.

## Included (508 sources)

| Kind | Sources | What it is | How it is traced |
| --- | --- | --- | --- |
| external | 384 | MIT OCW courses (one row per course and term), NPTEL, GitHub repos, Wikibooks, Wikipedia, Stack Exchange, LibreTexts, books, PRS, World Bank WDI | `kg_resources`, `documents`, `kg_notes`, `kg_courses` with a URL, resolved by hash or URL to the scrape manifest and `items.d`; else grouped by site or course |
| institute | 44 | Notes, assignments, tutorials, exam papers, labs, course catalogue (one row per programme graph and type) and the rules documents (curricula, NPTEL circulars) | `documents`, `kg_notes`, `kg_question_sources`, `kg_questions`, `kg_courses`, `seed/rules/sources.csv` |
| generated | 76 | Code-written question families, the skill graph, the 768-d embeddings | question ids `g_<family>_n`, shipped graph and vector files; generator code is in `prototype/seed_data/generators/` |
| authored | 4 | `SRC-RULES-O` (the current regulations, one document approved by the competent authority), two hand-written UPSC MCQ families, team-written study notes | `data/knowledge_base/academic_rules.md`, `kg/upsc/keys.json`, `kg/packs/notes` |

Every question, resource, document, note, question source and course in `seed_data/kg/*` resolves to a row.

## Not included, on purpose

- Student profiles and the survey (not in `seed_data/`).
- The `seed/*.csv` files marked `SAMPLE DATA`.
- The rules tables themselves (only their sources are rows); raw scrape the graph does not use; `experiments/`.

## Known limits

1. **Hashes.** For grouped sources the SHA-256 is a hash of the sorted file hashes (or URLs) of the rows used, not of one file. For generated rows it is a hash over the shipped generator files (path relative to the generators folder, then bytes). `SRC-RULES-C` (combined curriculum) has no local snapshot, so its hash is `not on file`.
2. **Dates.** 151 + 86 external rows carry the real scrape date (2026-11-11 or 11-15), 50 the archive file date (2026-12-02). About 100 have no scrape record: they show the date the row first entered the repo (2026-11-30 and a few others), which is an upper bound, not a fetch date. The columns that explained this were removed, so say it in the data-quality report.
3. **Institute rows** use one placeholder locator (`https://<ACADEMIC_CELL>.<INSTITUTE>.ac.in/`; rules documents `https://<INSTITUTE>.ac.in/`). Dates are 2026-11-17 (internal catalogue last checked) or the register date. Consent for the institute text is held in the private master record, not in this repo.
4. **Licences.** 36 `link_only` sources hold only a link. Two no-derivatives sources (jakevdp.github.io, sre.google) hold only a title, our own one-line description and a link. About 3,100 rows of non-commercial text ship in the knowledge base.
5. **`SRC-RULES-O`** is dated 2026-12-06 as the approval date. The signed copy stays in the private master record and is not shipped.
6. **Heuristics.** Shared question stems with no source field are mapped from their id; derived questions are credited to the notes of their graph. Spot-check.
7. **Seed rows carry no `source_id`.** Traceability goes through the shipped hashes and URLs, not a column.
8. **Old registers.** `seed/sources/{collections,file_sources,past_papers}.csv` predate the UPSC graph and are stale; they are not part of the submission. Two tests in `test_build_sources.py` fail for that reason.
