---
id: T215
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T203, T208, T123]
assigned_by: product-lead
updated: 2026-12-03
---
# T215: Ingest the internal "More Data" zip (notes, slides, books, tutorials, PYQs)

Run by: ext_orch

**Why:** `More Data(Internal).zip` adds 9,949 files in the same layout as `Structured Raw Data(Internal)`. About 600 are teaching material: Notes 288, Lecture_Slides 235, Books 42, Tutorials 58, PYQ 44, Assignments 7. They fill courses with no notes (T203 §3) and add past papers.

**Do:** run them through the existing internal notes and bank pipelines (same OCR rules: exam and PYQ files never leave the machine). Skip ME3101's 8,600 Code_and_Data files and the 393 lab and code files (not teaching text). Hold the 23 `review=yes` files (listed in the gap report §4) until a person checks them in the T208 queue. Run the anonymity check on everything derived (institute and people's names).

**Text and licence (product lead, 3 Dec, later):** no OCR for these files. Use free local text extraction for notes, slides and books, and flag true scans only. The internal zips hold copyrighted textbooks (for example CLRS and two Silberschatz copies under CS Books): every internal Books file gets licence `internal_only`. They never ship in the PS §6 data list and are never quoted at length; if used at all, only as short cited passages, and only once T220 allows it.

**Question PDFs (product lead, 3 Dec):** the product lead is OCR'ing the zip's 97 question PDFs (39 past papers, 53 tutorials, 5 assignments; ME 80, CS 16, HS 1; list in `/tmp/funda-orch-pl/ocr-batch2/more-data-questions.txt`). The output lands in the figure-run `out/More Data/Structured Raw Data(Internal)/` folder in the Tier 1 layout. Build bank questions from that output with the existing Tier 1 question path; don't OCR them again.

**Selection rule (product lead, 3 Dec):** add a file only if it passes the five tests in the gap report §7 (PRD need, fills a gap, best per skill, no near-duplicate, earns its place on the retrieval gold set and bank-linking eval before and after each batch). Skipped files stay in the zips.

**Check first:** a test that the notes count per course rises for every course the zip covers, no `review=yes` file is loaded, and new PYQ items pass G1 and the served-completeness quarantine like any bank version.

**Done when:** the test passes, T203 §3's notes-gap list shrinks (before/after counts in the ticket), and new PYQ items ship in a bank version through the release gates.

**Built (3 Dec, ext_orch):** Branch `wbs/4.15-internal-more-data` (8e7b5aa4). 20 notes from 530 teaching files; bank items with a source 14,045 → 14,164. CSX16 and HSX45 now have notes. 42 Books are internal_only. 23 review files are held. The 97 OCR'd PDFs gave 49 question candidates, none in the bank, all waiting for keys. 5 tests pass.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
