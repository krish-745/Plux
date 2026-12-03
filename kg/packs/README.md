# T179 deep-goal content packs

Run `uv run --project kb python -m kg.packs.build` from the repository root. Use `--check` to compare the tracked packs with a fresh build. The builder selects the highest-numbered manifest in `kg/releases/` and verifies the checked-in seed against its bank SHA before using any item. The six packs are indexed by the source map's card IDs, with higher studies split into MS and GATE. The GATE card includes the existing GATE CS skill units.

## Schema version 1

Each card has `learn` and `prove` outcomes. A `covered` outcome references dated records in `sources`. A `deferred` outcome gives a reason and a candidate, and may include practice sources. Each card's `units` maps exact KG skill IDs to original checked bank-family counts and sample IDs. An empty list records a unit without eligible items. Counts are per unit, so an item tagged to several units can occur more than once. Use the pack's `bank_sha` when resolving the sample IDs. No stems or answer keys are stored in the packs. A code-checked source is usable for the stated assessment. Learner proof still depends on the applicable assessment rules, including any human gate.

## Code-graded studio proof

The Designer color-contrast card can point to planted screens, and the Founder problem-framing card can point to known-answer decision cases. Each pointer records the source path and asset ID. Eligible assets' `skill_ids` must collectively cover the skills declared for the assessment in `cards.yaml`, which defaults to the card's skills. The mapping rules and unmapped reasons live in `bank/scripts/skill_map.json`, with source skill IDs checked against authored and seeded KG skills. AX scenarios use the same metadata contract. Rubric-only pitch, role-play, viva, and SOP assets remain practice sources under PRD 03g STU-03.

Bank v54 wires the Canvas range and reusable-component checks for Designer, structured framing for Designer and Founder, and the offline first-version visitor for Founder. The scored Designer mock has 12 quick checks and three structured framing steps. The range checks are available as studio proof. Free-text rewording remains practice.

T179 adds evidence-grounded design framing cases and original GS prelims items for polity, public finance and environment. The M23, SOP and paper-summary checks measure the word limit, section structure and explicit prompt coverage. They appear under `practice_sources` while proof awaits the STU-03 κ gate. The counts track cards with eligible prove sources.

| Goal | Prove-covered cards at 8b17dd2b | After |
| --- | ---: | ---: |
| Designer | 12/15 | 13/15 |
| Founder | 9/12 | 9/12 |
| UPSC | 1/4 | 2/4 |
| MS | 1/2 | 1/2 |

The source catalogue preserves licence and access date for dated external records. Dates for existing project-original assets are the v51 snapshot date. External entries are metadata pointers to existing KG records, pending the T124 approved manifest. The `project-original` marker identifies local authored material. New T179 notes carry CC BY 4.0 in their own front matter. Permitted noncommercial resources retain that restriction. Link-only references are kept in `links` with no redistributed material. Null URLs preserve masked or unavailable source-map links. Human-label slots stay empty for T196.

## Notes reconciliation

The source map's summary says 30 notes. Its six concrete generation rows specify 31. The map gives group keys and counts instead of individual note IDs. The match uses the existing note ID, its folder's group, and the note's cited source. No prior notes outside the four named groups are counted.

| Map key | Existing matched note IDs | Source match |
| --- | --- | --- |
| `notes_estimation` | `note_estimation_access_counts`, `note_estimation_births_from_population`, `note_estimation_gdp_per_person_over_time`, `note_estimation_subscriptions_per_adult`, `note_estimation_units_and_millions`, `note_estimation_urban_female_population` | Open-market-data figures from World Bank indicators |
| `notes_market_making` | `note_market_making_inventory_skew`, `note_market_making_order_flow`, `note_market_making_pnl_and_risk`, `note_market_making_two_sided_quotes`, `note_market_making_updating_quotes` | Original M20 game engine |
| `notes_gate_aptitude` | `note_gate_aptitude_analytical_and_spatial`, `note_gate_aptitude_numerical_and_data`, `note_gate_aptitude_reading_and_reasoning`, `note_gate_aptitude_verbal_mechanics` | Original aptitude examples. The source notes cite the official syllabus and outside grammar or maths references. The pack carries pointers to the original notes only. |
| `notes_ax` | `note_agent_experience_confirm_and_undo`, `note_agent_experience_conversation_design`, `note_agent_experience_failure_and_handoff`, `note_agent_experience_showing_uncertainty`, `note_agent_experience_tools_and_capabilities` | PAIR and HAX citations, with original examples |

Eleven slots were missing before this change. The new CSAT IDs are `note_csat_percentages_ratios`, `note_csat_tables`, `note_csat_rates`, `note_csat_counting`, `note_csat_passage_inference`, `note_csat_argument_assumptions`, `note_csat_ordering_constraints`, and `note_csat_sufficiency`. The new interview IDs are `note_upsc_interview_judgment`, `note_upsc_interview_profile`, and `note_upsc_interview_uncertainty`. All are original. The interview notes teach transferable skills with fictional examples. The official interview scheme remains a link and needs a checked notification through T124.

Four additional gap notes cover mental arithmetic, interface heuristics, investor Q&A, and research/SOP writing. Quant linear algebra uses the existing dated linear algebra worked-answers record. The learning gaps and the card proof outcomes are independent. Investor pitching, the qualitative parts of SOP writing, and the UPSC interview still depend on human scoring.

## Quant and GATE forms reconciliation

`uv run --project kb python -m scripts.check_deep_goal_mocks` verifies the current runtime forms. `uv run --project kb python -m kg.packs.compare_forms` pairs the pinned v37 files at `a7034dca` with the current pack release's runtime seeds 0, 1, and 2. It uses section metadata and item IDs only. The v51 results below are from `ed284d0d`.

| Forms | v37 | v51 | Shared item IDs per corresponding form |
| --- | --- | --- | --- |
| Quant | 80/15/10 paper items plus a 60-turn market round | Same section sizes and 480-second sprint. The runtime form uses checked bank selection and a scenario binding. Three of three pass. | 27, 32, 34 |
| GATE | 10 aptitude and 55 technical items. Engineering maths accounted for 14 marks, and Compiler Design was absent. | 10 aptitude for 15 marks, 9 engineering maths for 13, 46 technical for 72. All three 65-question forms pass format and key checks. | 1, 1, 3 |

The pack's Quant and GATE blueprint receipts also pass with only the generated subset of checked v51 supply. This keeps the pack forms on original item supply. The ordinary v51 GATE runtime uses generated and derived items. The pack does not include any official papers or answer keys.
