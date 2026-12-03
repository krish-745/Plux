# Multi-level KG experiment

Decision under test: `ops/decisions/D004-multilevel-kg.md`. Plan: `kb/plan_kbv1.md`.

## Subset (chosen from inspected data)

| Course | Why | In the DB (docs / chunks) |
| --- | --- | --- |
| CS1101 Foundations of Programming | Start of the chain | 19 slide decks / 570, 15 PYQs |
| CS1201 Data Structures | Middle; shares recursion and asymptotics with CS2101 | 34 slide decks / 804, 10 PYQs, a 1,591-chunk question bank |
| CS2101 Algorithm | Many prerequisites (master theorem, DP, graphs) | 38 slide decks / 770, 4 PYQs |

- **Concept skeleton:** the team skill graph `cs_ai_kg/kg/cse/out/graph.json`, restricted to nodes rolling up into these three courses plus everything they transitively require.
- **Course facts:** the verified relational catalogue.
- **Evidence:** the existing chunks (text layer; no new OCR).

Mathematics material (MA1201) is mostly scanned and not yet OCR'd, so the cross-domain link is a keyword-proposed `ALSO_IN_DOMAIN` edge, not evidence-backed.

## Validation of the teammate's graph (whole CSE graph, measured 2026-11-10)

| Check | Result |
| --- | --- |
| Nodes / edges | 2,005 nodes (1,509 leaf skills), 4,007 edges (2,078 part_of, 1,929 requires) |
| Requires cycles | 0 |
| part_of is a DAG | yes; 66 nodes reused under more than one parent (shared concepts) |
| Dangling edge ends | 0 |
| Courses matching our catalogue | 61/61; credit disagreements 0 |
| Requires pointing to a later semester | 0 |
| Cross-course requires | 600 of 1,929 |
| Duplicate names | 6 (for example "structures", "decision trees", "recurrence relations") |
| Provenance | 80% of node names from syllabus text, 20% `inferred`; **no page-level source on any edge** |

**Verdict:** structurally sound and reusable as the curated layer's seed. It is not verified: its requires edges have no source quote, and its macro skills belong to one course each. It is imported with `layer=curated, status=unreviewed` and never enforced.

## Hypotheses

- **H1 (A):** one graph with four axes can answer the seven navigation questions in under 100 ms each on a 3-course subset.
- **H2 (A):** full-text search can attach lecture evidence to at least 60% of micro skills and PYQ evidence to at least 30%, without new OCR.
- **H3 (C):** layer and status on every edge keep authoritative answers (verified course facts) apart from suggestions (unreviewed prerequisites).
- **H4 (D):** the REQUIRES DAG yields a valid, ordered sequence for a target skill, and most steps have a resource.
- **H5 (B, not run yet):** RAPTOR improves broad, multi-section questions over flat hybrid retrieval, with no loss on narrow ones.

## Pass/fail

| Exp | Pass when |
| --- | --- |
| A | All seven queries return non-empty, correct-looking results; 0 cycles; 0 dangling IDs |
| A-evidence | 20-link spot check (person or agent): at least 70% of SUPPORTED_BY links really teach the skill |
| C | No unreviewed edge has `enforce=true`; the course fact is served from the academic layer |
| D | Order respects every REQUIRES edge; at least 70% of steps have a resource |
| B | Hybrid+RAPTOR beats hybrid on broad queries by at least 0.1 recall@5 on hand-written queries |

## Resource limits

- No OCR and no embedding runs.
- No LLM calls in A, C or D.
- Writes only to AGE graph `exp_mlkg` and schema `exp`; both are rebuilt by the script.
- RAM: the run must not start while free RAM is under 2 GB.

## Commands

```
PYTHONPATH=kb/src python experiments/mlkg/run_exp.py <KG_DIR>/cse/out/graph.json <work>/exp_mlkg_result.json
```

## Results

Run on 2026-11-10. The run was slow to start under RAM pressure but completed. Raw output: `KB_WORK_DIR/exp_mlkg_result.json`.

**Subset:** 196 skill and topic nodes (141 micro skills). The graph has 306 vertices and 512 edges: 203 PART_OF, 197 REQUIRES, 4 ALSO_IN_DOMAIN, plus evidence edges. Load took 1.4 s. There are 0 cycles and 0 duplicate names.

**64% of the subset's nodes are `inferred`, against 20% across the whole graph.** Prerequisite chains pull in many invented bridge skills, which is a strong reason to keep the graph unreviewed.

| Probe (target: `master_theorem`) | n | ms | Result |
| --- | --- | --- | --- |
| A1 courses teaching it | 1 | 268 | CS2101 |
| A2 transitive prerequisites | 16 | 167 | recursion tree, big-Ω, loops, C basics … |
| A3 lecture evidence | **0** | 3 | full-text found no slide chunk for "master theorem" |
| A4 PYQs testing it | 1 | 1 | algo mid-sem p.1 |
| A5 skills shared by CS1201 and CS2101 | 7 | 84 | BST, MST, shortest paths, asymptotics … |
| A6 domain → skill → page | 3 | 3 | e.g. `c_while_do_while` → CS1101 loops deck p.29 |
| A7 skill up to domain | 1 | 114 | Computing (the maths link is missing for this skill) |

| Hypothesis | Verdict |
| --- | --- |
| H1: 7 queries, each under 100 ms | **Partial.** 6 of 7 are non-empty; the variable-length PART_OF/REQUIRES walks take 110–270 ms in AGE. Fix: precompute closures in SQL, or use NetworkX for chains |
| H2: lecture evidence ≥ 60%, PYQ ≥ 30% | **Lecture fails (56/141 = 40%); PYQ passes (49/141 = 35%).** Exact-phrase full-text is too strict for skill names. Next step: dense plus synonyms, or ALU tagging |
| H3: verification separation | **Pass.** The CS2101 credits come back as `4.5 / verified / academic`; the prerequisite comes back as `curated / unreviewed / enforce=false` |
| H4: valid ordered sequence, ≥ 70% of steps with a resource | **Order passes** (a DAG with 17 steps, from C basics through recursion to asymptotics). **Resources fail: 7/17 = 41%** |
| H5: RAPTOR | Not run |

**Takeaway:** the structure works, the trust labels work, and ordering works. Evidence linking is the weak link: about 60% of skills have no lecture page. That is the next thing to fix, ahead of RAPTOR.
