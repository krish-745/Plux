---
id: T041
type: task
owner: tech-3
status: open
stream: 3
feeds: [4, 1, 2]
assigned_by: product-lead
priority: high
links: [R-378, KG-07, KG-09, T034, T040, T035, Q-HOST]
updated: 2026-12-01
---
# T041: Collect the deep-goal sources from the map

**Why:** Quant, Designer, Founder, UPSC and higher studies need learn notes, graded proof and goal-format mocks (`docs/prd_v2/03g-studio-and-deep-goals.md` §4, `docs/prd_v2/02-scope-and-students.md` §2.3 depth rule). The map of what to collect, card by card, is `docs/sources/deep-goals/source-map.yaml`. Nothing in it has been downloaded yet. This task collects it, so that T034 can load it.

**Read first:**
- the map's header, which explains its status and method codes;
- `ScrapMethods.md` in the rawData folder under docs/sources on branch `origin/wbs/3.3-source-registry`, for methods A to I, the share check (§4.I.1) and the manifest format;
- `docs/anonymity.md`.

Don't restate them here.

**Hard rules (an auto-mode agent must stop, not guess):**
- **Never download a row whose status is `verify`, `link` or `not_usable`.** Only `ship` and `ship_nc` rows are downloaded. `link` rows become link records (method I) after the share check.
- **Never collect GEN rows.** They are generation specs for stream 4 (T034 step 7) and T040. This task only collects outside sources.
- Raw downloads go to `~/funda-corpus/deep-goals/<source-key>/`, one empty folder per source, never into git. Never run a script that came inside a download.
- A host named after an institute stays masked. The real host goes in the gitignored `docs/sources/private/` folder only.
- Write no person's name, coordinator name or email anywhere in the repo.
- Don't contact any site owner or organiser. There are no permission asks (below).

**Auto steps:**
1. Run `python3 docs/sources/deep-goals/check_map.py`. It must PASS before you start and after every edit to the map.
2. For each `ship` or `ship_nc` source, in map order:
   - collect it with its method (A OCW zip, B clone, C file, D polite crawl on allow-listed paths, F API);
   - write one manifest row with `field: <goal>`, the licence, `nc: true` for ship_nc, the SHA-256, `as_of`, and the map key;
   - keep only the parts the map's cards point at. For example, keep 15.401's options lectures and problem sets, not the whole course.
3. For each `link` source, run the share check, then write a link record with our own one-line summary. If the check fails, write the row to `logs/excluded.jsonl` and set the map row to `not_usable` with the reason.
4. Normalise exercises that come with answers (method H) into the exercise schema, keeping `answers: partial` honest. This applies to OCW solutions and WCAG ACT examples if their licence clears (not OpenStax: link-only).
5. Write the per-card coverage report a new coverage.md beside the map: for each card, the learn, prove and mock rows collected, what's missing, and which GEN spec covers the gap.
6. Update the map: set `verified_by: page`, `available` and the real `items` count for each row you touched, and re-run the check.

**Needs a person (the agent lists these in the coverage report and stops on them):**
- **Licence checks** that turn `verify` rows into ship, link or not_usable: Grinstead and Snell (GPL or FDL), WAI and ACT pages, 18F, Material 3 page by page, the Zenodo record, UBC cases, PIB, the Constitution text, the budget site, the OCW UI and technical-writing slugs, and CS183B. Open each licence page in a browser; several government sites block scripts.
- **No permission asks** (licence pass, 2026-11-29). Asking UPSC or the GATE organiser is out of reach, so all four are link-only:
  - UPSC papers and keys, and GATE papers: link records. Students take the real paper on the official site and may report their own score. Our mocks copy the format, never the text.
  - OpenStax: every preface bars "ingestion into" LLMs or generative AI offerings without written permission, and our retrieval puts text into an LLM. Its books are link-only; MIT OCW (15.390, 15.401, 18.05, tech comm) and Grinstead and Snell replace them as learn sources.
  - PAIR guidebook: no licence on the page. We write our own `notes_ax` from the ideas and cite PAIR and HAX as links.
- **Facts typed by a person:**
  - the UPSC 2026 exam scheme from the notification (the mock's marks are still *lead*);
  - the optional-subject table from the latest annual report;
  - the GATE CS syllabus lines mapped to CSE graph nodes.
- **Hand picks:**
  - 3 to 5 quant candidate reports (formats only);
  - 2 to 3 NPTEL courses for GS;
  - the 20 Wikipedia decisions for founder cases.

**Done when:**
- `check_map.py` passes.
- Every `ship` and `ship_nc` row is collected, or excluded with a reason.
- Every `link` row has a link record or an exclusion.
- coverage.md shows each card in the map with at least one learn source and either a collected prove source or a named GEN spec.
- `scripts/anonymity-check.sh` passes, and a direct grep of `docs/sources/` for the `.anonymity-local` terms finds nothing. The script only scans tracked files.
- No `verify` row was downloaded. The manifest is the evidence.

**Hand-off to T034 (tech-1):**
- the manifest rows and normalised exercises under `~/funda-corpus/deep-goals/`;
- coverage.md.

T034 loads them into the goal graphs (its steps 7 to 11) and builds the GEN families. T040 writes the planted lists and labels named in `needs_a_person`. T035 samples 10% of the generated keys.

**Not in scope:**
- generating items (stream 4 and T040);
- campus data (T034 step 13);
- the planner;
- new-course processing (on hold).

## PRD v2 delivery check

**Delivery prerequisites and decisions** — source-use decisions, independent of private-fetch blockers

**Licence-aware deep-goal source collection**

**Rows:** R-378. **Owner:** tech-3; product lead resolves disputed licence uses, tech-1 loads legally usable material.
- Goal/boundary: every frozen card has lawful learn/prove/mock or a generation spec. Reuse source-map check passed at `038f7c7b`; mapping is not collection or licence authorization. Respect link-only and no permission asks per Nov 29; treat noncommercial restrictions against engineering's commercial-use gate as unresolved for redistribution. No non-notes external payload, including derivatives, embeddings and batch gates unless allowed by the stricter policy.
- Paths/base: `docs/sources/*`; T009 source registry, T004 OCR follow-up, T033 citations; T034 consumes versioned manifest. No new network fetch approved here.
- Check B→S: `python docs/sources/deep-goals/check_map.py` plus inspect `coverage.md` per card. Verify source-use decisions for display, local grade, remote generate/embed and ship (or explicit prohibited); planted link-only/verify/restricted marker absent from ship and fake provider captures. Run anonymity check on tracked and uncompressed exports.
- Handoff: Data. Licensed/link-only/unavailable mapping with named code specs, masked hashes and caveats. Fallback: generate original synthetic specs or preserve official source links without copying content.

## Learning-loop provenance note (2026-12-02)

The product lead requested a follow-up audit for the full bank as well as newly authored drafts. Start from each active release question ID. Resolve the question's source record, its `tests` edge to the skill, and the skill's applicable goal and programme. Reconcile past-paper IDs and hashes, note chunks, external registry IDs and licence/purpose rules, and original family IDs/versions against the curriculum and source maps. Report missing links, mismatches and older versions by release. Deep-goal map entries marked `link`, `verify`, or restricted-purpose need separate treatment from text licensed for distribution. Keep proposed and verified provenance distinct, and preserve the bank owners' release workflow. This audit has yet to run across the full bank.

The manifest at `codex/prd-v2-learning-loop` checkpoint `1a3444c2` resolves curriculum and evidence references for 51 scale-wave skills. Use it as a starting shape for the generated lane. The preserved earlier 144-draft eval comparison has three exact duplicate stems in the KNN and separable-equation families. Include those in the audit if those drafts are considered for admission.

Checkpoint `5513726b` adds the five-skill `residual_sources.json` manifest, using curriculum and linked past questions or an identified supporting reference. The manifests cover 56 new draft skills. The released bank still needs an item-by-item provenance reconciliation.
