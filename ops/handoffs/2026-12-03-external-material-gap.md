# External material and Quant: gap report (3 Dec 2026)

For the product lead, from ext_orch. Phase 1 of the external-material brief: a read-only audit by 8 Luna lanes and one Sol, checked against code on `wbs/5.27-engine-integration` and docs on main. Two new data zips arrived mid-audit and are folded in (section 4). Receipts and lane reports are listed at the end.

## 1. The five gaps that hurt most

1. **Plux can't read anything outside course notes.** No external file's text was ever loaded. The graphs hold each outside file as a hash, a title and a skill tag, and the search index holds only titles and short summaries. Plux's default path can surface a resource's title and summary, but its fallback is notes-only (`prototype/api/rag.py:303-345`, `prototype/api/professor.py:651-665`, `prototype/api/plux/kgdata.py:47-50`). So Designer, Founder and Quant, which have no course notes, get "I don't have notes on it yet." Breaks DSY-01 (03e:56), the deep-goal "worked learning" rule (03g:69-76) and the PS §7 Data & Knowledge Base score.
2. **We can't prove what we collected reached the product (PS §6).** `kg/<g>/ext/sources.json` keeps a sha256 and a label but no archive path (`pipeline/ext_apply.py:76-84`). Only 15 of 6,675 zip files match a held source by name. There is no completeness count from the data zip to the release, which is exactly what PS.md:229 asks for. *Update, same evening (T211 built locally on `wbs/4.9-ext-registry`):* matched by sha256, all 11,202 held rows trace to a zip member with a licence (ship 8,242, ship_nc 2,960). But only **1,202 of the 6,675 External PDFs** are held; 5,473 aren't (C_Core_Mech: 31 held paths of 8,207). Most held rows are web pages and repo docs in B_SDE_AIML.
3. **ME, Econ and common have no external material at all.** No `ext/` tree for any of them, though `C_Core_Mech` (3,059 PDFs) is the biggest folder. At least 46 Core Mech files (matched by name) sit in the CS graph instead. In the served bank, 950 ME, Econ and common items (common 564, Econ 225, ME 161) have no teaching source on any tested skill.
4. **One bank item in five has no teaching source.** In the served v46 package, 3,010 of 14,629 items (20.6%) have no note and no resource on any tested skill. 4,876 more lean on external resources only. Just 1,635 items carry a direct link to a note. Nothing gates this today.
5. **Quant is built but not joined up.** The Quant goal exists (`kg/cs/goals.json:2414`, 240 skills against the PRD's ~300). So do about 560 items with code-checked answers, a timed mock (80-item sprint, probability and EV, sequences, one market-making round) and the M20 game. But no Quant item links to a teaching source, and the Quant families don't appear in the CS graph's served question data. There's no M4 GRE quant paper (the 100-item selector exists, but nothing routes to it). Studio M21 and M22 aren't standalone, and no Quant card has been run end to end.

Also important:
- **UPSC had no material** in the first zip. The new V2 zip fixes this (section 4).
- **To-dos and plan steps** can show verified external catalogue rows (`prototype/api/todos.py:133-146`). Where nothing matches, they fall back to a 30-minute default step (`engine2/fit_band.py:53-56`). There's no "5 problems from set X" or timestamped lecture step.
- **Mock review, Arena and Notebook** have no "learn this" link and no "make me notes" from sources (MOCK-01, M21, NB-09).

## 2. Corrections to the brief

| Brief said | Measured | Evidence |
|---|---|---|
| Quant has nothing at all | Goal node with 240 skills, about 560 items, mock blueprint, M20 game, 100 GRE items, 10 cohort150 Quant profiles | L7; `bank/mocks/blueprints/goal_quant.json` |
| cs resources 13,934 | 13,916 resource records with skills (9,769 distinct sources) | L1 A2 |
| Nothing external changed since 21 Nov (2ba2879d) | `sources.json` unchanged; resource rows grew (+156 cs, +80 design, +27 founder); last change `cd9c77dc` (1 Dec) | S0 C |
| `kg/gates/served_completeness_quarantine.json` | Not on the integration branch; only on the bank branches v47+ (`d764bf6b`), which aren't merged yet (integration serves v46) | L6 B |
| ~6,675 External PDFs | Confirmed: A 460, B 1,739, C 3,059, D 1,348, E 69 | L1 |

## 3. Text extraction: OCR is small

All 6,675 External PDFs measured locally (pdftotext, first 5 pages, character counts only):

| Band | Files |
|---|---:|
| Digital (≥ 200 chars/page) | 6,259 |
| Thin (20-200, mostly slides) | 305 |
| Scanned (< 20) | 111 |

Only **86** scanned files are notes-like (books, chapters, guides, lecture notes, slides): CS 40, ME 25, Founder 21. Their zip paths are in `/tmp/funda-orch-pl/ocr-batch3/scanned-external.txt`. The 212 thin notes-like files have some text and aren't on the list. The V2 zip hasn't been measured yet. Of its 5,565 files, about 2,600 are already text (wiki, md, html, rst), and its 2,890 PDFs get the same check in Phase 3.

## 4. The two new zips

**`More Data V2(External).zip`**: 5,389 unique files, each with a licence (`ship` 2,261, `ship_nc` 3,128), sub-area, doc type and micro-skill in `_index/manifest.csv`.

| Field | Files | Moves |
|---|---:|---|
| F_Quant | 1,526 (chapters 463, notes 320, wiki 228, psets 112 + solutions 36, exams 60 + solutions 49) | SCO-17, 03g:72 Quant sources, reverse sourcing for Quant items |
| G_UPSC | 722 (G6 Science and technology is empty) | SCO-16, the off-catalogue track (02:84) |
| H_Core_Engg (GATE CE, CH, EE, EC) | 3,059 | SCO-15; H2 Engineering maths also feeds common and ME |
| C_Core_Mech, D_Core_CSE extensions | 258 | ME and CS ext |
| E_Design_UX (W3C ACT rules, manual) | 95 | Designer |

**`More Data(Internal).zip`**: 9,949 new files. About 600 are teaching material we'll use: Notes 288, Lecture_Slides 235, Books 42, Tutorials 58, PYQ 44, Assignments 7. These fill notes gaps (T203 §3) and add PYQs. We skip ME3101's 8,600 Code_and_Data files (lecture8 images and datasets) and the 393 lab and code files, because they aren't teaching text.

**23 files flagged `review=yes` (possible duplicates, held until someone checks them):**

| Dept | Course | Type | Dedup signal | sha256 |
|---|---|---|---|---|
| CS | CS2204 | Lab | same course name, no text, size 0.15 | `bddd87913239` |
| CS | CS3102 | Notes | same course name, no text, size 0.32 | `8af1c64427bd` |
| CS | CS3102 | Notes | same course name, no text, size 0.63 | `0dae929a9912` |
| CS | CS3102 | Notes | same course name, no text, size 0.37 | `af8db80b1fab` |
| CS | CS3104 | Lab | same course name, no text, size 0.80 | `e37ee2fa88f0` |
| CS | CS3104 | Lab | same course name, no text, size 0.02 | `433acf61488e` |
| HS | HS2209 | Notes | same course name, text 0.79 | `7b584d84fa1a` |
| HS | HS2209 | Notes | same course name, no text, size 0.18 | `2671b073a381` |
| HS | HS3102 | Books | page images match, different name | `843801e887d4` |
| ME | ME2201 | Lab | content in existing 0.65 | `d572b88e9da0` |
| ME | ME2203 | Lecture_Slides | content in existing 0.74 | `cc3d8fac3e42` |
| ME | ME2204 | Lab | content in existing 0.54 | `036919c8af8a` |
| ME | ME2204 | Notes | content in existing 0.64 | `5496967f9039` |
| ME | ME3101 | Lecture_Slides | same course name, no text, size 0.00 | `b14ce502687f` |
| ME | ME3101 | Lecture_Slides | same course name, text 0.44 | `2948e3246d16` |
| ME | ME3101 | Lecture_Slides | same course name, no text, size 0.00 | `8b4b018b9ecc` |
| ME | ME3101 | Lecture_Slides | content in existing 0.75 | `523544450e6d` |
| ME | ME3101 | Notes | same course name, text 0.49 | `74ba6457a217` |
| ME | ME3102 | Notes | content in existing 0.63 | `20ddf089f5f0` |
| ME | ME3102 | Notes | content in existing 0.61 | `65af33743603` |
| ME | ME3102 | Notes | content in existing 0.77 | `d3898c0b34f6` |
| ME | ME3102 | Notes | content in existing 0.60 | `cc53d2a1d1ac` |
| ME | ME3102 | Tutorials | content in existing 0.76 | `4d18218440bb` |

## 5. PRD v2 rows, today

| Rule | Status | Why |
|---|---|---|
| DSY-01 (03e:56): every item has an explanation and a "learn this first" | Missing | 3,010 items have no source; no item-level link field |
| DAT-10 (03e:48), TODO-01..05 (04b:141-209) | Partial | Catalogue rows only; no problem-set or timestamp steps |
| OUT-01..16 (03) | Partial | Outside steps exist; return and evidence not checked |
| KG-02 readiness (04:72) | Partial | No external-coverage number per graph |
| SCO-15 GATE core | Missing → V2 zip fills it | No CE, CH, EE or EC material before |
| SCO-16 UPSC, off-catalogue (02:84) | Missing → V2 zip fills it | No UPSC folder in the first zip |
| SCO-17 Quant, PER-07, 03g:63-91 | Partial | Built, not linked, no M4, M21 and M22 not standalone |
| MOCK-01, M4 (03:96) | Partial | Quant mock yes, GRE quant paper no |
| NB-09 (03:324) | Missing | No source-grounded "make me notes" |
| PS §6 (:229) cited data and completeness | Partial | Licences are in the manifests; no archive-to-release count |

## 6. Decisions to note

- **Collection freeze.** Your 3 Dec line on T034, T041 and T126 says the data we hold is complete. The brief's Quant step 2 says to collect new sources. With the V2 zip (1,526 Quant files plus OCW 18.05, 6.041SC and 15.401 in the first zip), Phase 3 plans **no new collection**. Say if you want more.
- **Plux grounding rule** (notes only → notes plus external) is the tech lead's call. It goes as a decision packet; I won't build it before their yes.
- **No-licence sources stay link-only** (OpenStax, NPTEL, per the V2 README). `ship_nc` (CC BY-NC-SA) files can be used in a non-commercial submission, cited.

## 7. Selection: use the data selectively, not all of it

Product lead, 3 Dec: "Just because I gave you data doesn't mean you use all of it." A file goes into a graph or the index only if it passes all five tests:

1. **PRD need.** It maps to a skill on a goal we target (Deep or Strong in 02 §SCO, plus 03g) and to a surface that uses it. No skill and no surface means it's out.
2. **Fills a gap.** Add only where a skill is short: aim for 2-3 teaching sources and enough questions for its quick check and mock (T192 supply numbers). A skill that already has good notes gets at most one outside source.
3. **Best per skill.** Rank the candidates: worked solutions and answer keys first (they also fix bank items), then textbook chapters and lecture notes, then guides, slides and transcripts, and wiki pages and articles last. Prefer `ship` over `ship_nc` when two tie.
4. **No near-duplicates.** Skip anything that repeats a held source (`also_in_data.csv`, sha256, same course).
5. **Earns its place.** Run the retrieval gold set (`evals/retrieval_port/`) and the bank-linking eval (T216) before and after each batch. If a batch makes either worse or adds noise to the top results, cut it back.

Skipped files stay in the zips. Nothing is deleted.

**First pass, V2 zip, by index fields only (`/tmp/funda-ext/out/select_v2_items.py`).** This applies tests 1, 3 and 4 at source level: a course or book is one source, with up to 3 sources per V6 micro-skill. Tests 2 and 5 need the per-skill gap counts and the evals, so they run inside T212-T215 and will cut further. These numbers are an upper bound.

| Field | Candidates (sources / files) | Kept so far (sources / files) | Why kept | Dropped and why |
|---|---|---|---|---|
| F_Quant | 36 / 1,526 | 30 / ≤ 1,392 | Chapters 463, lecture notes 256, solved psets and exams; 53% `ship` | 6 sources that are 4th or later for their skill (MIT 14.381, 14.382, 14.384; Wikibooks *Statistics Ground Zero* and *Financial Derivatives*; the F2 wiki glossary); 29 psets and exams with no solution |
| G_UPSC | 30 / 721 | 25 / ≤ 618 | Lecture notes, guides, PRS and OWID articles; 51% `ship` | 5 lower-ranked sources (Wikibooks *Macroeconomics*, *Ethics for IT Professionals*, the *Civil Services Handbook*, World Bank CSVs, a G7 glossary); 11 unsolved psets and exams |
| H_Core_Engg | 78 / 3,058 | 63 / ≤ 2,436 | Lecture notes 862, chapters 220, solved psets 144 + 271 practice files paired with solutions | 15 sources beyond the top 3 per skill (Kuphaldt Vol II, Wikibooks *Circuit Theory* and *Electronics*, wiki glossaries); 139 unsolved psets and exams. Wait for test 2: no core-branch graph exists yet (T213) |
| C_Core_Mech ext | 6 / 49 | 6 / 49 | Only source per skill | None yet; test 2 decides against ME notes |
| D_Core_CSE ext | 6 / 35 | 6 / 35 | Only source per skill | None yet; CS already holds 10,608 sources, so test 2 likely cuts most |
| E_Design_UX (ACT rules) | 95 files | Pending | Designer accessibility skills | Test 2 against the existing 453 design sources |
| Already held (`also_in_data.csv`) | 36 sources | 0 | Already in the first zip | Duplicates |
| Internal More Data | 9,949 files | ≤ 674 teaching files | Notes, slides, books, tutorials, PYQs for courses with gaps (T203 §3) | ME3101's 8,600 Code_and_Data images and datasets, 393 lab and code files, 23 `review=yes` held |

The micro-skill column in the V2 manifest is coarse (20-31 skills per field), so ranking within a book (which chapters) happens after T214 maps micro-skills to graph skill ids.

**Final pass (3 Dec, night; T212-T214 on `wbs/4.14-ext-combined`).** Tests 1-4 ran at source level, then per chunk: a chunk is kept only if its text matches a target skill short of supply. Test 5's retrieval gold needs the DB, so it's pending. The bank-linking count moved as shown below.

| Field | Candidates (sources / files) | Already tagged by tech-1 | Loaded (sources / files) | Why kept; dropped |
|---|---:|---:|---:|---|
| F_Quant | 36 / 1,526 | 66 files | 12 / 135 | Short Quant and econometrics skills with matched chunks. Dropped: courses already held, chunks matching no target skill, and skills already at their cap. Solutions go to T216 links only |
| G_UPSC | 31 / 722 | 1 | 26 / 582 staged; 1 Econ chapter loaded | Staged in `kg/upsc/ext`, which nothing serves until a graph owns UPSC |
| H_Core_Engg | 79 / 3,059 | 37 | 3 / 17 | H2 engineering maths on existing leaves. CE, CH, EE and EC are held for an owner |
| C_Core_Mech | 8 / 191 | 14 | 7 / 27 | Mechanics and control, matched; duplicates and skills with enough supply dropped |
| D_Core_CSE | 7 / 67 | 18 | 4 / 6 | CS already holds most of it |
| First zip (A5 finance, A7 communication) | n/a | n/a | 2 / 14 | Evidenced Econ finance and common communication |

- **Text:** 35,610 chunks; 1,829 first-zip and 227 V2 graph/source pairs yielded matched chunks. Eligible by default (published covers): CS 32,438 (Quant 5,272), Founder 1,257, Design 1,021, Econ 284, Common 202, ME 57. Strict approval: 0, since all sources are still `proposed`.
- **Quant:** 177 of 240 goal skills have external material. 63 still have none (`/tmp/funda-ext/out/B3/quant_skill_without_external_material.txt`).
- **Bank items with a teaching source (T216):** 1,628 → 11,742 of 14,344. The rest are 2,602 named exceptions, before the combined rebuild.
- **Internal More Data:** T215 is running.

## 8. Crosswalk: every PRD v2 row this work touches, and its ticket

Every new ticket has an owner (a handle), a stream from `ops/streams.yaml` and a "Done when" line. T224 adds these rows to T191's readiness crosswalk (`evals/readiness/`) rather than starting a new one.

| PRD v2 row | What it needs | Ticket(s) | Owner | Stream |
|---|---|---|---|---|
| PS §6 (:229): cited data, completeness check | Zip → held → linked → indexed count, licence per file | T224, T211 | product-lead | 2, 4 |
| KG-01 (04): graphs carry material for every goal | ext trees for ME, Econ, common, core branches | T213, T214 | product-lead | 4 |
| KG-02 (04:72): readiness per goal | External coverage rows in the readiness crosswalk | T224 (extends T191), T217 | product-lead | 2, 4 |
| SCO-15: GATE for core branches | H_Core_Engg material, selected | T213 | product-lead | 4 |
| SCO-16 and off-catalogue track (02:84): UPSC | G_UPSC material, selected | T214 | product-lead | 4 |
| SCO-17, PER-07 (02:63, :134): Quant | Goal at ~300 skills, items served, sources | T214, T217 | product-lead | 4 |
| 03g:72, :91: Quant node and defaults | New nodes, defaults wired | T217, T218 | product-lead | 4, 5 |
| 03g M20, M21, M22 | Market-making and proofs in Studio, sprint in Arena | T218 | product-lead | 5 |
| 03:96 M4, MOCK-01: GRE quant mock, review links | Blueprint, route, "learn this" after a mock | T218, T216 | product-lead | 5, 4 |
| 03g:69-76: worked learning for deep goals | Retrievable external text | T212, T220 | product-lead, tech-lead | 4, 6 |
| 03e DSY-01 (:56): explanation and "learn this first" per item | Item → teaching source, both ways | T216, T221 | product-lead | 4, 6 |
| 03e DAT-10 (:48), 04b TODO (:141-209), OUT-01..16 | Sourced Learn and practice to-dos | T219 | product-lead | 5 |
| 03:232: resource-style preference | Respected in to-do choice | T219 | product-lead | 5 |
| NB-09 (03:324): make me notes | Cited chunks into Notebook | T221 | product-lead | 6 |
| 03b, 04d: Plux grounding | Notes plus external, cited | T220 (decision), T221 | tech-lead, product-lead | 6 |
| T203 §3: courses with no notes | Internal More Data notes | T215 | product-lead | 4 |
| T203 step 2 (P2): figures shown | Cited figures from sources | T223 | product-lead | 6 |
| Frontend surfaces for all of the above | Reads the backend contract | T222 | product-lead | 1 |

No row is left without a ticket.

## Receipts

Lane reports: `/tmp/funda-ext/reports/L1`-`L7`, `S0-audit.md`. L8 measurement: `/tmp/funda-ext/out/L8/measure.csv`. Code refs at `origin/wbs/5.27-engine-integration` `7dbf34ca`; docs at `origin/main` `7485e496`; unified backend `efb2f428` (ext trees identical). New-zip summary: `/tmp/funda-ext/out/newdata_summary.py`.
