# Internal + External Data: 1-Minute Overview

| Corpus | Status | Size | Files | Formats |
| --- | --- | --- | --- | --- |
| **Internal** | Scraped (TPC pending) | ~8.2 GB unique (~14.4 GB on disk incl. duplicate) | ~7,060 | Mostly PDFs; ~250 PPT/PPTX; ~140 images, zips, docx, avi |
| **External** | Planned, not yet scraped | ~5.5–10.5 GB raw (est.), ~0.7–1.3 GB text | — | PDFs (OCW zips, textbooks), markdown (git repos), JSON/XML dumps, CSVs |
| **Total** | | **~14–19 GB unique** | | |

## Internal sources

| Source | Content | Folder(s) | Size | Files | Structure |
| --- | --- | --- | --- | --- | --- |
| **Institute website** | Institute rules | `Insti-Rules/` | 5.2 MB | 3 | Flat (B.Tech ordinance, internship policy, NPTEL rules) |
| | Course curriculum | `course-curriculum/` | 32 MB | 45 | `<DEPT>/<Program>.pdf` + `manifest.json` |
| **ACC portal** | Notes, slides, PYQs, question banks, books, assignments, tutorials, lab manuals | `academic Scraped Files/` | 6.2 GB | 1,464 | Flat, `<timestamp>-<name>` |
| | Same files, reorganised | `academic_Structured_Scraped_Data/` | 6.2 GB (duplicate) | 1,464 | `B.Tech/<DEPT>/<COURSE>/<TYPE>/` (13 depts) + `_Unmapped/` |
| | Metadata | `resources.csv`, `courses.json` | <0.2 MB | 2 | CSV: `title, filePath, resourceType, courseCode`; JSON: course catalogue |
| **Library** | PYQs before 2018 | `Old Question Papers/` | 1.7 GB | 2,611 | `<Program>/<DEPT>/<COURSE>/<YEAR> (M.S./E.S.).pdf` |
| | PYQs 2018-19, 2023-25 | `POST 2018 Papers/` | 244 MB | 1,436 | `<DEPT>/<Year>/<Semester>/<Exam>/` + `download_summary.csv` (sha256) |
| **TPC** | Interview questions & resources | — | — | — | **Not yet scraped** |

**ACC resource mix** (`resources.csv`, 1,563 rows): Lecture slides 694 · PYQ 476 · Tutorial 138 · Notes 67 · Lab assignment 58 · Book 46 · Lab manual 36 · Assignment 31 · Question bank 13 · Other 4

## External sources (from `externalSourcesNewV3.md`; method in `scrapingPlan.md`)

| Source | Content | Folder(s) (planned) | Est. size | Licence status | Structure |
| --- | --- | --- | --- | --- | --- |
| **MIT OCW** | ~100 courses: career (V1), core Mech (36), core CS (13). Notes, slides, psets and exams with solutions | `raw/mit_ocw/` | 2.4–4.2 GB | ship_nc | `<slug>/` (official zip, unpacked) + `video_links.csv` |
| **Other courses** | CS50 ×5, Full Stack Open, Missing Semester, TU Delft OCW, HF LLM Course, Nand2Tetris | `raw/<course>/` | ~0.3 GB | ship / ship_nc | Repo tree or crawled pages |
| **Open textbooks** | OpenStax (business, stats, Python, physics, calculus), Think Stats/Bayes, D2L, Pro Git, SICP, Erickson, ODS, networks, Mech books | `raw/books/<book>/` | ~0.7 GB | ship / ship_nc | One PDF or markdown source per book |
| **Repos and guides** | Microsoft "for Beginners", Software Carpentry, cp-algorithms, interview handbooks, System Design Primer, Distill, GitLab Handbook, Open Practice Library, 18F, GOV.UK, Scrum Guide, SBA | `raw/<repo>/` | ~0.5 GB | ship | Shallow git clone (sparse checkout) |
| **Exercise banks** | OCW and CS50 psets, Exercism, Project Euler, SQL Murder Mystery, Microsoft quizzes, end-of-chapter questions | `raw/exercises/<source>/` | small | ship / ship_nc | JSON / markdown per problem |
| **Q&A and wikis** | Stack Exchange 2024-04 dump (SO tags, stats, DS, AI, SE, PM), Wikibooks, Wikiversity, Wikipedia glossary | `raw/stackexchange/`, `raw/wikimedia/` | 1.5–5 GB | ship (licence per item) | `<site>/posts/<id>.json`, `<book>/<page>.md` |
| **Research** | arXiv (licence-filtered), OpenAlex, Papers with Code archive | `raw/arxiv/`, `raw/openalex/`, `raw/pwc/` | 0.35–0.55 GB | per item / ship | Metadata JSONL + selected PDFs |
| **Skill taxonomies** | O\*NET, ESCO, ESCO↔O\*NET crosswalk | `raw/taxonomies/` | ~0.1 GB | ship | Official CSV/DB bulk files |
| **Link catalogue** | LeetCode, HackerRank, GfG, YC, PG, PM/eng/ML blogs, NPTEL, GATE papers, OSTEP, etc. | `config/link_catalogue.yaml` | <1 MB | link | One row per link: `name, url, persona, skills, summary_ours, cost` |
| **Pending licence check** | freeCodeCamp, BMC/Lean Canvas, OAPEN, Bar-Meir, Mechanics Map, Levin, Watt, DOAJ, Odin, mooc.fi, *Think Python* | — | — | verify | **Not fetched until verified** |

**Expected external mix (by size):** OCW course material ~40% · Stack Exchange/Wikimedia ~35% · textbooks ~10% · repos, research, taxonomies ~15%

## How the two fit together

| Need | Internal gives | External adds |
| --- | --- | --- |
| Degree subjects | Institute curriculum, ACC notes/slides, PYQs | OCW core Mech/CS, open textbooks |
| Exam practice | PYQs (2,611 old + 1,436 post-2018), question banks | OCW psets/exams with solutions, textbook problems |
| Career switch (P2) | TPC (pending) | CS50, DSA/ML/DL books, interview handbooks, SQL/stats exercises |
| Startup (P1) | Insti rules (incubation via policy) | OCW Sloan courses, OpenStax business, SBA, canvases |
| Recommendations | — | Link catalogue (LeetCode, YC, NPTEL, blogs…) |

## Joining the sources

- **Internal files:** raw file name = `basename(resources.csv.filePath)` → `courseCode` → `courses.json`.
- **Course codes:** normalise `CS2102` (ACC), `CS -421` (Library old) and `CS-2102` (Library post-2018) to one form. Department aliases: CS=CSE, CE=CEE, CB=CBE, MM=MME, HS=HSS.
- **External files:** one `manifest.jsonl` row per file: `source, item_id, file, url, personas, skills, track (career/core), licence_id, status, nc, sha256`.
- **Internal ↔ external:** map OCW course numbers and skill tags to internal course codes via `course-curriculum/` (e.g. OCW 2.051 ↔ internal Heat Transfer `ME-xxxx`).
- **Skills:** one shared skill tree (O\*NET/ESCO + V3 tags such as `heat_transfer` and `operating_systems`), so internal PYQs and external notes link to the same skills.
- **Dedupe:** by `sha256` across both corpora (drop the 6.2 GB internal duplicate folder from indexing). External raw data stays outside git (`~/funda-corpus/`).
