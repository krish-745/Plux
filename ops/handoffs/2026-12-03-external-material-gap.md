# External material and Quant: gap report (3 Dec 2026)

For the product lead, from ext_orch. Phase 1 of the external-material brief: a read-only audit by 8 Luna lanes and one Sol, checked against code on `wbs/5.27-engine-integration` and docs on main. Two new data zips arrived mid-audit and are folded in (section 4). Receipts and lane reports are listed at the end.

## 1. The five gaps that hurt most

1. **Plux can't read anything outside course notes.** No external file's text was ever loaded. The graphs hold each outside file as a hash, a title and a skill tag, and the search index holds only titles and short summaries. Plux's default path can surface a resource's title and summary, but its fallback is notes-only (`prototype/api/rag.py:303-345`, `prototype/api/professor.py:651-665`, `prototype/api/plux/kgdata.py:47-50`). So Designer, Founder and Quant, which have no course notes, get "I don't have notes on it yet." Breaks DSY-01 (03e:56), the deep-goal "worked learning" rule (03g:69-76) and the PS §7 Data & Knowledge Base score.
2. **We can't prove what we collected reached the product (PS §6).** `kg/<g>/ext/sources.json` keeps a sha256 and a label but no archive path (`pipeline/ext_apply.py:76-84`). Only 15 of 6,675 zip files match a held source by name. There is no completeness count from the data zip to the release, which is exactly what PS.md:229 asks for.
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

## Receipts

Lane reports: `/tmp/funda-ext/reports/L1`-`L7`, `S0-audit.md`. L8 measurement: `/tmp/funda-ext/out/L8/measure.csv`. Code refs at `origin/wbs/5.27-engine-integration` `7dbf34ca`; docs at `origin/main` `7485e496`; unified backend `efb2f428` (ext trees identical). New-zip summary: `/tmp/funda-ext/out/newdata_summary.py`.
