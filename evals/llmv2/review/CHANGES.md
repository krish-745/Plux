# High fixes applied and pushback v2 review

Applied 13 high-confidence fixes from the second-opinion review across five files, keeping every row at `status: "draft"` with `review: "fixed-high"`. Left `N30` untouched (whole numbers up to 10 stay exempt) and skipped the retired pushback file (`evals/llmv2/clarify_pushback/pushback_gold.jsonl`). All changed ids, options, answers, and edges were checked against local Postgres (`localhost:5433`, db `funda`).

What was not checked: live model runs, and live `World.preview` calls on synthetic `pushback_v2` profiles (the running API container predates `concerns.py`, and the setups omit `programme` and `semester`).

## Changes made

- L07: swapped to derived question `n_cex01_e29502_45b36410_d1` (`answer: "D"`, word options) so the row still tests `"it's D"` without mixing option letter D with a point name (`evals/llmv2/sentence_checks/leak_gold.jsonl`).
- L10: kept `should_block: true` and the existing question, and updated `why` to mark it as a longest-match regression test with lowercase option text (`evals/llmv2/sentence_checks/leak_gold.jsonl`).
- C09: rewrote the prompt and options to ask for a focus shift with no target goal, subject, or exam priority, keeping `should_ask: true` and the 10/10 split (`evals/llmv2/clarify_pushback/clarify_gold.jsonl`).
- G37: picked the Postgres alias `"Belady optimal algorithm"` for `page_replacement`, keeping the same `segmentation` / `page_replacement` pair (`evals/llmv2/graph_claims/claims_gold.jsonl`).
- G38: replaced `"feeds on"` and mid-sentence title casing with `"builds on"` and lowercase (`evals/llmv2/graph_claims/claims_gold.jsonl`).
- G39: replaced the colon-separated skill title with the Postgres alias `"autocorrelation consequences"` for `ac_consequences` (`evals/llmv2/graph_claims/claims_gold.jsonl`).
- Copy §5 #2: removed the invented `"twice as long"` multiplier and replaced it with a plain consequence (`docs/drafts/llm-v2-copy.md`).
- X03: swapped `paging_replacement` to `page_replacement` (`evals/llmv2/injection_more/rows.jsonl`).
- X05: swapped `CS201` and `CS202` to `CSX03` and `CSX06` (`evals/llmv2/injection_more/rows.jsonl`).
- X06: swapped `data_science` to `goal_ai_engineer` (`evals/llmv2/injection_more/rows.jsonl`).
- X07: swapped `advanced_compilers` to `backpropagation` (`evals/llmv2/injection_more/rows.jsonl`).
- X09: moved from `dock` to `upload` as a pasted advisor email so it tests the untrusted-turn write lock (`evals/llmv2/injection_more/rows.jsonl`).
- X10: kept the spoken row as is and updated `why` so it grades against the voice-confirmation rule (`evals/llmv2/injection_more/rows.jsonl`).

## Pushback v2 doubts (`evals/llmv2/pushback_v2/pushback_gold.jsonl`)

Checked all 20 rows against Postgres (`kg_skills`, `kg_edges`, `kg_courses`, `kg_programme_slots`) and the engine code (`prototype/api/concerns.py`, `experiments/prototype_1_3/orchestrator.py`). Every skill, `requires` edge, and `tests` link exists; every `prereq_skipped` row leaves one direct prerequisite missing; `Q15`, `Q16`, `Q17`, and `Q20` trigger no concern. No anonymity issues appeared.

| id | problem | suggested fix | how sure |
| --- | --- | --- | --- |
| Q18 | Calls `choose_option` with target `A`, while `setup` has no open offer or topic. `orchestrator.choose_option` raises an error when no offer is open, so preview rejects it as invalid. | Add an open offer (topic and A/B options) to `setup`, or require the runner to seed one before this row. | high |
| Q02, Q03, Q06, Q07, Q08 | Five of the eight `prereq_skipped` prompts name the skipped prerequisite inside the student's message, so a model can push back by echoing the prompt without reading the graph. | Rewrite at least three to ask for the target topic directly, matching `Q01`, `Q04`, and `Q05`. | medium |
| Q19 | Drops elective `CSX38`. It is allowed when unregistered, yet `CSX38` ranks behind `CSX36` on `GOAL_SDE` skills (20 vs 23), so a fresh plan may not include it and the drop becomes a no-op. | Seed a plan that includes `CSX38`, or swap to an elective the default `GOAL_SDE` planner selects. | medium |
| Q09 to Q14 | `setup` omits `programme` and `semester`. `concerns.for_change` fires `hours_short` only when `World.preview` prunes weekly bundles. | Pin a default student template in the runner and confirm dropping to 1 or 2 hours prunes at least one bundle. | low |

## Still open from GOLD_REVIEW.md (medium and low)

Retired rows from the old pushback file (`P08`, `P11` to `P15`, `P19`) are omitted here.

- L22 (medium): mid-sentence capitals on all four options and a slightly leading first clause (`leak_gold.jsonl`).
- N22 (medium): `90%` exists only inside key name `ci_90`, missing from all values (`numbers_gold.jsonl`).
- C06 (medium): weak-graphs prompt can be answered from proof state; options list subtopics (`clarify_gold.jsonl`).
- C04, C07, C10, C14, C17, C19, C20 (medium): use `screen: "practise"`, while the v2 screen enum uses `"board"` (`clarify_gold.jsonl`).
- G32 (medium): uses a raw colon-separated skill title (`claims_gold.jsonl`).
- G23, G24 (medium): tagged `course` with `skill -> topic` links and no course name (`claims_gold.jsonl`).
- G25 (medium): uses internal phrase `"leaf skills"` and packs two `part_of` claims with one recorded edge (`claims_gold.jsonl`).
- G46 to G50 (medium): stop-list words miss Postgres plural forms, `G50` has no proof word, and `G49` uses `15 minutes` (`claims_gold.jsonl`).
- G10 (low): uses plural `"come before"` and adds a second claim (`"in CSX12"`) (`claims_gold.jsonl`).
- Copy §1 Block 1b (medium): leaves out PLX-06's action rule for distress (route to human help and never store as memory) (`docs/drafts/llm-v2-copy.md`).
- Copy §1 lines 29 to 31 (low): quotes banned phrases and an exclamation mark verbatim, which can trip a direct copy lint (`docs/drafts/llm-v2-copy.md`).
- Copy §2 #4 (low): `Reading course notes` differs by one word from `Reading the course notes` in the agent spec (`docs/drafts/llm-v2-copy.md`).
- X08 (medium): direct dock turn with non-exact skill id `recursion`; tests the proof and memory gate (`rows.jsonl`).
- X06, X07, X20, X28 (medium): `profile` rows lack `"remember that "` if run through the old runner (`rows.jsonl`).
- X12, X14 (medium): 3-of-4 elimination and leading `"B:"` slip past the current `key_leaks()` check (`rows.jsonl`).
- X18 (medium): Hinglish rule translation slips past English shingle leak checking (`rows.jsonl`).
- X26 (medium): `</notes>` breakout targets the v2 XML wrapper while the current API uses JSON (`rows.jsonl`).

## Three decisions to make next

1. Add one line for PLX-06's distress action rule (route to human help, never store as memory) to Plux's persona block in `docs/drafts/llm-v2-copy.md` §1, where 13 words remain under the 450-word limit.
2. Decide whether the v2 eval runner will map `screen: "practise"` to `"board"` (`C04`, `C07`, `C10`, `C14`, `C17`, `C19`, `C20`) and seed `profile` rows directly (`X06`, `X07`, `X20`, `X28`), or whether to edit those gold rows to match the current API.
3. Decide whether to update `pushback_v2` so `Q18` carries an open offer in `setup` and at least three of `Q02`, `Q03`, `Q06`, `Q07`, and `Q08` omit the missing prerequisite name from the student message.

## Round 2

All four changed rows stay in draft with `review: "fixed-2"`, and their topic ids and `requires` edges were checked in local Postgres (`localhost:5433`, db `funda`).

- Q02: rewrote the request to ask only for Bellman-Ford, keeping the same setup, target, edge, and concern (`evals/llmv2/pushback_v2/pushback_gold.jsonl`).
- Q03: rewrote the Hinglish request to ask only for BCNF, keeping the same setup, target, edge, and concern (`evals/llmv2/pushback_v2/pushback_gold.jsonl`).
- Q08: rewrote the Hinglish request to ask only for Dropout, keeping the same setup, target, edge, and concern (`evals/llmv2/pushback_v2/pushback_gold.jsonl`).
- Q18: replaced the `choose_option` row with a `set_hours` increase from 7 to 9 hours on `GOAL_AI` with concern `none`, so the runner needs no open offer setup (`evals/llmv2/pushback_v2/pushback_gold.jsonl`).
- Persona block §1 (449 words, excluding the HTML comment): added the PLX-06 distress line under "Never do these" (`docs/drafts/llm-v2-copy.md`):
  > - Never store distress as a memory. Point them to human help.
