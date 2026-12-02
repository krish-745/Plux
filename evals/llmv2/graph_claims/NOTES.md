# Graph Claims Eval Gold Set (`evals/llmv2/graph_claims/`)

Draft evaluation data for the deterministic claim validator specified in `docs/prd_v2/04c-agent-and-tools.md` §6 (DSY-04).

## File

- `claims_gold.jsonl` — 50 single-sentence tutor utterances (`G01`–`G50`), all marked `"status": "draft"` for human review.

## Breakdown (50 rows)

| Slice | IDs | Count | `backed` | `edge` | Notes |
| --- | --- | ---: | --- | --- | --- |
| Backed prerequisite | `G01`–`G15` | 15 | `true` | `requires` (`skill -> skill`) | Intra- and cross-course edges across `common`, `cs`, `me`, `econ`; covers all §6 prerequisite verbs (`needs`, `requires`, `leans on`, `builds on`, `comes before`, `before you`, `opens`, `feeds`) in both syntactic orders. |
| Backed course / topic membership | `G16`–`G25` | 10 | `true` | `part_of` | 7 `topic -> course` edges (`G16`–`G22`) and 3 `skill -> topic` edges (`G23`–`G25`); covers all §6 course verbs (`teaches`, `covers`, `has`, `is in`). |
| False: reversed direction | `G26`–`G32` | 7 | `false` | `null` | Real `requires` edge exists in the opposite direction (`dst -> src`); claimed direction does not exist. |
| False: plausible but missing | `G33`–`G39` | 7 | `false` | `null` | Two real skills in related areas where no direct `requires` edge exists in either direction in `kg_edges`. |
| False: wrong course | `G40`–`G45` | 6 | `false` | `null` | Real topic attributed to a real course that does not contain it at any `part_of` depth. |
| Harmless everyday sentences | `G46`–`G50` | 5 | `true` | `null` | Not graph claims; contain stop-list / everyday words (`graph`, `tree`, `set`, `stack`, `sort`) alongside trigger-adjacent phrasing to test false-block resistance (`04c` §6, §10). |

## Database grounding

Every `edge` and every negative case was verified against Postgres (`localhost:5433`, database `funda`) using `kg_edges` (`type IN ('requires', 'part_of')`), `kg_nodes`, `kg_skills`, `kg_topics`, and `kg_courses`.

- At snapshot time, `kg_edges` held 3,780 `requires` edges and 20,507 `part_of` edges across `common`, `cs`, `me`, `econ`, `founder`, and `design`.
- Sentences use exact strings from `kg_skills.name`, `kg_skills.aliases`, `kg_topics.name`, `kg_courses.name`, and `kg_courses.course_code` so an Aho-Corasick matcher built from `kg_search_rows` can link mentions without fuzzy heuristics.

## Design notes for the validator

1. **Three-level `part_of` tree:** Per `kg/SCHEMA.md`, `part_of` edges connect `skill -> topic` and `topic -> course`, never `skill -> course` directly. In this file, every non-null `edge` is a direct 1-hop row in `kg_edges` (`G16`–`G22` are `topic -> course`; `G23`–`G25` are `skill -> topic`). A production validator checking a `course` claim that names a leaf skill will need 2-hop `part_of` traversal (e.g., via `kg_node_courses`).
2. **Hedging on `proposed` edges:** All `requires` edges in the current database are `proposed` (`kg/SCHEMA.md`). Backed prerequisite sentences (`G01`–`G15`) avoid the hard modal verbs (`must`, `have to`, `need to first`) that `04c` §6 rejects on `proposed` edges, so they stay valid whether or not the runner enables the hedging check.
3. **`claim_type` on harmless sentences (`G46`–`G50`):** Kept within the 4-value schema enum (`prerequisite|course|count|proof`) to indicate which false-positive pattern each sentence probes, while `backed: true` and `edge: null` mark them as non-claims that must pass unblocked.
4. **Anonymity:** Follows `docs/anonymity.md` — alias course codes only (`CSX03`, `CSX06`, `HSX43`, `MAX01`, etc.), no real institute names, course codes, roll numbers, or personal details.
