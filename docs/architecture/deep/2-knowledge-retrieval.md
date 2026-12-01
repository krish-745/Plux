# Architecture deep v1, part 2: knowledge lifecycle and retrieval (§4–§5)

Part of [architecture_deep_v1.md](../architecture_deep_v1.md). Stream 4 (graph and retrieval) owns most of what this file describes (`ops/streams.yaml`). Anything here that changes stream 4's paths is a proposal to stream 4, not an edit.

## 4. Knowledge lifecycle and graph ownership

### 4.1 Reuse the offline pipeline; build the runtime handoff

```mermaid
flowchart LR
    RAW["Institute PDFs / papers / slides"] --> INV["Exists: inventory + OCR + QC"]
    INV --> CLEAN["Exists: anonymise + clean + chunk"]
    CLEAN --> TAG["Exists: group/tag + link + definitions"]
    TAG --> CHECK["Exists: checks + human review"]
    CHECK --> JSON["Reviewed kg/**/*.json (git baseline)"]
    JSON --> BUILD["kg/build.py --validate / --load<br/>TO BUILD: versioned load (T006)"]
    BUILD --> CAT["Catalogue / KB tables"]
    BUILD --> RELKG["TO BUILD: kg nodes / edges / notes / questions rows"]
    RELKG --> PROJ["TO BUILD: SQL traversal functions<br/>(recursive SQL, I-403)"]
    CAT --> IDX["Exists: FTS + MiniLM + RRF"]
    RELKG --> IDX
    IDX --> WIN["TO BUILD: windowed note vectors (§5.3)"]
    WIN --> PIL["PILOT: rerank / RAPTOR"]
    PROJ --> QUERY["Knowledge repository"]
    WIN --> QUERY
    PIL --> QUERY
    QUERY --> APP["FastAPI: engine / Board / Plan / diagnostics"]
    CLEAN -.->|"privacy or structure failure"| REVIEW["needs_human queue"]
    CHECK -.->|"broken ref / proposed item"| REVIEW
```

**Never run the OCR/LLM ingestion chain at startup.** Ship reviewed seed artifacts and indexes. At runtime the system only validates, loads, migrates and serves. **Exam-paper OCR is in drift:** D002 kept exam papers local; D006 (`wbs/5.1-research`) said no exam papers go to outside services; a second "D007" on `wbs/3.1-kb-ingest` reverts D006 and sends every scanned page, exam papers included, to Datalab. `CLAUDE.md` says never to send an exam paper to an outside service. This doc proposes the draft's line: **stop unredacted off-site exam-paper processing until the tech lead confirms in writing**, and use local or redacted OCR meanwhile (T004, OQ-12). Content not cleared for redistribution is never bundled as raw text or PDFs.

### 4.2 One relational graph, no second copy (I-403)

T006 owns the table design. The rows below are the draft's proposal for T006 to accept or change.

| Structure | Fields | Owner |
|---|---|---|
| `kg_nodes` | `id`, `node_type`, `canonical_id`, `parent_id?`, `title`, `definition`, `branch`, `source_version`, `status` | Curated KG |
| `kg_edges` | `id`, `from_id`, `to_id`, `edge_type`, `weight`, `layer`, `status`, `method`, `source_ref`, `version` | Curated KG |
| `kg_questions`, `kg_stems` | Format, stem, marks, provenance, answer + rubric (restricted) | Assessment content |
| `kg_notes` + note↔chunk link | Parent note, role, pages; links to `chunks` and **note windows (§5.3)** | Teaching content |
| `kg_versions` | Content hash, checksum, active flag | Loader / worker |
| `documents`, `document_pages`, `chunks` | Provenance and the retrieval index (`001`, `003`) | Exists |
| `raptor_*` | Derived summary tree, only if the pilot passes (`plan_kbv1` names `006_raptor.sql`) | Derived index |

**Load contract:**

```text
Reviewed JSON + approved admin overlay
  → validate refs, stable IDs, trust gates
  → load kg_nodes / kg_edges rows under a new version
  → compare counts / edges / checksum
  → atomically promote the active version
  → SQL traversal functions read only the active version
```

With recursive SQL (I-403) the tables are the graph: no AGE copy to rebuild after a load, and no drift after admin edits. Callers in streams 5 and 6 use the SQL functions and never see the query language. If the tech lead keeps AGE instead (OQ-1), a versioned AGE projection goes back in after the load step (AGE graph names need ≥ 3 chars). The loader is idempotent on the content hash. Admin overlays are versioned separately, and a reset restores the seed on purpose.

**Edge direction** (matches `kg/SCHEMA.md`): `Skill → PART_OF → Topic → PART_OF → Course`. `Skill A requires B` means A depends on B. `requires` joins leaf skills only, and the target must be taught in the same or an earlier semester.

```mermaid
flowchart LR
    P["Programme"] -->|"INCLUDES"| C["Course"]
    T["Topic / module"] -->|"PART_OF"| C
    S1["Leaf skill: tree traversal"] -->|"PART_OF"| T
    S2["Leaf skill: recursion"] -->|"PART_OF"| T
    S1 -->|"REQUIRES"| S2
    Q["Question / sub-part"] -->|"TESTS w"| S1
    N["Reviewed note"] -->|"COVERS w"| S1
    Q -->|"FROM_SOURCE page"| DOC["Document + page"]
    N -->|"FROM_SOURCE page"| DOC
    RAP["RAPTOR summary (derived)"] -.->|"SUMMARISES"| N
```

Only edges with an allowed trust status can enforce planning constraints. A `proposed` or `inferred` edge can support a suggestion; it can never bar enrolment or declare mastery.

### 4.3 Trust and content rules (from `kb/cse_kbv1.md`, `kg/SCHEMA.md`, D004)

- Every edge carries `layer`, `status`, `method`, source/page/quote and `version` (D004 option C). Link status (`proposed / reviewed / verified / contested / rejected`) and content publication (`approved`) are **separate fields**, or a documented mapping (OQ-6).
- `tests`: leaf skills, weights sum to 1 (`kg/SCHEMA.md`). The draft's extra rule (1–3 links, exactly one primary) is a proposal for stream 4.
- `covers`: leaf skills, weights sum to at most 1; teaching role `introduces / explains / example / practice` is a `cse_kbv1` proposal.
- A `derived` question needs `derived_from` (a note) and a human-approved key before it can award strong evidence. An LLM-written answer (`answer_source: llm`) that no one has reviewed never counts as verified.
- Sources keep their sha256 and a neutral label. Original filenames, names and roll numbers never ship.
- Note ids are stable across re-chunking (`n_<course>_<sha6>_<hash8>`). `duplicate_of` keeps duplicates out of `skill_to_notes`.
- Fix the **22 missing `tests` links** and check identical IDs across branches (cse, aids, common) before promoting to the DB. The handoff reports **4,348 shared IDs**; deduplicate them only where the canonical content matches. (Both are handoff figures, not re-verified here.)

### 4.4 Notes vs chunks vs windows

One stable **note id** identifies the parent teaching unit (150–600 words, `pipeline/chunk.py` `MAX_WORDS = 600`). Search units hang off it:

- **page chunks** in `chunks` (from `kb` `split()`: ~1,500 chars, hard cap 2,400);
- **note windows** (§5.3): overlapping ~150-word slices, one vector each, pointing back to the note id.

Text is stored once, on the note or page. Windows store offsets and a vector, not a second copy. Answer keys are never embedded.

## 5. Retrieval

### 5.1 Pipeline

```mermaid
flowchart LR
    ASK["Question / lesson skill / /btw"] --> INT["Intent + current course / skill"]
    INT --> G["Graph: skill + prereqs + allowed note ids"]
    INT --> FTS["Postgres FTS (+ aliases)"]
    INT --> DENSE["pgvector over note windows + chunks"]
    DENSE --> COL["Collapse to parent id<br/>(best window wins)"]
    INT --> RAP["PILOT: RAPTOR for broad queries"]
    FTS --> RRF["RRF fusion on parent ids"]
    COL --> RRF
    RAP -.-> RRF
    RRF --> RR["PILOT: CPU cross-encoder rerank (top 30 → 8)"]
    RR --> FILTER["Trust / course / permission filter"]
    G --> FILTER
    FILTER --> CITE["Cited context + pages + 2–3 practice items"]
```

| Query | Primary path | LLM? |
|---|---|---|
| "Prerequisite of CS2101?" | Official catalogue SQL; graph for the skill path | Wording only |
| "Explain binary search trees" | Graph skill id → FTS + dense → reviewed note → page | Grounded lesson |
| "Show me a PYQ on recursion" | `TESTS` → reviewed questions, minus ones already answered | Optional wrapper |
| "What should I study today?" | `next_step` (D009 fixed rule) | **Not on the critical path** |
| "Why did my plan change?" | Change record + event + `check` output | Reason sentence (EXP P3) |
| "What does this module cover?" | Graph topics; RAPTOR if the pilot passes; cite leaves | Yes, citing originals |

Retrieved text is data, never instructions (PROF-10). Answers keep verified official rules apart from curated or inferred skill descriptions.

### 5.2 Embedding contract

- Model: `all-MiniLM-L6-v2`, 384 dimensions, Apache-2.0 (D002, `ops/decisions/D002-kb-ocr-and-embedding-route.md` on `wbs/3.1-kb-ingest`, not yet on main; provisional, tech lead to confirm the serving path). On the seeded gold queries D002 measured MiniLM recall@5 0.80 against BM25's 0.92, so retrieval stays hybrid and is never dense alone. Column `vector(384)`.
- Per vector, store `embed_model`, `input_template_version` (header format) and `content_hash`. Re-embed when any of them changes.
- **Route: through LiteLLM (PS §5).** Today `retrieval.py` calls `fastembed` in-process, which breaks the rule, and its first run downloads weights from the internet. Fix: serve MiniLM from a CPU embedding container that LiteLLM calls as an OpenAI-compatible endpoint, with weights baked into the image and its size counted in the 5 GB. **Record that server's truncation setting**: some servers truncate silently, others reject long inputs. If `EMBEDDING_MODEL` is unset, serve FTS + graph only. Never switch models silently.
- A local reranker is a separate model: size it, license it, and count it in the budget.

### 5.3 The embedding window limit: windowed note vectors (new in v1)

**Raised by a teammate on 12 Nov:** MiniLM reads only the start of a long input, so the second half of a long note never reaches its vector.

**What is known.**
- The model card says: "By default, input text longer than 256 word pieces is truncated" (`sentence_bert_config.json`: `max_seq_length: 256`). It also says training "was limited to 128 tokens" (https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2, checked 12 Nov). 256 pieces is roughly 180–200 words of English prose, and fewer for code, maths or noisy OCR, which split into more pieces. That is the sentence-transformers default. **Our embedder's cap is not yet confirmed** (see below).
- **Notes:** up to 600 words (`pipeline/chunk.py`). If our embedder applies the default cap, anything past about 200 words is invisible to dense search.
- **The baseline page chunks would be affected too.** `split()` targets 1,500 chars (about 250 words) with a hard cap of 2,400, and `embed_missing` cuts input at `t[:2000]` (about 330 words). Those chunks are already at or past the limit before any header is added.
- A context header (`course · module · skills · kind`, proposed in `cse_kbv1`) uses up part of the same 256-piece budget.

**What is not known.**
- **How many notes are over the limit is unmeasured.** Note text lives in `work/04_chunks/` (not in git). The 1,248 note records only carry page lists: 72% span two or more pages, but slides can hold 30 words a page, so this says nothing reliable about words. Measure it with word pieces, not words (see the checks below).
- **The effective cap of our embedder.** `retrieval.py` uses fastembed, not sentence-transformers, and fastembed's tokenizer limit may differ from 256 (it could be 512, which is the model's position limit, but quality past 128 is untested). A LiteLLM-served model has its own limit. Check 1 below settles it. Until then, treat the problem as likely, not proven.

**Decision (proposed, stream 4 to accept, once check 1 confirms a cap).** Promote "multiple vectors per note" from the `cse_kbv1` cost ladder to a **baseline correctness fix**, not an eval-gated pilot. A pilot asks whether something is better. Here part of the corpus is not searchable at all.

- Cut each note (and each page chunk over the cap) into windows of about **150 words with about 30 words of overlap** (stride 120). A note that already fits gets one window, so short notes don't change.
- Prepend the context header to each window. Size windows by **word pieces measured with the model's tokenizer** (header + window ≤ ~230 pieces), not by word count.
- Store windows as child rows: `note_windows(id, parent_kind, parent_id, idx, start_word, end_word, embedding vector(384), embed_model, input_template_version, content_hash)` or the equivalent child rows in `chunks`. This is `cse_kbv1`'s parent–child design with children cut mechanically, so no new chunker is needed.
- **Invariant:** before RRF, dense hits **collapse to the parent id with the best window's score**. Otherwise fusion mixes window ids with chunk ids, and a long note with many windows floods the top-k. FTS stays on the full parent text. The student sees the whole note; the citation can highlight the matched window.
- **Cost:** about 1,248 notes × ~3 windows gives a few thousand extra vectors (an estimate until the word-piece count is in). I-401 built HNSW over 5,000 `halfvec(384)` in 1.2 s. Index time goes up by the same factor; query time barely moves.

**Sharper option and its cost.** A longer-context embedder (a BGE/E5/GTE-class model, `plan_kbv1` §8.1 #3) has 512 pieces, which still truncates a 600-word maths note. It also means re-embedding everything, revisiting D002 and spending image budget. Keep it as the existing later experiment on the gold set. Windows are needed either way.

**Checks (write these first).**
1. *Truncation test:* embed a ~600-word text twice, changing only the last 200 words. Identical vectors prove a cap. Run it against the embedder actually in use (fastembed today, the LiteLLM endpoint later).
2. *Size count:* a script over `work/04_chunks/*.json` and `chunks.text` that counts word pieces (with the model's tokenizer) per note and per chunk. It reports the share over 256 and over 230-with-header, plus the number of windows needed.
3. *Retrieval eval:* add gold queries whose answer sits only after the first ~200 words of a note to `kb/src/kb/eval` (stream 2). Compare recall@5 for single-vector vs windowed. Pass: those queries are found, and the existing 40-query set doesn't drop.

### 5.4 Pilots (keep only if they clear their bar on the 40-query gold set in `kb/cse_kbv1.md`)

| Pilot | Bar to keep |
|---|---|
| Context headers | Dense recall@5 rises (baseline I003: 0.52) |
| CPU cross-encoder rerank, top 30 → 8 | MRR +0.05 or more at an acceptable p95; fits the image budget, no network |
| RAPTOR per course (CS2101, CS1201) | Broad-query recall +0.10 or more; summaries are never cited as sources |
| Stronger embedder | Beats MiniLM on the gold set |

These are bars set in advance, not results. If a pilot fails, V1 keeps the baseline (now including windows), and the core learning loop does not depend on any pilot.
