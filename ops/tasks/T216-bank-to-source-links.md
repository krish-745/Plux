---
id: T216
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T208, T212, T224, DSY-01, 04b]
assigned_by: product-lead
updated: 2026-12-03
---
# T216: Every bank item gets a teaching source, and reverse sourcing for held items

Run by: ext_orch

**Why:** 3,010 of 14,629 served items (20.6%) have no note or resource on any tested skill; only 1,635 carry a direct link (gap report 2026-12-03, gap 4). DSY-01 (03e:56) needs a "learn this first" link on every item.

**Do:**
1. For each item (question, MCQ, PYQ, exercise, pset item, mock item, Studio prompt) store `teaching_sources[]`: source id, provenance (`internal`, `external_by_skill`, `external_by_search`), confidence, page or span when known. Internal notes first; then external by skill id; then hybrid search over T212's chunks (04b:188).
2. **Reverse sourcing:** for the served-completeness quarantine (no key or solution; `kg/gates/served_completeness_quarantine.json` on the bank branches) and G1 figure-held items, search held sources (V2 psets and exams carry solutions) for the item's origin and record a candidate fix. Candidates go to the T208 human review queue and the release gates; a match never marks an item verified.
3. Exam and pset text stays local; matching runs on this machine.

**Check first:** `evals/teaching_links.py`: per graph and item source, the share of items with a teaching source by provenance, plus a 50-item spot-check set where a judge confirms the source teaches the item (judge agreement reported).

**Done when:** every served item has ≥ 1 teaching source or is on a named exception list, the spot-check passes the agreed bar, and candidate fixes are in the T208 queue.

**Built (3 Dec, ext_orch):** `python kg/build.py --teaching-links` writes `seed_data/kg/<g>/teaching_sources.jsonl`, plus `GET /api/items/{id}/teaching-sources`. 11,938 of 14,344 served items are linked (Quant 2,695); 2,602 named exceptions. Its sidecar digest is kept apart from bank_sha. 1 origin candidate goes to T208. The 50-item judge pass hasn't run. Branch `wbs/4.14-ext-combined` (9faf86ee) holds it, with question files identical to 5.27 `c96b348a`. DB checks pending: `/tmp/funda-orch-pl/DB-CHECKS-PENDING.txt`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
