---
id: T034
type: task
owner: tech-1
status: open
stream: 4
feeds: [2, 3, 5, 6]
assigned_by: product-lead
links: [R-351, R-354, R-363, R-365, R-366, R-367, R-368, R-369, R-378, KG-07, KG-09, Q-EDGES, T041]
updated: 2026-11-30
---
# T034: The knowledge graph and base for six deep goals

> **Product decision, 2026-12-03:** The available data is the complete data set for the final product knowledge graph. Proceed with it; do not wait for T124, a new approved source list, T041 collection or any additional data. References below to collecting new sources or campus data are superseded. Preserve applicable source, licence and privacy restrictions.

**Why:**
- The knowledge base is 15% of the score: accurate, complete, consistent, current, traceable.
- The product lead raised Quant, Designer (UX, UI, AX), Founder and the GATE route to Deep, and UPSC and MS abroad to Strong (`02` §2.3, `03g`).
- Today every edge is `proposed`, the vectors are the wrong size, and Founder and Design have 0 gradable questions.

**A. Foundations (first):**
1. **Embeddings at 768:** re-embed the seed with text-embedding-3 at 768 through LiteLLM. Then:
   - rerun the small vs large bake-off and I-405 at 768, and report next to the 256 numbers;
   - re-tune G6's duplicate threshold;
   - ship the vectors tagged with model and dimension.
2. **The ~35 skills (journey cards), frozen.** The list is in `evals/students/cards.yaml`; the product lead names the two cuts from 37. Give each skill a definition, a level scale and a CS2023 or ESCO anchor (≥ 90%).
3. **Fix the known defects:**
   - 438 goal edges point at skills missing from the seed;
   - 84 goal skills exist in no graph;
   - D016 and D018 disagree on skill size (with the tech lead).
4. **Sources through:** every fact keeps its source, page or row and `as_of` (masked locator, `10` §10.1c).
5. **Load T033's tables** (minor, open_elective, rule, online_course) and add the graph checks DQ-03 to DQ-05 (cycles, term order, cross-source agreement).
6. **Audit sampler** for T035: about 150 stratified edges plus the 35 skills. It writes the labels back and computes Wilson intervals and κ.

**B. Goal graphs for the deep goals:**

**Inputs.** The card-by-card source map is `docs/sources/deep-goals/source-map.yaml`. It lists, for each card, its learn, prove and mock sources, its proof type, and the generation specs (`gen:`) for gaps. Use the sources already available; T041 collection and its hand-off are not prerequisites. This task:
- loads them;
- builds every `gen:` spec in `bank/families/`, each with a code-checked key or a planted list (STU-01);
- adds the 16 `proposed` cards once the product lead freezes them.

7. **Quant:** a goal node over the ~300 quant-related skills already in the seed, plus estimation, market making, options basics, and betting and Kelly. Item families go in a new `bank/families/` (Q-FAMILY): dice, coins, cards, urns, expected value, conditional probability, combinatorics, sequences, mental arithmetic. Exact answers come from `fractions` and SymPy, cross-checked by enumeration or Monte Carlo, and an item is dropped on any disagreement. Write every item ourselves; never copy from prep books.
8. **Designer:** extend the design graph (71 skills) with a UX research branch and an AX branch: tool descriptions, confirm and undo, failure and hand-off, showing uncertainty, conversation design.
9. **Founder:** extend the founder graph (69 skills) with a numbers branch: unit economics, runway, market sizing, pricing.
10. **UPSC:** a general-studies outline, CSAT (quant and reasoning, reusing the quant families), and an optional-subject chooser.
    - NCERT is linked, never copied.
    - Official prelims papers and keys are used only once their reuse terms are checked; until then, write items in the official format.
11. **Higher studies:** map the GATE CS syllabus onto the CSE graph, and a GATE-format paper. GRE quant comes from the quant families. Add a research-skills branch.
12. Run ME's 1,185 and Econ's 1,029 unkeyed questions through the `04f` gates. Build practice units for CSE leaves (Q-UNIT).

**C. Campus data, anonymised (KG-09, `03g` §5):**

13. Collect it. Stream 3's scraper (`scraping/src/` on `origin/wbs/3.2-site-scraper`) can be reused:
    - faculty research areas, open positions and courses taught;
    - the incubation cell's programmes, cycles and eligibility;
    - clubs and competitions by domain and season;
    - the event calendar (placements, fests) by month.
14. Ship it with neutral labels ("Prof. A (machine learning)", "the entrepreneurship cell", "the robotics club"). Never ship names, photos, paper titles or links. The mapping and snapshots stay gitignored. `scripts/anonymity-check.sh` must pass.

**Needs a person, not a script:**
- the audit labels (product lead, T035);
- licence and reuse checks, and the permission asks: listed in T041 and in the map's `needs_a_person`. NPTEL's footer says CC BY-NC-SA, and NIOS shows no open licence, so NIOS is link only;
- where the timed transcripts live (Q-DATA).

**Done when:**
- 768 vectors ship and the seed plus volumes stay under 2 GB.
- R-354 meets its bar.
- DQ-02, DQ-03 and DQ-13 to DQ-15 pass.
- KG-02's readiness report shows every Deep goal meeting the Deep rule in `02` §2.3 for its map, material, course links and code-checked proof. The rubric half comes from T040.
- The campus seed passes the anonymity check.

**Not in scope:** new-course processing (on hold), the planner (stream 5), and Studio's interface (T039).

## Notes

- 2026-11-30 (tech-1): **A.1 done except G6.** Vectors at 768 ship on `wbs/4.1-knowledge-graphs` (197f18a7) as plain JSON in `seed_data/vectors/text-embedding-3-large@768/`, tagged with model and dimension; the seed is plain JSON in `seed_data/kg/` (40.5 MB with vectors under 0.25 GB, well inside 2 GB). The bake-off and I-405 at 768 sit next to the 256 numbers in I-405. Left: re-tune G6's duplicate threshold at 768.
- 2026-11-30 (tech-1): **A.3:** the 438 broken goal edges and 84 goal skills in no graph are 0 and 0 in today's seed (the counts came from the 2026-11-19 seed cb07478). The D016 vs D018 skill size question is still open with the tech lead.
- 2026-11-30 (tech-1): **B.8 and B.9, skills only.** From the map's cards: founder Market sizing (top-down, bottom-up, sanity check; refs TAM/SAM/SOM), design UX research (4), accessibility (+3) and agent experience (5). Founder 69 to 72 skills, design 71 to 83 (d70329ca, in the seed at 197f18a7). Material, tagging and questions wait for T041's hand-off.
- 2026-11-30 (tech-1): `scripts/anonymity-check.sh` now reads the seed (plain JSON). An ME note's paper author line and an Econ OCR typo were fixed. It still flags "flourishing" in four Econ notes, a team first name inside an ordinary word; the check is left as it is for now.
- 2026-11-30 (tech-1): **B.7 Quant goal.** `goal_quant` in the cs graph (D016: Quant reuses CS maths): 240 skills, 229 rated from existing cs and common skills plus 11 new under Mental arithmetic, Estimation, Market making, and Options and betting (55233b48).
- 2026-11-30 (tech-1): **V6 corpus loaded.** T041's deep-goal resources are tagged into the graphs: founder +27, design +80, cs +156 (OCW 18.05 and 6.041SC learn and practice, Lane statistics, higher-studies books). The 593 OCW exercises are practice resources, not graded questions, per the source map. 288 new rows embedded at 768, 25,426 vectors (55233b48).
- 2026-11-30 (tech-1): **UPSC held.** No UPSC material is loaded until its licence is cleared; item 10 waits.
- 2026-11-30 (tech-1): **Q-FAMILY question bank.** `bank/` (spec `bank/SPEC.md`): code writes each stem and computes each key, no model calls. 564 items: probability 150, statistics 90, sequences 60, mental maths 120, options and Kelly 104, estimation 40 (World Bank WDI figures, CC BY 4.0, attribution stored per item). mcq and numeric, every key cross-checked by a second method, 2+ items per band per skill. They load into the cs graph as source `generated`, testing 20 Quant skills; migration 014 adds `kg_answer_grading` (tolerance, distractor reasons, data source). On 4.1 at ee9bf6c1. Raw difficulty is being re-scored per item (it was one value per band); calibration from real answers replaces it later (MOD-02).

## PRD v2 delivery check

**Graph readiness, depth and safe campus seed**

**Rows:** R-230 R-234 R-354 R-363 R-365 R-366 R-367 R-368 R-369. **Owner:** tech-1; stream 3 extracts campus data, product lead signs declared goal depth.
- Goal/boundary: recommended routes reflect reviewed edges, priced electives, and what the bank can check. Reuse T006/T015/T019/T041, the 16 frozen cards, graph reconciliation `e2ee53fa` and `kg/gates/` artifacts. Code loads and counts; humans verify edges/licences; model judgements alone don't authorize a release.
- Paths/base: `kg/*`, `seed_data/*`, `bank/*`; each build track in T034 can deliver independently; consume T041 manifest and T057 trusted-bank projection; runtime/UI consume only typed seed. Campus data comes through tech-3's T034 §C handoff, not through a new fetch.
- Check B→S+H: run `pytest kg/gates/test_g_edge.py kg/gates/test_g_tag.py` on reconciliation, then verify 45/50 direct requires per programme and 18/20 tag gate where applicable on exact seed; proposed edges do not drive gated UI until reviewed. Compute fixed goal-card denominators, ≥90% anchored skills; compare CSE elective coverage, ME→AI and Econ against graph counts (skill threshold 0.7 when applicable). Check Quant families against enumeration and actual mock; Designer/Founder/GATE label Deep only after KG-02 and ≥80% graded-card bar; Founder needs real evidence beyond 8/12 from lint. Verify UPSC negative marking against sourced format, no paper copy; GRE/SOP, approved neutral faculty match. Scan uncompressed campus seed; planted literal-name marker fails. A missing mock, missing card or proposed edge cannot be hidden by an overall average.
- Handoff: Data/Mastery. Per-route manifests with goal-depth gaps, graph/bank SHAs and reviewed/unreviewed splits; unblock T070, T071, T072, T093. Fallback: run link-only and code-only fixtures without touching unavailable sources.

## v34 academic-question recovery

Run `python -m evals data_quality --out-dir <output-dir>` on the candidate being repaired. Open `data_quality.json` and read `evidence.question_followup.pyq_review_records` for the exact items and their source locators. The starting queues at `2086d6b0` are 126 objective past-paper items with a structurally valid unverified key, 422 with a key-only structural error and 698 with missing figure or setup. The audit classifies missing context first and orders each queue by core course and known exam year. Use its graph and programme fields for the branch handoff. Preserve the question ID, source hash and item locator. Record official or independently derived key evidence and restore the original figure or preceding part only where the source allows that use. Keep unresolved items proposed. Report candidates, verified recoveries, held items and the resulting branch coverage on the same seed. See T047 for new goal exercises and T057 for release proof.

## v37 academic recovery

The 126 objective items with a stored key received two blind solves. The review passed 88, disagreed with six keys, found eight prompts that need review and returned no verdict on 24. The source crosswalk found exact originals for 286 of the initial 1,246 queued items. The release integrates the checked prompt receipts, the context review, 115 exam years from six exact PDF matches, and five numeric key normalizations. The five keep proposed trust pending the required blind-solve receipts. The current queues contain 418 key-only failures, 688 missing-context items and 43 unverified objective keys. The status and source locator remain in the audit for each unresolved item.
