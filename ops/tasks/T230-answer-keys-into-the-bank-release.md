---
id: T230
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T192, T208, T215, T216, T217]
assigned_by: product-lead
updated: 2026-12-03
---
# T230: Answer keys for held and incomplete questions, into the bank release

**Why:** T192's completeness rule held 1,603 v55 items that had no key, no worked solution and no receipt. Most of them were past papers. As a result, ME skills with a served past paper fell from 226 to 26, and Econ from 217 to 42. The repaired base also showed 632 served items that were incomplete, and 1,646 that had a key but no receipt. On 3 Dec a Luna swarm drafted keys, worked solutions and hints for all of them in a single pass, the same way earlier AI keys were made (product lead's call: no second-model wave). The overlay and its checks are on `wbs/5.37-answer-keys` (`d6c6b51e`).

**What it holds** (`kg/gates/t230_*`, importer `t230_answer_keys.py`):
- 1,452 accepted: 1,246 of the 1,603 held, and about 206 of the 632 incomplete. All are displayable at `proposed` trust.
- Six keys come from real solution files (receipt: archive member, page and PDF sha256). 177 confirm an existing seeded key. The rest are single-pass Luna keys; numeric keys are recomputed where the working shows the arithmetic.
- Provenance receipts for the 1,646 legacy keys (`t230_legacy_key_receipts.jsonl`).
- 37 new question candidates from T215's OCR'd internal PDFs (`t230_t215_new_candidates.jsonl`), which still need graph linking.
- 783 items routed to T208 with a reason each. They stay hidden.
- Offline, ME skills with a served past paper go from 26 to 241 and Econ from 42 to 215.

**Do:** replay the overlay onto the release seed: `--overlay` for the original set, plus `--repair-overlay` and `--repair-review` on the repaired checkout (see the importer). Link the 37 T215 candidates to skills. Cut the next bank release, which also carries T217's Quant (v56) and the restored CS rows from `wbs/4.14-ext-combined`. Load it and confirm the served-completeness gate passes.

**Check first:** `kg/gates/test_t230_answer_keys.py` (41 offline tests) on the release branch, and the stamp check that every accepted item displays, every queued item stays hidden, and every seeded key is unchanged.

**Done when:** the release with these keys is loaded on a fresh Postgres, served-completeness passes, and the ME and Econ past-paper coverage on the DB matches the offline numbers within 5%.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
