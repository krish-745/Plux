---
id: D004
type: decision
date: 2026-11-10
owner: tech-3
status: proposed; tech lead to confirm. Product lead's yes still needed on the skill/ALU concepts (T001 Phase 5)
evidence: experiments/MULTILEVEL_KG_EXPERIMENT.md, kb/plan_kbv1.md
---

# D004: Multi-level educational knowledge graph, as one typed graph with verification layers

## Why

The flat plan (T001 Phase 6) made one graph of courses, modules, ALUs, skills and questions. Three needs push past it:

1. **Abstraction and drill-down.** A student moves both ways between "Algorithms" and "Master Theorem case 2" and down to the page that teaches it.
2. **Reuse across domains.** Probability belongs to Mathematics, Statistics and Machine Learning at once.
3. **Trust.** Official facts, reviewed teaching links and machine guesses have to be told apart at answer time.

A teammate's CSE/AI skill graph (61 courses, about 2,000 nodes, about 1,900 prerequisite edges, validated in `experiments/MULTILEVEL_KG_EXPERIMENT.md`) shows that a variable-depth skill tree per course is practical. It also shows the gaps: macro skills are tied to one course, there is no domain level and there is no page-level provenance.

## Options considered

| Option | Verdict |
| --- | --- |
| A. One fixed six-level tree (domain → macro → micro → outcome → ALU → evidence) | Rejected. ALUs and evidence are not abstraction levels of a skill, and a tree can't express reuse |
| B. Three separate graphs (academic, curated, inferred) | Rejected. Most queries cross layers (a verified course reaching a curated skill and inferred evidence), so joins would cross graphs and IDs would drift |
| C. **One graph, four axes, typed edges, every edge carrying `layer` and `status`** | **Selected** |
| D. No graph: relational tables and recursive CTEs only | Kept as the fallback. It covers prerequisites and roll-ups, but multi-hop exploration queries are harder to write and explain |
| E. Full Microsoft GraphRAG (LLM entity extraction plus community summaries as the main structure) | Rejected as the backbone. Its communities duplicate the curated macro-skill hierarchy and can be mistaken for official groupings. Kept as a discovery tool only |

## Decision

**Four axes, not one ladder:**

- **Concept axis:** Domain → MacroSkill → Topic (any depth, optional) → MicroSkill. Edges are many-to-many: a micro skill can sit under several macro skills, and a macro skill under several domains.
- **Academic axis:** Programme → Course → Module. Official, and kept separate from concepts.
- **Instructional axis:** LearningOutcome, ALU and AssessmentQuestion, linked to micro skills by TEACHES, PRACTISES and TESTS.
- **Evidence axis:** Document → Page → Chunk. These stay relational. The graph holds only chunk IDs on SUPPORTED_BY / EXTRACTED_FROM edges.

**Five edge families, never interchangeable:**

- taxonomy: PART_OF, IS_A
- prerequisite: REQUIRES (micro), PREREQUISITE_OF (course)
- educational: TEACHES, TESTS, COVERS
- semantic: RELATED_TO, APPLIES_TO
- evidence: SUPPORTED_BY, EXTRACTED_FROM

RELATED_TO never implies REQUIRES.

**Verification on every edge:**

- `layer` is one of `academic`, `curated` or `inferred`.
- `status` is one of `verified`, `reviewed`, `proposed`, `contested` or `rejected`.
- Each edge also records `method`, `source_id`, `source_page`, `evidence_quality`, `created_at` and `version`.
- Evidence rows live in a relational `edge_evidence` table.
- Only `academic` + `verified` facts answer authoritatively.
- Planning enforces only `verified` or `reviewed` prerequisites.
- Everything else is shown as a suggestion.
- A proposed edge is promoted only by a review row with a source quote.
- A conflicting source sets `contested`, keeps both pieces of evidence and stops enforcement until a person resolves it.
- `evidence_quality` describes the evidence (quote match, full-text score), never "probability of being true".

**Storage split:**

- Canonical records stay relational. AGE vertices carry only `id`, `name`, `layer` and `status`.
- Text and vectors stay in `chunks` / pgvector.
- Aggregation (counts, coverage) is SQL. DAG validation and ordering run in Python (NetworkX).
- AGE is a rebuildable view, materialised from the relational edge tables.

**Paper techniques:**

- RAPTOR summary trees are built per course or module corpus. Summary nodes link to micro skills with COVERS (`inferred`). Answers always cite leaf chunks.
- GraphRAG's local search becomes graph expansion: query → micro skills → neighbours → evidence chunks.
- Community detection runs only on the inferred layer as a discovery report, labelled as such.

## Fit with Adobe's brief

- PS 2.1 asks for prerequisites, skills and coverage that are traceable to a source. Verification layers make that visible.
- PS 2.5 asks why content was recommended. A graph path with citations answers it.
- PS 5 asks for the LLM/code split. Code verifies and enforces, and the LLM only proposes.

## Effect on existing work

Phases 0–4 are unchanged. The T001 Phase 5–6 schema becomes the additive migration `004_graph.sql`: domains, macro/micro mappings, `kg_edges` with layer and status, and `edge_evidence`. No existing table changes. The teammate's graph becomes the seed for the curated layer (status `unreviewed`), after the checks in the experiment.
