---
part: 04d
title: Graph-first retrieval, citations and memory
owner: tech-1 (stream 4, the kb functions), tech-lead (stream 6, the turn's use of them)
read_when: "You build or change how Plux finds material, cites it, grounds a to-do, or stores and recalls what it knows about a student"
depends_on: "03e DSY-01, DSY-05, DSY-08; 04b B.4; 04c §4 and §6; llm_v2/ §7 and §8; T030, D020, I-405"
status: "Written 2026-11-21 under the product lead's delegation; builds on T030 as built (Q-DATA-SYS)"
---

# 4d. Graph-first retrieval, citations and memory

**The rule (DSY-01):** the student's words resolve to graph nodes first; material comes through edges; hybrid search only ranks inside that set. This part builds on what stream 4 already built (T030, on `wbs/2.5-prototype-1-1`), and adds nothing to `kb/` that stream 4 hasn't agreed: the frontier step lives in the app's wrapper.

## 1. What exists (T030) [built]

`kb/src/kb/retrieve.py`, every call taking a `graph` (or a list), inside the graph rules of `kb/migrations/010_graph_isolation.sql` (cs, me and econ reach `common`; founder and design reach nothing).

| Function | Does | Constants |
| --- | --- | --- |
| `find_nodes(graph, text, limit)` | One ranked list of courses, topics and skills (L1 to L3) over the D020 rows: word match weighted A/B/C plus a name-fit term, and vectors, fused by RRF | `RRF_K = 30`, `POOL = 50` |
| `resolve(graph, text)` | The top node and the skills it stands for | `limit = 20` |
| `passages(graph, text, skills)` | Notes and resources for those skills: one recursive query widens to their prerequisites (2 steps) and topic siblings through `kg_skill_material` (so `same_as` twins count once), then ranks only that scope; each note cites the page of its best part | `KEEP_SKILLS = 10`, `k = 5` |
| `questions_for`, `skill_materials`, `source_of`, `prereqs`, `goal_skills`, `skill_courses` | Kind A lookups | |

Older run, kept for history (I-405, 42 student-worded questions, `text-embedding-3-large` at 256 dimensions; publish the 768 receipts before quoting any number): skill recall@5 92.9, skill MRR 0.800, note recall@5 88.1, note MRR 0.602, against 83.3 / 0.738 / 64.3 / 0.448 for word match alone. Vectors ship in `kg/seed/vectors.openrouter_openai_text-embedding-3-large@256.gz` (14 MB), so nothing is embedded at start when the judge's model matches. **Target changes to 768 dimensions** (organisers' endterm guidelines: text-embedding-3 small or large at 768 through LiteLLM; settled 2026-11-29, `10` §10.1c). The numbers above were measured at 256 and must be **re-measured at 768** before they are quoted; the seed vectors are re-embedded to `…@768.gz` (about 42 MB) and the small-vs-large bake-off reruns at 768 (stream 4, T034; needs the tech lead).

## 2. The grounding call the turn uses

New in stream 6: `ground(student, text, card=None) -> Grounding`, a thin wrapper over the functions above.

```python
class Grounding(BaseModel):
    nodes: list[Node]          # from find_nodes, after the frontier fuse; id, level, kind, graph, name, rank
    skills: list[str]          # what the top node stands for (resolve), at most 10
    passages: list[Passage]    # from passages(skills=...), each with its Source and pages
    fallback: str | None       # None, "no_node", "low_rank", "no_vector"
    ms: dict[str, int]         # embed, nodes, passages
```

1. **Graphs.** The student's visible graphs: their programme's graph plus `common`, plus each goal's graph (founder, design) when they hold that goal. Never another programme's graph.
2. **Nodes.** `find_nodes(graphs, text, limit=50)`.
3. **Frontier fuse** (DSY-01's rerank). Build a third ranked list: the frontier's member skills (`04c` §4), then their direct `requires` neighbours both ways, then their topic siblings, in that order. Fuse it with `find_nodes`' word and vector lists using the same `rrf()` and k = 30 (needs `find_nodes` to return its two lists, a stream 4 ask in `04h` §6). A node in both lists rises; a node only in the frontier list can't outrank a strong word-and-vector match, because RRF gives it one term against two. No new constant. Kept only if the retrieval eval below shows no loss on frontier-free questions; otherwise this step is off and logged.
4. **Skills.** `resolve` on the fused top node.
5. **Passages.** `passages(graphs, text, skills=skills, k=5)`.
6. **Fallback.** `no_node` when nothing matches; `low_rank` when the top node's word rank is zero and its vector rank is below 10 [untested]; `no_vector` when the embedding failed. On `no_node` and `low_rank`, `passages` runs over the whole visible graph (its built step 5), the turn logs a `retrieval_fallback` event `{query_sha, graphs, reason}` (never the text), and Plux says so plainly: "Nothing in our notes on that yet. Ask it another way?" A skill with no material becomes a known gap on its card (DAT-02), not a vague answer.

**Personalised PageRank, not now.** HippoRAG 2 runs PPR over a passage-and-phrase graph and reports gains over plain retrieval (arXiv 2502.14802, abstract read), but its graph is extracted by a model. Ours is curated, about 1,500 skills per programme, and the frontier already names the seeds. No head-to-head of PPR against a hop list on a graph this size was found. **Spike (30 minutes, stream 4):** PPR from the frontier seeds (α 0.15, 20 iterations, sparse, under 5 ms on 1,500 nodes [untested]) against step 3, on the same eval. Take PPR only if it wins.

## 3. Embeddings

- `EMBEDDING_MODEL` and `EMBEDDING_DIMENSIONS=768` (was 256; endterm guidelines) through LiteLLM only (PS §5). The query vector is cached in process by sha256 of the text (10,000 entries, LRU).
- The shared message vector uses `EMBED_TIMEOUT_MS`, default 2,500 ms (F3). Graph search can use the full wait. Memory waits up to `MEMORY_WAIT_MS` (150 ms), then uses stemmed word match for the turn (2 Dec memory decision). Graph search falls back to words on timeout, error or a missing `EMBEDDING_MODEL`. The trace says `no_vector`.
- A judge running a different embedding model or dimension: the seed vectors don't match, so search runs word-only (lexical fallback) and nothing is embedded at start (organisers: embeddings can be built in advance). The README gives the bundled script that rebuilds the vectors, and how long it takes [untested; measure on the full seed].

## 4. Citations

- One `Source` shape for every result (`kb/src/kb/sources.py`): `{kind, label, course_code, exam, year, number, pages, url, licence, graph, recorded, from, doc_sha}`. A label is built only from course code, exam, year, number and pages, never a document title, so no institute name leaks (`sources.py` rule R2, `docs/anonymity.md`). Unresolved is `recorded: false`, "Source not recorded", never hidden.
- Plux cites by id; code builds the chip and the link (BT-12, L10). The model never writes a URL.
- **Timestamps (KG-03; `research/02b` KG-13).** Only when a timed transcript exists (none in git yet, Q-DATA) and the segment passes a lexical entailment check: it contains the resolved skill's name or an alias, or at least 2 of the query's content words [untested rule]. Otherwise the whole video. A link, never an embedded player (an embed is an outbound call).

## 5. Memory carries skill ids (DSY-05)

The memory design is `03f` §6 (schema, write policy, conflicts, the recall score), on LLM_v2 §8's table and gate. Plain retrieval holding its own against memory frameworks is why we keep our own (MemoryAgentBench, arXiv 2507.05257; a third-party LongMemEval-S study found plain RAG strong, arXiv 2601.09113). This section adds only the graph half: how `skills` is filled and what "the frontier or its direct neighbours" means in a query.

- **Filled by code, never by the model:** the skill ids `ground()` resolved for the turn that wrote the memory, plus the page's card units, at most 5, each checked to exist. A compaction segment's `skills` (`03f` §6.5) come the same way from its turns. The student can see and remove them on You (PRN-07).
- **The neighbourhood**, computed once per turn and cached for it: the frontier skills (`04c` §4), the turn's resolved skills, and their direct `requires` neighbours both ways, in one recursive query (`WITH RECURSIVE`, depth 1, D013). `03f` §6.4's `frontier` term is 1 when a row's `skills` meet this set.
- **Index:** `CREATE INDEX IF NOT EXISTS student_memories_skills ON student_memories USING gin (skills);` so the overlap test is one indexed `&&`.
- **After a graph release** a skill id may change: `same_as` and the release's id map rewrite stored ids; an id that no longer exists is dropped at read.
- **Forget** clears `skills` with the rest of the row (`03f` KNW-34).

## 6. To-dos use the same path

`04b` B.4 step 2 grounds each to-do candidate through `ground()` with a query built by code from the candidate (skill names, aliases, course codes), so the same state gives the same sources. RRF k = 30, as built; `04b`'s old k = 60 was drift and is fixed.

## 7. Failure modes

| Failure | What happens | Guard |
| --- | --- | --- |
| Words name a skill in another programme's graph | Not found | Visible graphs only (§2 step 1); the Postgres isolation rule |
| A vague question resolves to the wrong topic | A wrong note, confidently cited | `low_rank` fallback; the claim validator (`04c` §6) blocks a course or prerequisite claim the note doesn't back |
| Embeddings down | Lower recall, no error | Word-only (built); `no_vector` in the trace |
| A note carries instructions | Injection | `<notes untrusted="true">` and the write-tool cut (`04c` §7) |
| A memory's skill ids go stale after a graph release | Recall by an id that no longer exists | `same_as` and the release's id map rewrite ids; an unknown id is dropped at read |
| Retrieval is slow | A late first sentence | Word-only search if the shared message-embedding wait expires (F3) |

## 8. Budgets [untested until the trace measures them]

| Step | p50 | p95 |
| --- | --- | --- |
| Query embedding (one LiteLLM call) | 250 ms | 700 ms |
| `find_nodes` over 2 to 3 graphs | 20 ms | 60 ms |
| `passages` | 40 ms | 120 ms |
| Whole `ground()` | 350 ms | 900 ms |

Cost: one embedding call per turn at 768 dimensions, a fraction of a cent per thousand turns.

## 9. Evals (bars in `06` §6.9)

| Mechanism | Eval | Bar |
| --- | --- | --- |
| Graph-first retrieval | I-405's 42 student-worded questions, grown to 100 by stream 2, split by programme | Skill recall@5 ≥ 92.9 and note recall@5 ≥ 88.1 (today's measured values; never fall) |
| Frontier fuse | The same questions asked with a frontier set (from a simulated student) against none | On frontier questions, skill MRR rises; on frontier-free ones it falls by no more than one question (2.4 points) |
| Regression on edges (DSY-08) | 300+ cases from `covers` edges: query a skill name or alias, gold the notes covering it; hybrid search only | Note recall@10 ≥ 0.9 [untested] |
| Fallback | 10 off-graph questions | All take `no_node` or `low_rank`, log the event, and say so |
| Memory by graph | 10 cases where the memory and the turn share a skill neighbourhood but no word, at ages 1, 14 and 60 days | 9 of 10 recalled at every age (R-239); 0 of 10 for an unrelated skill. `03f` §6.4 keeps one slot for the best graph match, so age doesn't block it |
| Isolation | A Founder student asks a CSE question | No `cs` row returned |
