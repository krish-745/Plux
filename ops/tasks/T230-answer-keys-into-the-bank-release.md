---
id: T230
type: task
owner: tech-1
status: done
stream: 4
approver: tech-lead
links: [T192, T208, T215, T216, T217]
assigned_by: product-lead
updated: 2026-12-04
---
# T230: Answer keys for held and incomplete questions, into the bank release

**Why:** T192's completeness rule held 1,603 v55 items that had no key, no worked solution and no receipt. Most of them were past papers. As a result, ME skills with a served past paper fell from 226 to 26, and Econ from 217 to 42. The repaired base also showed 632 served items that were incomplete, and 1,646 that had a key but no receipt. On 3 Dec a Luna swarm drafted keys, worked solutions and hints for all of them in a single pass, the same way earlier AI keys were made (product lead's call: no second-model wave). The overlay and its checks are on `wbs/5.37-answer-keys` (`d6c6b51e`).

**What it holds** (`kg/gates/t230_*`, importer `t230_answer_keys.py`):
- 1,452 accepted: 1,246 of the 1,603 held, and about 206 of the 632 incomplete. All are displayable at `proposed` trust.
- Six keys come from real solution files (receipt: archive member, page and PDF sha256). 177 confirm an existing seeded key. The rest are single-pass Luna keys; numeric keys are recomputed where the working shows the arithmetic.
- Provenance receipts for the 1,646 legacy keys (`t230_legacy_key_receipts.jsonl`).
- 37 new question candidates from T215's OCR'd internal PDFs (`t230_t215_new_candidates.jsonl`), linked to skills with the local word matcher; 12 additional review rows stay out of the served seed.
- 783 items routed to T208 with a reason each. They stay hidden.
- Offline, ME skills with a served past paper go from 26 to 241 and Econ from 42 to 215.

**Do:** replay the overlay onto the release seed: `--overlay` for the original set, plus `--repair-overlay` and `--repair-review` on the repaired checkout (see the importer). Link the 37 T215 candidates to skills. Cut the next bank release, which also carries T217's Quant (v56) and the restored CS rows from `wbs/4.14-ext-combined`. Load it and confirm the served-completeness gate passes.

**Check first:** `kg/gates/test_t230_answer_keys.py` (22 offline cases) on the release branch, and the stamp check that every accepted item displays, every queued item stays hidden, and every seeded key is unchanged.

**Done when:** the release with these keys is loaded on a fresh Postgres, served-completeness passes, and the ME and Econ past-paper coverage on the DB matches the offline numbers within 5%.

**Built (4 Dec):** Bank v57 builds on T217's v56 in `wbs/4.14-ext-combined`; v56 is unchanged. All 1,452 accepted items display, and all 783 T208 items stay hidden. The 37 linked T215 items display at proposed trust; 12 review rows remain outside the seed. On a fresh Postgres database, v57 loaded with 15,201 displayable questions and zero missing keys, solutions or hints. ME past-paper coverage is 248 skills (reference 241); Econ is 215 (reference 215). Gates and packs: 91 tests passed. The single-pass keys remain proposed pending review.
