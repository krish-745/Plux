# Prototype 1.1, Part 6: the model door, context, memory and the gold eval (from tech-3's work)

> Part of `docs/architecture/prototype-1-1-plan.md`. Written 16 Nov by tech-pm from tech-3's work on `wbs/3.1-kb-ingest` (f2e4c793). Read from the git ref only; nothing from 3.1 is checked out here. Parts 3–5 keep their step numbers. The lines this part changes in them are listed in section F.

## A. What tech-3 built, and where it lives

All of it is on `wbs/3.1-kb-ingest`. Most sits in `experiments/prototype-v1/`, a copy of the 2.4 prototype set up as its own repo root.

| What | Path on 3.1 | What it gives us |
| --- | --- | --- |
| Handoff | `ops/handoffs/2026-11-16-tech-3-prototype-door-memory-gold.md` | The summary and findings below |
| Model door | `experiments/prototype-v1/prototype/api/modeldoor/{door,store,fake}.py` | Every model call goes through LiteLLM. Model from an allowed list in settings; a fake model with `LLM_FAKE=1`; a cache; a daily cap; Retry-After retries; one log row per call (model, effort, time, tokens, reasoning tokens, cost); a Langfuse generation per call with no prompt text unless `FUNDA_TRACE_CONTENT=1`; never raises. Effort per request; thinking captured. Ported from stream 6's `professor/llm/door.py` (6.1-integration) |
| Conversation context | `.../prototype/api/context.py` | What the model sees each turn: the profile and memory index, a running summary, then recent turns up to `CHAT_RECENT_TOKENS` (3,000), never fewer than `CHAT_RECENT_MIN_TURNS` (4). Older turns fold into the summary past `CHAT_SUMMARY_TRIGGER` (6,000) with one cheap call. All three are meant to be tuned by evals |
| Student memory | `.../prototype/api/memory.py` | Typed memories (about, learning, goals, pointers), one fact each, with name, description and body. The model sees the index and reads bodies only when needed. Code refuses names, contacts, roll numbers, grades and anything already in the profile. The student sees, edits and deletes every memory |
| Gold eval for the Professor | `.../prototype/evals/gold_professor.py`, `README.md`; `test_gold_lookup.py` | Layer 1 is the lookup with no model call (free). Layer 2 is end to end, checked by code with no model judge. Clear outcome classes (below). Results go to JSON, with spans in Langfuse |
| Retrieval gold set | `evals/kb/gold/queries.jsonl` (v2, 50 rows, T005) | course_fact 8, topic 15, pyq_topic 10, rule 6, multi_page 5, summarise_module 5, rule_unanswerable 1. Each points to a document sha256 and page |
| Langfuse lab | `experiments/funda-lab-infra/STATUS.md` + compose | Langfuse 4.80 with Silo storage, identifiers scrubbed, on :3100. `prototype/link-langfuse.sh` wires a prototype to it |
| Retrieval baseline | `ops/insights/I003-kb-retrieval-baseline.md` | On 276 documents (13,211 chunks), full-text search beat dense: recall@5 0.92 vs 0.52; hybrid 0.88, and 0.96 at rank 10 |
| Embedding route (provisional) | `ops/decisions/D002-kb-ocr-and-embedding-route.md` (3.1's numbering) | MiniLM-L6-v2 (384 dimensions), local, behind LiteLLM; hybrid, never dense alone. Waiting on the tech lead |

Left out on purpose:
- `PROTOTYPE_FULL.md`, `PERSONALISATION_PIPELINE.md` and `full_pipeline_detailed.md` in tech-3's copy are byte-identical to 2.4's (checked), so they hold nothing new. `EXTERNAL_DATA_NEEDS.md` is the same 2.4-era copy.
- Stream 3's other branches: `wbs/3.2-site-scraper` (scraping benchmark notes) and `wbs/3.3-source-registry` (raw source notes) are about collecting data, not LLM use. Their `ops/tasks/T001-context-engineer-prd.md` is about splitting the product doc for coding agents, which is already done on main.
- The Professor design docs are stream 2's own (`ProfessorTurn_v1*.md` on `wbs/2.3-architecture-v1`) and stream 6's (`professor/README.md` on `wbs/6.1-integration`). They aren't tech-3's, but L1–L3's ports come from 6.1, so the tech lead's yes covers them.

## B. What tech-3 found (their handoff and evals README, baseline 16 Nov, GPT-6 Luna, effort medium)

These numbers were measured on tech-3's copy, which carries its own older cs-only `kg/`. **R0 re-runs layer 1 (free) on the 4.1 graphs**, and Part 6's checks are stated against that new baseline.

1. **The Professor made nothing up** on 50 gold rows: 0 answers with no notes behind them.
2. **It scored 0 hits.** 32 of 50 targets aren't in the prototype's notes at all.
3. **The lookup missed all 5 rows whose gold page it holds,** because `find_skill` needs the skill's name word for word in the question ("verilog how do i test my module" has none).
4. **There's no course-facts path,** though the data is right for 7 of 8 (alias → `kg_courses.credits`). It's the cheapest gain.
5. **There's no path to past questions or rules,** even where the documents exist.
6. **The model shares a readable thinking summary on only about half** of medium and high calls; the rest are encrypted.
7. **The lab's Langfuse runs in events-only mode:** scores can be written but not listed through the API, and dataset-run items are off.
8. **2.4's image lacked `tenacity`, and so does ours.** Checked here on 16 Nov: our `llm.py` and `requirements.lock` are byte-identical to 2.4's. In the running `funda-p1-api` container, a LiteLLM call with retries to a closed local port fails with "tenacity import failed", because LiteLLM imports it only at call time. **Every real model call in prototype 1.1 fails today.** R0 takes tech-3's one-line fix (`tenacity==9.2.1` in `prototype/api/requirements.lock`) and checks with one call to a closed port (expect a refused connection, not an import error). `LLM_FAKE=1` doesn't catch this, so the check uses the real client.

## C. Where our prototype stands against it (blob comparison, 16 Nov)

| File | tech-3's copy vs 2.4 | This branch vs 2.4 | Port |
| --- | --- | --- | --- |
| `llm.py`, `professor.py`, `kg_read.py`, `requirements.lock` | changed | unchanged | clean take |
| `db.py`, `main.py`, `config.py` | changed | changed (onboarding, Postgres students) | hand merge |
| `views.py` | unchanged | changed | keep ours |

- Our `llm.py` already has a timeout, token cap, effort and Retry-After retries, but **no cache, daily cap, call log, cost, fake model or thinking**.
- Our `p1_memory` is one untyped `fact` per row with a `source`. tech-3's typed memory changes that table, so the A9 reset hashes are re-recorded once.
- Our Professor replies carry **no `sources`**. tech-3's carry document sha256 and pages.

## D. What we take into prototype 1.1

| # | Step | Detail | Owner and permission |
| --- | --- | --- | --- |
| L1 | **Model door** | Take `modeldoor/` and the thin `llm.py` shim (clean take). **Check first** that the door accepts a model per run (the dropdown depends on it); if it reads the model only from settings at start, add a per-call override. Then: | Upstream is stream 6's. **Ask the tech lead first** whether the prototype takes tech-3's port or waits for 6.1 |
| | | - Part 5's model dropdown reads the door's allowed list | |
| | | - every eval run reports cost, cached and fake calls, and **fallback count** | |
| | | - suites run with `LLM_FAKE=1` by default; real-model runs are opt-in | |
| | | - `LLM_DAILY_CAP` and `LLM_MAX_CALLS` would quietly turn a long cohort run into template fallbacks. A suite fails if fallbacks exceed 0 on a real-model run, unless it's marked "cap expected" | |
| L2 | **Context** | Take `context.py` (also a stream 6 port: the same tech-lead yes as L1). **Add a fourth budget for retrieved passages** (`CHAT_PASSAGE_TOKENS`, proposed 2,000), so RAG (R7) never pushes out the summary or recent turns. The four token settings join Part 4's parameter registry as fixed numbers tuned by E6 | stream 2, after L1 |
| L3 | **Typed memory** | Take `memory.py` (a stream 6 port: the same tech-lead yes as L1) and the You-page editor. Migrate `p1_memory` (old rows become type `about`, source kept). Re-record the A9 hashes | stream 2 |
| L4 | **Thinking fold** | Port behind a flag, off for students by default. It always shows in the admin student page (Part 5 C), with "summary not shared" for the roughly 50% of encrypted calls | **Product lead decides** whether students see it |
| L5 | **Gold eval** | Bring `gold_professor.py` and its tests in as an eval suite (`professor-gold`) next to E4 and E6, with tech-3's outcome classes. **The gold file** is copied read-only from `wbs/3.1-kb-ingest` at 3aa801c1 to `evals/kb/gold/queries.jsonl` (stream 2's `evals/*` path, credited to tech-3), after `scripts/anonymity-check.sh` passes on it. 4.1 scrubbed course codes, so first check that the rows' codes (for example `CS2204`) still resolve through the alias map. Rows that don't resolve get listed for tech-3, not edited. Gates: **`fail` and `fail_answered_off_file` must be 0**; `pass_declined` counts as safe; hits are tracked, with no gate until coverage grows | stream 2. The gold rows stay tech-3's and are read only |
| L6 | **Course-facts intent** | Course question → alias → `kg_courses` (credits, semester, type) with the course as its `Source` (R4). 7 gold rows | stream 2 (`prototype/api`) |
| L7 | **Lookup that doesn't need the exact name** | Full-text search over skill names and aliases (the column S6 plans), ranked, replacing `find_skill`'s substring match. No vectors needed. **Two settings tech-1 left open are settled here, with the free layer-1 run, before the full-text column's config is fixed in a migration:** the text config, `english` (merges word forms) vs `simple` (keeps code terms exact), and the query style, every word required vs **match any word** (ranked by how many match). "verilog how do i test my module" is the match-any case. Same tie rule as R7: the simpler choice stays unless the other wins by more than one row | stream 2, in R3 |
| L8 | **Past-question path** | "Questions from past papers on X" → `questions_for` (R3) with exam and year sources | stream 2, in R3/R4 |
| L9 | **Rules path** | Needs the rules documents in the graph. A task for tech-1, since they aren't in `kg_*` today | tech-1 |

**Order with Part 3:** R0 first (repair and baseline), then L1 (the door replaces `llm.py`), then R3 and L7 together (both rewrite `kg_read.py`'s skill lookup: take tech-3's `kg_read.py` and `professor.py` changes first, then apply R3 on top), then L6, L8 and R4.

Changes taken from tech-3's copy are ported into `prototype/`, not merged from 3.1. That branch also holds `kb/` and `kg/` versions older than 4.1's, which must not come with them.

## E. Langfuse, corrected

- **The default comparison view is the console's own run tables** (Part 5 B and E), read from the JSON results. Langfuse holds **traces**, with each item's outcome written on its span, as tech-3 did.
- Dataset runs and listed scores come back only if the lab leaves events-only mode. **That is tech-3's call** (they run the lab). Part 5 E's dataset table stays as the target layout, not the default.
- **The already-built `python -m evals.onboarding --upload` writes dataset runs,** which are off in events-only mode. R0 tests it once. If the dataset run doesn't appear, the uploader switches to outcomes on spans, as tech-3's gold eval does.
- **Prompt and reply text in traces:** the door sends none unless `FUNDA_TRACE_CONTENT=1`. To inspect LLM calls in Langfuse, as the lead asked, eval runs on synthetic students set it to 1. App sessions and real students never do.
- W5's "local Langfuse for anyone off the tailnet" points at `experiments/funda-lab-infra` (on 3.1), not a new compose file.
- Annotation queue: tech-3's next step pushes the 15 declined or misrouted gold rows into a `professor-eval` queue for human labels. The console links to it and doesn't copy it.

## F. Lines this part changes in Parts 3–5

| Where | Was | Now |
| --- | --- | --- |
| Part 3 R7, gold set | merge T018's set with S5's rows into one file | Use tech-3's `evals/kb/gold/queries.jsonl` **unchanged, read only**. S5's new rows go in a separate stream 2 file (`kb/src/kb/eval/retrieval_gold_extra.jsonl`). Re-count on the 4.1 graphs in R0 how many of the 50 targets are reachable. E5 and E6 report **reachable** and **`not_in_kb`** separately |
| Part 3 R7, sweep | `-large` sizes plus `-small` | Add two rows: **keyword-only** (I003: full text led on this corpus) and **MiniLM-L6-v2 local behind LiteLLM** (3.1's D002). The model choice is **the tech lead's**, between tech-1's OpenAI route and tech-3's local route. I003 ran on tables tech-1 has since dropped, so it's a reason to test, not a baseline |
| Part 3 R3 | carries `find_skill` over | L7 replaces it with full-text search over skill names and aliases |
| Part 3 R4, `Source` shape | no document id | add `doc_sha` (hidden in the UI; never `title` or `dev_path`), so tech-3's reply sources and ours are one shape |
| Part 3 E6 | LLM judge for grounding | tech-3's code checks first (outcome classes). The LLM judge only reads text quality on rows that already pass |
| Part 5 E | Langfuse datasets are the comparison view | Console run tables are the view; Langfuse holds traces (section E above) |
| Part 5 P1 #8 | dropdown from the LiteLLM config | the door's allowed list |
| Part 4 P2 | — | adds the four context token budgets (fixed, eval-tuned) |

## G. In the one ordered list (Part 5)

Two items go **above** the cut line because they're cheap and lift the gold numbers without vectors. The rest go below.

| Step | Days | Where |
| --- | --- | --- |
| L1 door + L5 gold eval | 1 | above, after step 3 (the tonight panel), so the panel isn't delayed |
| L6 course facts + L7 name-free lookup + L8 past questions | 1 | above, inside step 4 (R1–R5) |
| L2 context + L3 typed memory | 1 | below |
| L4 thinking fold | 0.5 | below |

The new running total above the line is about 14.5 days against about 14 left. tech-pm picks what to drop, or moves the line.

## H. Check: Part 6 is done when

1. Every model call in the prototype goes through the door, and an eval run reports cost, cached, fake and fallback counts.
2. `professor-gold` runs in the suite with 0 `fail` and 0 `fail_answered_off_file`, and every course-fact row whose code resolves on the 4.1 graphs passes.
3. Every gold row whose page the 4.1 graphs hold (counted in R0's layer 1 re-run) is found by L7's lookup (`hit` or `hit@10`).
4. One real call through the door returns, with no `tenacity` error.
5. A Professor reply's sources render as chips (R5) with the same shape as tech-3's.
6. With no keys, `LLM_FAKE=1` runs the whole suite offline.
