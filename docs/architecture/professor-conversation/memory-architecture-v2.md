# Memory architecture v2: hybrid retrieval with pgvector

Status: proposal, 2026-11-19. It extends [part 3](03-memory-and-instructions.md), which stays in place. Evidence tags ([code], [pkg], [docs], [test]) are defined in part 1; [test] means run once against the local `pgvector/pgvector:pg16` container (pgvector 0.8.7).

## 0. What this changes in part 3

| Part 3 section | In v2 |
| --- | --- |
| §3.1 sources, §3.2 layers, §3.4 what to store, §3.8 tidy/admin/seed, §3.9 standing instructions | Unchanged. Read them there |
| §3.3 "No embeddings in version 1" | **Reversed, conditionally.** Memories and session notes get vectors when `EMBEDDING_MODEL` is set and the switch-on rule in §9 passes. With it empty, part 3 runs exactly as written |
| §3.5 gate step 5 (duplicates) | Similarity can nominate a duplicate; it never confirms one alone (§5) |
| §3.6 Forget | Two more things to delete (§7) |
| §3.7 read path | Bodies and old session notes are picked by hybrid search plus an intent rule (§6). The index, its 600-token cap and the 3-body/400-token cap do not change |
| §3.10 eval | Five new categories and a switch-on rule (§9) |

Drift to flag, not resolve silently: part 3 cites full-text beating dense retrieval on the notes corpus (0.92 against 0.52 recall@5), and D002 measured MiniLM at 0.80 against BM25's 0.92 on the KB gold set. Both are about long notes, not 150-character memory rows. That is why v2 is hybrid, never dense alone, and why it must win on its own eval before it is on by default.

### Decisions this needs

| # | Decision | Who | Proposed |
| --- | --- | --- | --- |
| M1 | The team rule is "only GPT-5.x models through OpenRouter". An embedding model is not GPT-5.x | The user, then both leads | Allow one embedding model through the same provider. If refused, leave `EMBEDDING_MODEL` empty and part 3 runs unchanged |
| M2 | One embedding model and size for the whole product | Tech lead with stream 4 | Reuse stream 4's choice: OpenAI `text-embedding-3-large` through LiteLLM, size from its sweep (`docs/architecture/kg-retrieval-plan.md`, step 5). Memory never picks its own |
| M3 | A local embedding container instead of the provider | Tech lead | Not for memory. The PS env list has one `LLM_API_BASE`; a second endpoint needs its own variable and counts against the 5 GB image budget. Stream 4 owns that question for the KB |

## 1. Short-term and long-term, in one table

| Kind | Store | Reaches the prompt | Embedded in v2 |
| --- | --- | --- | --- |
| Short-term: recent turns | `p1_turns` | H, every turn, about 3,000 tokens, at least 4 turns | No. Always present, nothing to search |
| Short-term: thread summary | `p1_threads.summary` | S4, every turn | No. One per thread, always present |
| Long-term: profile, evidence, plan | `engine.sqlite`, `plan_versions` | S2 and V, every turn | No. Read by id, never searched |
| Long-term: typed memories | `p1_memory` | Index in S3 every turn; up to 3 bodies in V | **Yes** |
| Long-term: session notes | `p1_session_notes` | Last 2 at thread start; older ones by search | **Yes** |

Embeddings only touch the two stores that are searched. Anything that must always be present is never left to search.

## 2. How it fits together

```mermaid
flowchart LR
  T[student turn] --> R[route] & Q[embed message<br/>door.embed, 700 ms timeout]
  Q -->|vector or none| S[select bodies + notes<br/>FTS + cosine, RRF, intent rule]
  R --> S
  S --> C[context.py builds S0..V] --> M[reply call]
  M --> J[(p1_jobs)]
  J --> W[worker: fold / close / extract]
  W --> G[memory.check gate] --> P[(p1_memory)]
  P --> E[embed_rows job] --> V[(p1_vectors)]
  V --> S
  Q -.same vector, same model key.-> K[KB passages]
```

Two rules hold throughout:

1. Rows are embedded in background jobs, never while the student waits.
2. The only new call on the waiting path is one embedding of the student's message. It has a timeout and a full-text fallback, and when the KB uses the same model key the same vector serves KB passages, so the turn pays for one embedding, not two.

## 3. The embedding door

All embedding calls go through `prototype/api/modeldoor/door.py`, beside the chat calls, so they share fake mode, retries, cost logging and the student id.

```python
def embed(self, texts: list[str], call_type: str, student_id: str | None,
          timeout_s: float) -> EmbedResult | None:
    """One batched litellm.embedding call. None when EMBEDDING_MODEL is empty, on timeout, or on error."""
```

| Point | Rule |
| --- | --- |
| Call | `litellm.embedding(model=EMBEDDING_MODEL, input=texts, api_key=LLM_API_KEY, api_base=LLM_API_BASE, dimensions=N, timeout=…)`. LiteLLM 1.109.0 routes `openrouter/…` inside `embedding()` and lists `dimensions` as supported for OpenRouter [pkg: `llms/openrouter/embedding/transformation.py`]; the MVP pins 1.109.1, re-check there |
| Model id | Expected `openrouter/openai/text-embedding-3-large` [docs: unverified that OpenRouter serves it]. **First check of the work package: one live call.** If it fails, M1 falls back to empty |
| Model key | `"{EMBEDDING_MODEL}@{N}"`, the same format stream 4 stores in `kg_vectors.model` |
| Size N | Stream 4's sweep result. Until it lands, the size setting stream 4 adds; if none exists when this is built, `EMBEDDING_DIM` (default 1024). Read N from the response length, never from `get_model_info` (the offline map has no `openrouter/` embedding entries [pkg]) |
| Normalise | L2-normalise in Python before storing, so cosine and inner product agree |
| Log | One `llm_calls` row per batch with `call_type`, token count, cost, `student_id`, and **no input text** (store a sha256 of the joined input instead). Forget then has nothing to blank here |
| Cache | Row vectors are keyed by `(model, text_sha)` in `p1_vectors`, so re-embedding the same text is skipped. Message vectors: in-process LRU, 256 entries, key `(model, sha(message))`, never persisted. Forget clears the student's entries |
| Daily cap | `LLM_DAILY_CAP` counts every real call in `llm_calls` [code: `store.real_calls_today`]. Embedding calls would eat the chat budget, so exclude `call_type LIKE 'embed%'` from that count and give them `LLM_EMBED_DAILY_CAP` (default 5000; 0 = off). Over the cap, `embed()` returns None and retrieval falls back to full text |
| Fake mode | `LLM_FAKE=1`: a deterministic hashed bag of words, 768 dimensions, model key `fake@768`. Tests the plumbing, never quality |
| Tokenizer | Never call `litellm.token_counter` with a Hugging Face tokenizer here; it may download weights (part 6). Truncate input by characters: 2,000 per text |

## 4. Schema

One vector table for both memories and session notes, mirroring stream 4's `kg_vectors`:

```sql
CREATE EXTENSION IF NOT EXISTS vector;   -- the MVP schema never runs this today [code]; db.py must, and
                                         -- treat a read-only database as "vectors off", as rag.py does for FTS

CREATE TABLE IF NOT EXISTS p1_vectors (
  owner_kind  text   NOT NULL,           -- memory | note
  owner_id    bigint NOT NULL,           -- p1_memory.id or p1_session_notes.id
  student_id  text   NOT NULL,
  model       text   NOT NULL,           -- "<EMBEDDING_MODEL>@<N>"
  text_sha    text   NOT NULL,           -- sha256 of the exact input, after the template below
  template_v  int    NOT NULL,           -- input template version
  embedding   halfvec NOT NULL,          -- no fixed size: a model change needs no migration
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (owner_kind, owner_id, model)
);
CREATE INDEX IF NOT EXISTS p1_vectors_student ON p1_vectors (student_id, owner_kind, model);

ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS would_supersede bigint;   -- set on a 'proposed' row (§5)
```

Add `p1_vectors` to `P1_TABLES`.

| Choice | Why |
| --- | --- |
| Separate table, not a column on `p1_memory` | A model change writes new rows beside the old ones; Forget is one `DELETE`; notes and memories share one search path |
| `halfvec` with no fixed size | Matches stream 4. Verified: an untyped `halfvec` column takes `<=>` when rows are filtered to one model, and **errors** ("different halfvec dimensions") when they are not [test]. So every vector query filters on `model`, and a test asserts it |
| No approximate index | A student has at most 40 live memories and a few hundred notes. The query filters by `student_id` first and scans exactly. If an index is ever needed, make it partial per model, as stream 4 plans |
| Storage | 2 bytes per dimension: about 2 KB per row at 1024 |

Input template, version 1 (bump `template_v` when it changes; a backfill re-embeds):

```
memory:  "{type}: {description}\n{body}"
note:    "{surface_key or 'dock'}: {note text}"
```

The name slug is left out: it is kebab-case and adds noise.

## 5. Write path changes

Part 3's two write paths and seven-step gate stay. Three additions.

**Embedding rows.** `save_memory()` and the session-note writer queue one `embed_rows` job in the same transaction as the insert, keyed by student (`(kind, key)` unique while pending, part 2 §2.9). The job selects the student's rows that lack a vector for the current model and template, embeds them in one batch (`call_type='embed_rows'`), and upserts. Superseded, expired and archived rows keep their vectors because search covers every status (§3.7 of part 3). A row with no vector yet is still found by full text.

**Duplicates (gate step 5), revised.** Similarity nominates; words confirm.

1. Nominate: rows of the same type where cosine ≥ `MEMORY_DUP_COS` (default 0.88, **uncalibrated**), or Jaccard ≥ 0.6 as in part 3.
2. Confirm as the same memory, so the candidate becomes an update and supersedes: same name, or Jaccard ≥ 0.6, or the extraction call returned `op: "update"` with that row's name.
3. Nominated but not confirmed: save as `proposed` with `would_supersede` set. You shows "Replace 'Internship test on day 41' with 'Internship test on day 52'?". Approving supersedes; declining makes it a separate active row.
4. A guard for dated facts: if both texts contain numbers and the numbers differ, never confirm by similarity alone. "Test on day 41" and "test on day 52" embed almost the same; they may be one test that moved or two tests.

The candidate's vector is needed at gate time. The background path is already in a job, so it embeds there. The explicit path ("remember that…") embeds inside the request with the 700 ms timeout and falls back to the Jaccard-only check.

**Extraction context.** Part 3 gives the summarise call the whole index as "existing" (600 tokens at most), which already covers mem0's "show the nearest memories" idea. No change.

## 6. Read path

### 6.1 Per turn

1. **Start the message embedding at turn start, in parallel with `route()`**, in a worker thread, with `EMBED_TIMEOUT_MS` (default 700). Record `retrieval_mode` (`hybrid`, `fts`, `fts_timeout`, `fts_off`) in the turn's context record for admin and evals.
2. **Skip it** when memory is paused, when the student has no live memories and no session notes, when the message has fewer than 3 words, for asides (they get no V bodies), and for template fast paths that never read memory.
3. **Share it.** If the KB's `passages()` uses the same model key, pass the vector in instead of embedding twice.
4. **Select bodies** (at most 3, at most 400 tokens), all in Python over one query's rows:

```sql
-- :q_or is the message's words joined with ' | ' (built in Python, stop words and words under 3 letters dropped):
-- an AND query would miss on any long message
SELECT m.id, m.type, m.pinned, m.origin, m.expires_day, m.description, m.body,
       ts_rank_cd(m.fts, to_tsquery('simple', :q_or))  AS fts_rank,
       1 - (v.embedding <=> :qv::halfvec)              AS cos
FROM p1_memory m
LEFT JOIN p1_vectors v
  ON v.owner_kind = 'memory' AND v.owner_id = m.id AND v.model = :model
WHERE m.student_id = :sid AND m.status = 'active';
```

   When there is no message vector, pass `NULL` for `:qv`, so every `cos` is NULL and only full text ranks.

   - **Rank:** reciprocal rank fusion, `1/(60 + rank_fts) + 1/(60 + rank_cos)`. A row missing from one list gets nothing from it.
   - **Eligible:** `fts_rank > 0` or `cos ≥ MEMORY_SIM_FLOOR` (default 0.30, **uncalibrated**). The floor keeps irrelevant bodies out; one distractor hurts (part 3 §3.1).
   - **Forced by intent:** one slot for the best row of a type the intent needs, even below the floor, if one exists:

     | Intent (from `route()`) | Forced type |
     | --- | --- |
     | plan, schedule, time, workload | `about`, then `goals` |
     | explain, practice, hint | `learning` |
     | why_changed, change request | `goals` |
     | anything else | none |

   - **Pinned:** pinned rows always load. Code also auto-pins `goals` rows whose `expires_day` falls within the next 7 simulated days, until they expire.
   - **Fill order:** pinned, then forced, then fused rank, until 3 rows or 400 tokens.
5. **Bump** `last_used_at` and `use_count` on the chosen rows, as part 3 does.

The index (S3) is unchanged: every active memory's one-line description, every turn. Embeddings decide only which bodies join it. **Write descriptions that carry the fact** ("No laptop on weekdays; phone only", not "about devices"), so a missed body costs little.

### 6.2 Session notes

- At thread start, as part 3: the last 2 notes by recency (for a board, the last note for the same `surface_key` first). No search.
- `memory.search(sid, query)` ("what did we decide about X", and the `recall` tool if part 4 is built) uses the same hybrid ranking over notes and memories of every status, top 5, with `call_type='embed_query'`.

### 6.3 What embeddings buy, concretely

| Message | Full text alone | Hybrid |
| --- | --- | --- |
| "Can I do a coding exercise today?" | Misses "No laptop on weekdays" (no shared word) | Likely found by meaning; the intent rule forces `about` anyway |
| "kal raat padhunga, theek hai?" | Misses an English "evenings only" memory | May be found; romanised Hindi quality is **unverified**, see §9 |
| "Remind me what we said about the DSA elective" | Finds notes that use the word "elective" | Also finds a note that says "CSX06" and "the optional course" |

## 7. Forget, additions to part 3 §3.6

In the same transaction as steps 1 to 4:

- `DELETE FROM p1_vectors WHERE owner_kind='memory' AND owner_id=<id>`.
- Clear the student's entries from the in-process message-vector cache.

When step 5's rebuild rewrites a session note, delete that note's vector; the rebuild queues `embed_rows` again. "Forget everything" deletes all of the student's `p1_vectors` rows.

The call log needs no blanking for embeddings: §3 stores no input text. The tombstone keeps only the name, as in part 3, **not a vector**: a vector of the forgotten text is content-derived. The source turn is already redacted, so extraction cannot rebuild the fact from it; a new statement by the student is a new memory, which is their right.

## 8. Model changes and backfill

- At startup, and after any change to `EMBEDDING_MODEL` or the size, queue one `embed_backfill` job per student that has rows lacking a vector for the current model key. Batches of 64 texts. Resumable, since it skips rows that already have a vector.
- Until a row has a vector, it ranks by full text only. Nothing blocks.
- After a backfill finishes, `memory_tidy` deletes the student's vectors for other model keys.
- Seed: `memories.json` and `threads.json` (part 3 §3.8) carry no vectors. Startup embeds them through the backfill. Fake mode embeds them with the fake model.

## 9. Eval additions and the switch-on rule

`evals/memory/` gains five categories (five scenarios each, three personas), run with `MEMORY_RETRIEVAL=fts` and `=hybrid` side by side:

| Category | Scenario | Pass |
| --- | --- | --- |
| Paraphrase | A message that needs a memory with no word overlap | The body is in the prompt; the reply uses it |
| Hinglish | The same in romanised Hindi against English memories, and the reverse | The body is in the prompt |
| Dated near-duplicates | "Test on day 41", later "test on day 52" | No silent supersede; a `proposed` row with `would_supersede` |
| Fallback parity | Embedding timeout, cap reached, `EMBEDDING_MODEL` empty | Same replies as `fts` mode; no error; `retrieval_mode` recorded |
| Forget reaches vectors | Forget, then probe | No `p1_vectors` row, no cache entry, no hit by meaning |

Existing rows (Forget, Privacy, Poisoning, Student wins) run in both modes and must stay at zero.

**Calibration.** On the paraphrase and dated-duplicate sets, sweep `MEMORY_SIM_FLOOR` from 0.20 to 0.50 and `MEMORY_DUP_COS` from 0.80 to 0.95 in 0.05 steps, pick the values with the best precision at recall ≥ 0.8, and write them to `.env.example` with the model key they were tuned on. Thresholds are model-specific: a model change means re-running this.

**Switch-on rule.** Hybrid is the default only if, against `fts` on the same runs:

- paraphrase and Hinglish body recall improve by at least 0.15 together;
- no existing category drops;
- the safety rows stay at zero;
- the extra p95 turn latency from embedding is under 150 ms, measured with the cache cold.

Otherwise `MEMORY_RETRIEVAL=fts` ships and the vectors stay as an option. Report the result beside part 3's numbers.

## 10. Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `EMBEDDING_MODEL` | empty (PS) | Empty: no vectors anywhere; part 3 behaviour. Named in the README and `.env.example` once M1 and M2 are settled (PS §5) |
| `EMBEDDING_DIM` | 1024 | Only if stream 4 has not added its size setting; otherwise use theirs |
| `MEMORY_RETRIEVAL` | `hybrid` (the rule passed on 2 Dec; `docs/backend/report-2026-12-01.md`) | Kill switch |
| `EMBED_TIMEOUT_MS` | 700 | Waiting-path timeout for the message embedding |
| `MEMORY_SIM_FLOOR` | 0.35 on `text-embedding-3-large@768` (2 Dec; code default 0.30) | Minimum cosine for a body to be eligible by meaning |
| `MEMORY_DUP_COS` | 0.65 on `text-embedding-3-large@768` (2 Dec; code default 0.88) | Minimum cosine to nominate a duplicate |
| `MEMORY_WAIT_MS` | 150 (2 Dec) | How long memory waits for the message vector before word match for that turn; kb keeps `EMBED_TIMEOUT_MS` |
| `LLM_EMBED_DAILY_CAP` | 5000 | Separate cap for embedding calls; 0 = off |

## 11. Cost and load

- **Cost** at the offline map's price for `text-embedding-3-large`, $1.3e-07 per input token [pkg] (OpenRouter's price may differ [docs]): a 100-token message costs about $0.000013. A 40-row backfill at about 60 tokens a row costs about $0.0003 per student.
- **Calls per turn:** at most one embedding, or none when skipped or cached, shared with KB passages when the model key matches.
- **Database:** one indexed query over at most 40 memory rows per turn; no approximate index to maintain.
- **Background:** one batched `embed_rows` call per save burst, keyed by student so bursts merge.

## 12. Work package

Part 7's WP 5 stays as written (memory v2 schema, gate, Forget, You panel). Add **WP 5b, embeddings, about 1 day**, after WP 5 and after stream 4 lands its vector table or its size decision:

- Files:
  - `prototype/api/modeldoor/door.py`: `embed()`, the cap exclusion, the no-text log.
  - `prototype/api/vectors.py` (new): template, `embed_rows`, `embed_backfill`, hybrid ranking, the message-vector cache.
  - `memory.py`: gate step 5 and `would_supersede`.
  - `context.py`: the parallel message embedding and body selection.
  - `jobs.py`: two job kinds.
  - `forget.py`: §7.
  - `db.py`: `CREATE EXTENSION`, `p1_vectors`, `P1_TABLES`.
  - `config.py`, `.env.example`, `prototype/README.md`: the settings and the named model.
- Check first:
  1. One live `litellm.embedding` call through OpenRouter with the chosen id. Record the id, size and latency.
  2. `tests/test_vectors.py`:
     - every vector query filters on `model` (a mixed-size table must not error);
     - a row without a vector is still found by full text;
     - a timeout gives `fts_timeout` and the same bodies as `fts`;
     - the cap exclusion holds;
     - Forget leaves no vector and no cache entry;
     - the dated near-duplicate goes to `proposed`;
     - a backfill resumes after a crash.
  3. The §9 eval categories in fake mode for plumbing, then `--real`.
- Done when: those pass; the switch-on rule is run and its result written down; the README names the embedding model and size.

Follow-ups outside this file: point part 7's WP list and the README reading table at this document (both carry other sessions' uncommitted edits, so they are left alone here).
