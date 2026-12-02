# PRD v2 data completeness and verification

**2 December 2026 · Release status incomplete**

## Reconciled bank v38

The package has **4,987 notes** with populated text and resolving source documents. The 20 additional priority notes and seven original course notes extend coverage in Computer Science, Mechanical and Economics. The seven course notes cover Dynamics, Thermodynamics, Engineering Materials, Probability and Stochastic Processes, Econometrics II, International Trade and Investment, and Categorical Data Analysis. They link to 24 syllabus skills. The human audit has **0 primary labels** and **0 paired labels**. [Bank v38 manifest](../kg/releases/bank_v38.json)

| Programme | Catalogue entries | Courses with notes | Courses with PYQs | Courses with tutorials | Courses with assignments |
| --- | ---: | ---: | ---: | ---: | ---: |
| CSE | 129 | 30 | 29 | 5 | 3 |
| AI & DS | 126 | 30 | 30 | 5 | 3 |
| Mechanical | 111 | 29 | 27 | 13 | 13 |
| Economics | 108 | 24 | 21 | 8 | 8 |

One populated item meets the presence criterion. Programmes share courses, and the catalogue counts include electives.

| Question source | Packaged | Machine-checked | Machine-checked share |
| --- | ---: | ---: | ---: |
| Past papers | 3,268 | 278 | 8.5% |
| Tutorials | 507 | 21 | 4.1% |
| Assignments | 756 | 3 | 0.4% |
| Derived items | 1,635 | 1,482 | 90.6% |
| Generated items | 4,963 | 4,949 | 99.7% |
| **Total** | **11,129** | **6,733** | **60.5%** |

The PYQ queues contain 44 objective items with an unverified stored key, 416 with key-only structural failures and 688 with missing context. Printed dates in three exact-match archive PDFs supplied exam years for 26 items, leaving **1,141 PYQs without an exam year**. Of those, 318 have an exact archive match whose exam year is still unverified. The other 823 have no exact match in the ZIP. [Archive exam date receipts](../kg/gates/pyq_archive_exam_dates.json)


Bank v38 repairs four existing PYQs. It removes a visible marked choice from the deque prompt, corrects an IPv4 subnet answer to the only separating mask, specifies the integer-division convention in a postfix question, and presents a two-field C program output as short practice. The four stay proposed while the full blind-solver release evidence is pending. The upgrade applies only to matching v37 rows and preserves edited prompts, keys and solutions. [Repair receipts](../kg/gates/pyq_repairs_v38.json)

## What the source archive adds

The full source scan hashed **231,682 ZIP payload files** after ignoring archive directory entries and operating-system metadata. The campus manifest identifies **2,304 distinct course files** and **13 institute files**. All 2,317 hashes match actual archive bytes. Six match at a different path than the manifest records. **141 of the campus files** have material in the seed by exact source hash.

| Campus source type | Files in archive | Files with material in seed | Files outside graph registry |
| --- | ---: | ---: | ---: |
| Past papers | 1,016 | 90 | 926 |
| Lecture slides | 432 | 43 | 388 |
| Notes | 295 | 0 | 295 |
| Labs | 193 | 2 | 191 |
| Tutorials | 150 | 5 | 145 |
| Assignments | 66 | 0 | 66 |
| Books, code and data, videos and other course material | 152 | 1 | 151 |

These are document counts. A single paper can yield several question items. The seed also contains sources from other inputs or snapshots, so the archive and release denominators differ. The archive labels campus coursework as internal. Its files are available for source review, and a new student-facing copy needs a release-use record tied to the batch.

| Priority CSE course | Source files filed under this course in the archive | Missing from the graph and seed by source hash |
| --- | --- | --- |
| Operating Systems | 19 papers, 11 lecture slide files, 4 labs | 14 papers, all 11 lecture slide files and all 4 labs |
| Computer Networks | 8 papers, 3 lecture decks | 7 papers and all 3 lecture decks |
| Computer Architecture | 9 papers | 8 papers |

The external manifest has **83,685 primary records** across **107,870 placements**, representing **83,649 distinct hashes**. It labels **73,947** primary records `ship` and **9,738** `ship_nc`. Of those records, **10,290** have an exact hash connected to seed material, **812** have only a graph registry entry, **72,582** are still outside both and one has no matching external file. The largest omitted batches include **59,558** archived Q&A records, **5,030** guides, **1,807** lecture notes, **1,403** transcripts and **811** problem sets. Source selection uses syllabus and skill relevance, duplicate checks and source-use metadata. The package now supplies **55 MIT OpenCourseWare solution links** matched to existing practice resources by SHA-256. All 55 publisher pages responded successfully. Skill retrieval returns each link with the publisher, attribution, licence and retrieval date.

## Where graph data drops out of the package

| Stage | Result and action |
| --- | --- |
| Raw archive → source registry | The file-level audit records exact hashes, source type and the stage each source reached. Start extraction with campus core courses that have raw papers or teaching material and low published coverage. |
| Source registry → graph | **335** tagged questions couldn't be linked to a valid graph skill and were held out. They include **234 PYQs, 44 tutorials and 57 assignments**. Exact source bytes are available in this archive for **36** of them, all PYQs. Local review found physical question pages for **33** of those 36 items across **14** source PDFs. Two Algorithms questions have complete figure-free prompts, candidate skill links and independently checked answers. The source intake marks these papers internal. Both extracted prompts are held for source-use confirmation. Other items need work on exact locators, missing skills, figures, wording or grading evidence. |
| Graph → seed | The seed has all **6,166** linked graph questions, **4,664** generated questions and **14,715** external resource records. It has **587** stem rows, of which **six** have empty text and **five** are referenced by **nine** Economics items. The archive has no exact source matches for these six stems. The JSON audit lists the stem and dependent IDs without assuming every dependent needs the missing text. **1,471** linked notes are absent, of which **517** are shared and **954** are CS. Their skill links already resolve. None of their **122** source hashes matches the full ZIP scan. The original tech-1 checkout held the ignored text-by-ID export. |
| Source registry → seed documents | **983** registered hashes have no seed document row. These overlap missing notes, unmatched questions and registry-only entries. Source references in the package come from linked material. |
| Seed export | Export now stops before replacing seed files if a question or note has missing required text or if the export would erase existing text, note parts, keys, options, worked solutions, hints or resource summaries. A combined load and export rolls back the database load on this validation failure. |

Run `python -m evals.source_coverage --graph-ref 34112da9 --archive /path/to/data.zip --out /tmp/funda-source-coverage.json` from the candidate checkout. The output has campus source hashes and stages, a breakdown by masked course alias, exact omitted graph item IDs and external manifest counts. Each omission says whether the row is absent, missing content, has the wrong row kind or has a mismatched source hash. A seed document or unique catalogue title maps **1,843 files** to **86 courses**. The output records both assignments for **six** conflicting aliases and flags **21** ambiguous titles and **453** unmapped files. Omit `--archive` to check graph-to-seed coverage from Git alone. The archive scan measures coverage and provenance. Answer accuracy and the human review sample use their own evidence.

## Earlier v35 verification and fixes

The follow-up package contains **4,958 notes**. Fourteen original course notes cover Operating Systems, Computer Networks, Computer Architecture and eight more technical core courses. The eight additions cover IT Workshop, Automata, Compiler, Machine Learning, Optimisation, Cyber Security, IoT and Computer Vision, with **34** skill links. The prototype retrieves the notes with project Markdown citations. External references appear in the full note bodies. The PostgreSQL upgrade adds these project notes without overwriting existing notes. The campus transcript batch remains pending.

| Programme | Catalogue entries | Courses with notes | Courses with PYQs | Courses with tutorials | Courses with assignments |
| --- | ---: | ---: | ---: | ---: | ---: |
| CSE | 129 | 29 | 29 | 5 | 3 |
| AI & DS | 126 | 29 | 30 | 5 | 3 |
| Mechanical | 111 | 26 | 27 | 13 | 13 |
| Economics | 108 | 20 | 21 | 8 | 8 |

One populated note or assessment item is enough to count a course in this table. Each denominator includes electives. The course-level inventory records item counts as well as course counts.

| Check run on the package | Result |
| --- | --- |
| Question structure | **10,830** questions checked. **8,763** pass and **2,067** fail. |
| Recorded two-solver answer evidence | **2,060** legacy receipts matched the current answer field. **2,041** also matched the prompt, stem and options from the package that first recorded the receipt. The other **19**, including **14 PYQs**, return to proposed. |
| Computed answer evidence | **4,317** packaged generated keys and options match the source-family outputs. The family recomputation passed. |
| Source metadata | All **4,958** notes resolve to documents. **4,908** note locators fit their source page counts, **15** note locators have an unknown source page count, **34** project notes cite their Markdown document, and **one** imported locator conflicts with its seed metadata. The API suppresses that page claim. All **2,301** page-level parts have resolving parent locators. |
| Sourced question metadata | All **4,531** source rows have a resolving document, an exam type and an item number. **1,282** PYQs still lack a year. |
| Duplicate and figure checks | Exact stored prompt, stem, format and options identify **33** repeat groups. The duplicate rate at the required cosine threshold is still unmeasured. The API now blocks flagged items through direct student item and hint routes while retaining historical citations. |

The archive-audit bank v35 at `787b61a4` records **6,434/10,830** machine-checked questions (59.4%) and **278/3,268** machine-checked PYQs (8.5%). Two independent blind passes reviewed all **126** PYQs in v34's structurally valid key queue. **88** agreed with the stored key and passed prompt review, **6** agreed against the key, **24** returned no verdict and **8** need prompt or grading-format repairs. Two of the six disagreements already had a dispute record. The remaining queue has **38** structurally valid keys awaiting resolution, **423** items with a key-only structural failure and **688** items with a missing-context flag. The key-only queue gained one item after review confirmed its input tableau was already present. The 19 edited items identified in v34 still require matching receipts where unresolved. The review was carried forward into [bank v36](../kg/releases/bank_v36.json).

The local archive contains exact source files for **286** questions in the v34 review queues. That covers **87/126** structurally valid keys, **133/422** key-only items and **66/698** context flags. Unique text matches suggest physical pages for **81** of those questions. Direct PDF review cleared **ten** context flags, covering nine questions that ask students to produce a diagram and one with a complete input tableau. One of the diagram prompts contained unrelated material from the extraction. Its text now ends at the original question boundary. It also confirmed **32** physical pages for an Algorithms lecture, validating **11** existing note locators. The remaining Physics locator came from stale seed page-count metadata and its source PDF is still missing. [Reviewed context and source hashes](../kg/gates/pyq_context_review.json)

The solved Data Structures quiz confirmed two original answers. In v35, one choice was still visibly marked and the other prompt omitted the division convention needed to obtain the official numeric answer. Bank v38 fixes both. Eight other items from a solved electrical-sciences quiz need clean prompt extraction, and six of those also need their circuit stem linked. These items remain proposed.

The archive scan found no exact matches for the **122** distinct source hashes in the 1,471-chunk CS transcript batch. The available Git export contains note IDs, pages and skill links. The text-by-ID export and release-use record are still missing. The archive contains **26** separate source candidates with their own hashes. These include six Machine Learning note files (`CSX21`), twelve Compiler note files (`CSX22`), five Automata slide files (`CSX11`) and three IT Workshop slide files (`CSX14`). A local extraction pass staged text for **778 of 812 pages and slides** across all 26 files. The staged text retains the source hash, course alias, page or slide position and extraction method. It requires editorial, anonymity and source-use review before release. Two original notes now cover topics identified during that review, with independently written examples and public references. The archive audit identified cross-validation in Machine Learning (source SHA-256 `3fca9ab399e64d652c38a00085c8e1ecbe93af80c90f2df80509862b7b8fce97`, pages 15–16) and shift-reduce parsing in Compiler (source SHA-256 `d38f3c103cd7d636cdaa67e9b24083cffcd5d9b1c54f3ba9c2fbe5d4d1907bb8`, pages 68–69). The refreshed human audit contains **150** edges from the current seed and **37** journey card candidates from the PRD. The selection of 35 cards and human labels are pending. [Review sheet](../kg/audit/sheet.csv) · [Audit summary](../kg/audit/REPORT.md)

## Baseline scorecard

| Area | What the tested seed contains | Main gap |
| --- | --- | --- |
| Course notes | 4,944 text chunks across the seed. CSE has a direct note source for 19 of 129 catalogue entries. | The newer CSE transcript import is outside the tested package. OS, Networks and Architecture still have no course notes in that import. |
| Past-year questions (PYQs) | 3,268 extracted items from 284 distinct source hashes. 1,801 have answer text and 1,761 have solution text. | 204 items (6.2%) are machine-checked. 1,282 have no recorded exam year. |
| Practice bank | 10,830 questions. 6,365 (58.8%) are machine-checked, 4,465 are proposed. | The bank records no person-checked or calibrated items. Open questions and figures need separate review. |
| Curriculum and policy | Four programme catalogues, 343 resolving programme-slot links and partial syllabus trees. | No verified load of the four academic rule kinds. Course-level factual review is pending. |
| Goal materials | Six seeded goal routes, three passing Quant forms, a separately tested opt-in GATE draft, seven documented learning-source gaps. | The released GATE forms fail their format/quality check. Designer, Founder, UPSC and MS-abroad still have journey-level gaps. |
| Traceability and human review | Every note and existing question-source reference resolves to a document hash. Twenty authored notes were replayed with citations. | Source dates, claim-level provenance and distribution rights are incomplete. The 150-row human review sheet has no recorded labels. |

The tested data baseline is `dbbbe257`. Rebuilding manifest v33 from its inputs reproduced the committed manifest and bank SHA (`b2b66648…`). The newer data branch is `34112da9`, including the transcript import `fc87791a`. Shared `main` checked at `7f63cdc4` contains the reviewed task batch. The source-map follow-up is `c747e954`. The baseline evidence comes from Git exports and the disposable-PostgreSQL receipts in delivery tracker `5ef7c9ab`. Live deployment coverage remains unverified.

## Course materials and assessments

A note chunk is a stored piece of text. A course counts under **notes** when at least one chunk joins to a source document for that course. A skill counts under **linked notes** when a visible note has a `covers` edge to it, including shared and project-authored notes where applicable. A PYQ count refers to extracted items or subparts. Paper counts deduplicate SHA-256 source hashes that yielded those items. The denominator is the programme's catalogue entries, including common courses and electives. Programmes share material, so their rows overlap.

### Tested seed `dbbbe257`

| Programme | Entries | Courses with notes | Skills linked to notes | Courses with PYQs | PYQ items / source hashes | Tutorial items | Assignment items |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CSE | 129 | 19 | 357/1,583 | 29 | 2,014 / 133 | 183 | 175 |
| AI & DS | 126 | 21 | 370/1,512 | 30 | 2,022 / 134 | 183 | 175 |
| Mechanical | 111 | 26 | 644/1,431 | 27 | 2,044 / 182 | 365 | 409 |
| Economics | 108 | 20 | 422/1,503 | 21 | 1,764 / 122 | 325 | 522 |

The seed tables hold 1,218 common, 941 CS, 2,304 Mechanical, 476 Economics and 5 Design note chunks. Founder has 236 linked resource records and zero packaged note chunks. The baseline CSE graph export has 344 linked skills. The 357 above comes from the packaged note edges, including visible authored material. A tested follow-up loads the Economics seed at startup and serves source-backed notes and PYQs from the Economics and common graphs. Full Economics onboarding and planning remain open. `dbbbe257:seed_data/kg`, `kg/*/*/out/coverage.json`, `45a9823b`.

### Newer graph `34112da9`

| Programme | Courses with notes | Core notes / PYQ courses (of 33) | Department electives with notes / PYQs | Interdisciplinary electives with notes / PYQs | Skills with linked notes | Courses with neither notes nor academic questions |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| CSE | 24/129 | 22 / 22 | 2 / 7 of 33 | 0 / 0 of 63 | 488/1,583 | 95 |
| AI & DS | 25/126 | 23 / 23 | 2 / 7 of 30 | 0 / 0 of 63 | 507/1,512 | 91 |
| Mechanical | 26/111 | 24 / 25 | 1 / 0 of 15 | 1 / 2 of 63 | 676/1,431 | 83 |
| Economics | 20/108 | 19 / 19 | 0 / 0 of 23 | 1 / 2 of 52 | 454/1,503 | 85 |

- **CSE and AI & DS.** The Dec 1 graph import processed 124 transcript files and produced metadata and skill links for 1,471 chunks across CS and common material. Five CSE courses gain entries, including Machine Learning (22) and Compiler (133), which still have zero directly sourced academic questions in that export. Operating Systems has 57 PYQ items and zero notes. Networks has 81 PYQ items and zero notes. Architecture has 13 PYQ items and zero notes. Cyber Security and IoT have zero of both. The import commit tracks IDs, source hashes, pages and skill links. The text lives in an ignored extraction file absent from the available worktrees, and the redistribution evidence is pending. Repackaging from a clean checkout can also drop older derived answer bodies. `fc87791a`, `34112da9:kg/cs/cse/out`, `e4adeb07:ops/handoffs/2026-12-01-tech-1-to-tech-pm-merge-and-state.md`.
- **Mechanical.** Semester 3 has material for one of four core courses. Dynamics, Thermodynamics and Engineering Materials have neither notes nor academic questions. Fifteen Mechanical departmental electives have zero PYQs. `34112da9:kg/me/me/out`.
- **Economics.** Semesters 5–8 have twelve core catalogue entries with neither notes nor academic questions. One departmental elective has assignments, and the 23 departmental electives have zero notes and PYQs. Semesters 7–8 in all four programmes list projects or internships, where project briefs, rubrics and guidance are the relevant completion evidence. `34112da9:kg/econ/econ/out`.

## What has been verified

**Machine-checked** is the bank's PRD fast-lane tier. An objective question passed the structural check and has a code-computed key or a key agreed on by two blind solvers. **Proposed** means the item has yet to earn that tier. **Person-checked** and **calibrated** require further evidence. Several later bank gates remain outside v33. The counts below describe the archive-audit bank v35 at `787b61a4` and exclude shared stems from the question denominator. [PRD bank trust model](prd_v2/04f-question-bank-pipeline.md)

| Item source | Present | Machine-checked | Proposed | Share checked |
| --- | ---: | ---: | ---: | ---: |
| Past papers | 3,268 | 278 | 2,990 | 8.5% |
| Tutorials | 507 | 21 | 486 | 4.1% |
| Assignments | 756 | 3 | 753 | 0.4% |
| Derived items | 1,635 | 1,482 | 153 | 90.6% |
| Generated items | 4,664 | 4,650 | 14 | 99.7% |
| **Total** | **10,830** | **6,434** | **4,396** | **59.4%** |

- **Baseline answer inventory (v33).** 8,534 bank items have an answer row, 8,223 have a populated solution field, and all 10,830 have a stored nudge and step. Field presence is counted independently of correctness. G1 passed 8,754 and failed 2,076. It flagged 1,093 items as requiring missing figure or context, including 698 PYQs. G3 recorded 2,060 agreements and nine disputes. G4 lists 4,317 code checks and 347 hand-anchored generated keys outside that check. `dbbbe257:kg/releases/bank_v33.json`, `kg/gates/g1_shape.py`, `seed_data/kg`.
- **Baseline note evidence.** All 4,944 packaged chunks have nonempty text and a resolving source hash. Twenty authored chunks passed a retrieval and citation replay. The reviewed programme exports still label their note-to-skill tags proposed, and human note-text accuracy is unmeasured. `dbbbe257:seed_data/kg`, `34112da9:kg/*/notes`, `5ef7c9ab`.
- **Human evidence.** The baseline stratified sheet had 150 edge samples and zero recorded first- or second-review labels. The agent review judged 48/50 CSE, 49/50 AI & DS, 48/50 Mechanical and 48/50 Economics prerequisite edges sensible. Human confirmation, the rule census, the confidence interval and tagger agreement are open. `dbbbe257:kg/audit/REPORT.md`, `kg/gates/G_EDGE_REPORT.md`. [Human audit task](../ops/tasks/T035-data-quality-human-audit.md)

## Goal material, proof and mocks

| Goal | Seeded skills or units | Units with a linked note or teach/video resource | Units with ≥3 machine-checked items | Format and proof evidence |
| --- | ---: | ---: | ---: | --- |
| Software engineer | 253 | 209 | 47 (19%) | Thin checked-item coverage. Journey-level proof remains open. |
| AI engineer | 316 | 257 | 69 (22%) | Thin checked-item coverage. Mechanical-to-AI uses this goal map. |
| GATE CS | 738 | 484 | 330 (45%) | All three baseline forms fail the format/quality checker. Three disjoint 65-item, 100-mark, 180-minute original drafts passed opt-in API replay. |
| Quant | 240 | 160 | 151 (63%) | Three forms pass the format checker. API replay ran all 165 steps, including a 60-turn market-making scenario. Two learning-source gaps remain. |
| Designer | 83 | 77 | 52 (63%) | Prototype can grade an offered outside-study return check. Goal-wide mock and complete portfolio/rubric evidence remain open. |
| Founder | 72 | 59 | 44 (61%) | Prototype can grade an offered return check. Investor-round material and realistic mock remain open. |
| UPSC | No separate seeded route | 2/4 card mappings have partial learning sources | Unmeasured | CSAT and interview material are open. Source and rights clearance is pending. |
| MS abroad | No separate seeded route | 2/3 card mappings have sources | Unmeasured | GRE has 100 machine-checked items. Six SOP and four paper-summary prompts exist. Research/SOP learning material, skill links and human review are open. |

The ≥3 item column uses v33's readiness proxy and its graph-specific query. For DQ-11, the audit uses each goal's visible graph, including shared courses for CS, and counts units with at least two machine-checked items. Software has **47/253**, AI **70/316**, GATE **376/738**, Quant **159/240**, Designer **52/83** and Founder **44/72** by that measure. A linked learning resource may have availability or rights restrictions. The newer source map has 72 registry rows and 35 of 42 cards without a flagged learning-source gap. Seven flagged gaps cover Quant linear algebra and mental arithmetic, Designer laws of UX, the Founder investor round, UPSC CSAT and interview, and MS-abroad research/SOP. The source-only OCW collection contains 593 exercises, with 390 complete, 70 partial and 133 absent answers. `dbbbe257:kg/releases/bank_v33.json`, `bank/mocks/out`, `c747e954:docs/sources/deep-goals`, `d7f472e0`, `5ef7c9ab`. [Depth criteria](prd_v2/02-scope-and-students.md)

## Catalogue, policies, sources and profiles

| Dataset | Observed coverage | Remaining evidence |
| --- | --- | --- |
| Syllabus and courses | Core entries with topic trees are CSE 28/33, AI & DS 28/33, Mechanical 29/33 and Economics 29/33. Department electives are 33/33, 30/30, 15/15 and 16/23 respectively. All package course codes are unique and 343 slots resolve. | Structured objectives, course-level prerequisites, offering parity, delivery mode and an effective date. Cross-check each declared programme against the curriculum and course pages. |
| Academic rules and minors | Zero verified typed tables for the four required rule kinds. The archive extraction found one deduplicated ordinance and 36 candidates, including six credit-limit candidates and one prerequisite candidate. | Programme attribution, clause verification, minor cutoffs and approved online-credit/course offerings. Required statuses for credit limits, minor eligibility, online credit and prerequisites remain unfilled. |
| External and campus materials | 14,715 packaged external resource rows have a URL and licence label, and 10,363 have a linked document hash. The seed has legacy synthetic calendar and milestone examples. | Confirm rights and date for each published source. Source typed campus deadlines, clubs, projects and research or career opportunities for declared release flows. |
| Archive and citations | 8,687 payload PDFs plus 8,687 metadata sidecars. The 96-PDF intake sample found 15 sparse/empty text extractions and 15 exact existing SHA matches. The seed has 11,302 document rows with 11,169 unique hashes. 4,944/4,944 note rows and 4,531/4,531 question-source rows resolve to a document hash. | Current `as_of` and claim-level page/row coverage, approved distribution status and a release `sources.csv`. Existing note-part page arrays and question-number fields provide partial evidence. The archive is upstream inventory. |
| Synthetic profiles and survey | 132 checked-in dev profiles (63 frozen, 69 newer), 21 twins and 12 scripted non-twin goal changes. 112/132 meet the fixture's expanded route/fallback criterion. Survey has 90 consented usable responses of 95 and 30 qualitative interviews. | The held-out 30 are defined by a private generator and were outside this audit. A full runtime plannability measure, missing AI & DS fixture representation, survey alignment and remaining privacy checks are open. |

Sources include the programme course JSON and seed tables on `dbbbe257`, the delivery tracker `5ef7c9ab` and the shared Dec 1 task batch `7f63cdc4`. [Rules intake](../ops/tasks/T033-minors-rules-online-credit.md) · [KG and campus tasks](../ops/tasks/T034-kg-kb-endterm.md) · [Profile task](../ops/tasks/T037-profiles-multi-semester.md)

## PRD v2 release checks

| Check | Required evidence | Baseline status |
| --- | --- | --- |
| DQ-01 validity | 100% course, rule and minor rows pass schema. | Open. Typed rule and minor rows are missing. |
| DQ-02 integrity | Zero duplicate codes or unresolved prerequisites and slots. | Partially checked. 623 unique package codes, 343 resolving slots, zero dangling packaged graph endpoints. Sourced course prerequisites remain open. |
| DQ-03 prerequisite cycles | Zero cycles in academic prerequisites. | Partially checked. The four skill graphs are acyclic. Sourced course-prerequisite data remains open. |
| DQ-04 cross-source consistency | 100% title, credit and semester agreement, with exceptions listed. | Open. Reconciled source rows are missing. |
| DQ-05 term consistency | 100% of prerequisites offered earlier or with compatible parity, or listed exceptions. | Open. Verified offerings and prerequisites are missing. |
| DQ-06 rule accuracy | 100% human verification against quoted clauses. | Open. Clause census pending. |
| DQ-07 skill accuracy | 150 stratified edges and 35 frozen skills. Wilson lower bound ≥0.85. | Open. Zero primary labels. |
| DQ-08 tagger agreement | Cohen's κ ≥0.6 with human labels. | Open. Zero paired labels. |
| DQ-09 answer keys | ≥95% agreement from two blind solvers on released items. | Partially checked. 2,060 agreements out of 2,069 verdicts in the bank. Full intended release denominator unverified. |
| DQ-10 catalogue completeness | ≥95% core with syllabus, objectives, credits, prerequisites and type. Report electives. | Below bar on the topic-tree proxy in all four programmes. Remaining structured fields are missing. |
| DQ-11 practice coverage | Report goal skills with ≥2 gradable released questions. | Measured for the six seeded goals, with the bank hash and denominators checked. There is no required coverage percentage for this reporting check. |
| DQ-12 required rules | Four rule kinds each sourced or marked not published. | 0/4 in the policy handoff. |
| DQ-13 currentness | 100% of sources dated and current-term catalogue confirmed. | Open. Zero package document rows have an `as_of` field populated. |
| DQ-14 traceability | 100% of facts tied to source and page or row. | Hash joins checked. Release claim locators and source manifest are incomplete. |
| DQ-15 bank hygiene | <2% near duplicates at the specified threshold and no missing-figure items released. | The separate G6 run used a different cutoff and caught one of ten planted paraphrases. The shipped 768-dimensional retrieval vectors cover 25,455 item IDs, with zero matches to the 11,129 bank question IDs. Figure filtering is implemented on the checked prototype routes. The release-wide duplicate rate needs question embeddings. |
| DQ-16 profiles | PS cases with ≥2 profiles, ≥80% plannable, re-identification and survey marginals within bounds. | Partial. Fixture route/fallback criterion is 84.8%. Full runtime feasibility and remaining checks are open. |

The runnable audit covers the available evidence and returns a failing release exit while any check is failed, partial or blocked. The full R-347 suite still needs its remaining validators and the Croissant and Croissant-RAI manifests. [PRD data-quality definitions and thresholds](prd_v2/06-measures-and-evals.md#610-the-data-quality-report-new-2026-11-29)

## Open work by owner

| Priority | Work | Existing owner and task |
| --- | --- | --- |
| 1 | Recover and package the reviewed CS transcript text with its source-use record. Prioritise other core courses without notes or practice using the exact archive coverage queues. | Tech-1 with source owner tech-3 · T034, T051 |
| 2 | Resolve the exact-source PYQ candidates, missing figures, the six empty stems and unsupported keys. Verify source year, solution and source-use evidence for each released set. | Tech-1 · T047, T057, T071 |
| 3 | Complete typed academic sources with clause/page, status and effective date. Publish the masked source manifest and run the human rule census and edge audit. | Tech-3, product lead and tech-pm · T033, T035 |
| 4 | Complete the learning-source gaps and realistic proof/mock coverage. Verify the exact package and document declared depth. | Tech-3, tech-1 and tech-pm · T040, T041, T057 |
| 5 | Complete the release evidence checks on the runtime seed, wire Economics onboarding and planning, and verify the judged `/mvp` build. | Tech-pm, runtime and tech-1 · T037, T051, T062 |

## Reproduction and changelog

- Run `python -m evals data_quality --out-dir /tmp/funda-data-quality` from the integrated candidate. It writes a Markdown gate summary and JSON inventory with each course's note, PYQ, tutorial and assignment counts plus its machine-checked, undated and figure-dependent PYQ counts. The current candidate exits 1 with reports written. To verify the current bank checksum, check `evidence.bank.release_sha_matches` in the generated JSON against the committed v38 manifest. Programme totals use the catalogue projection in `kg/*/*/out/graph.json`.
- Compare the import with `git diff a4caa35f 34112da9 -- seed_data` and the graph coverage JSONs. The former has no seed changes. The latter records the note import and shared-note rebuild. Compare the source-map checker on `c747e954` and the run receipts on `5ef7c9ab` for goal evidence.
- **Nov 13** — the tech-pm audit recorded thin CSE course coverage. **Dec 1** — v33 packaged the reconciled bank, the newer graph gained CS transcript material, and disposable-DB checks verified the 20 authored citations. This audit adds exact package counts and records open release checks. [Original CSE audit](../ops/insights/I-404-cse-data-quality.md)
