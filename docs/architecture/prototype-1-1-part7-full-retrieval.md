# Prototype 1.1, Part 7: full retrieval is core, and what "done" means on a fresh clone

> Part of `docs/architecture/prototype-1-1-plan.md`. Written 16 Nov by tech-pm. **This replaces the "proposed cut line" in Part 5.** That line was tech-pm-session's own estimate, not a rule or a team decision. tech-pm has asked for a fully working prototype that follows tech-1's retrieval plan, so retrieval moves into the core.

> **17 Nov: tech-pm accepted Part 8's order** (`prototype-1-1-part8-review-and-revised-order.md`, section F). Each step's content and done-when lines below still hold. What changed: the order and slices follow Part 8; step 7 is split, so side-question answers ship on keyword search first (R7a) and the vector half (R7c) is built only if the sweep (R7b) beats keyword search by E5's bar; steps 4 and 10 are built once, in the last slice; step 11's simulator and S0–S2 sit just below the line.

## What changes

| Before (Parts 3 and 5) | Now |
| --- | --- |
| S0–S2 open: option (a) do them here, or (b) leave them to tech-1 | **Option (a), tech-pm's direction (16 Nov): build tech-1's plan in full here, with Postgres in Docker and recursive SQL.** tech-1 is told through a task, since it changes their files. Or tech-1 builds S0–S6 on their branch in parallel and we sync (see "Fitting the date") |
| R7 (embeddings, hybrid search, RAG) below the cut line | **Core.** 1.1 ships hybrid search and RAG, not keyword-only |
| R6 page citations "blocked" | Core, with a data dependency named below. The fallback (whole page range) applies only if the data doesn't arrive by the 29 Nov slice |
| One cut line | Two tiers: **core** (must ship in 1.1) and **after core** (ships if time allows, in the order listed) |

## Re-sync first: 4.1 moved again today

> Checked again 17 Nov: 4.1 is at e05d5a84. The only new commits are a merge of main (ops and handoff files). `kb/`, `kg/` and `pipeline/` are unchanged since 3f11a8f2, so the notes below still hold.

`wbs/4.1-knowledge-graphs` is now at 3f11a8f2, two commits past 00ae118:
- `778c4b0b` puts elective slots, L-T-P-C, the summer flag, each skill's home course and its source into Postgres, so the planner can read them. That covers most of R8's disk reads.
- `3f11a8f2` keeps shared questions' tagged weights in every graph.
- **4.1 now has `kb/migrations/009_slots_ltpc.sql`.** tech-1's retrieval plan calls its isolation migration `009_graph_isolation.sql`, so ours become `010_graph_isolation.sql` and `011_vectors.sql`.
- **`pipeline/` differs from 4.1 in 36 files.** `kg/load_pg.py` imports `pipeline/paths.py`, so a stale `pipeline/` can break the load. Sync `kb/`, `kg/` **and `pipeline/`** from 4.1 together, the same way as the 16 Nov sync (only tech-1's own files move).

## Core: what 1.1 must ship

| # | Step | From | Done when |
| --- | --- | --- | --- |
| 1 | **R0 repair and re-sync** | Part 3, plus the re-sync above | A fresh clone runs `docker compose up` once and all five graphs load in order (`common`, `cs`, `me`, `founder`, `design`). The `tenacity` fix is in. Per-graph counts and time per event are written down |
| 2 | **S0 remove AGE, S1 isolation, S2 one seed** | tech-1's plan, option (a) | `cd kb && uv run pytest` passes with nothing skipped. Postgres refuses `cs → founder`, `founder → common` and `me → cs` edges. One seed file loads an empty database in one go |
| 3 | Bring the harness over | Part 5 | `python -m evals` runs here |
| 4 | P1a test panel, tonight cut | Part 4 | As Part 4 |
| 5 | Model door and Professor gold eval | Part 6 L1, L5 | As Part 6 |
| 6 | **Kind A and sources: R1–R5, plus L6–L8** | Parts 3 and 6 | Recursive SQL for prerequisites, questions, materials and goal skills. Every question, note, plan item and reply carries a `source`, shown as a chip on the website |
| 7 | **R7 hybrid search and RAG** | tech-1's S5–S6, with the 16 Nov hybrid update | See "R7 on a fresh clone" below |
| 8 | **R6 page citations** | tech-1's S4 | See "Page citations" below |
| 9 | **R8 planner from Postgres** | Part 3, now lighter thanks to `778c4b0b` | The parity eval passes. An admin edit to a course in Adminer changes the next plan |
| 10 | Console shell, cohort grid, student journey | Part 5 B, C, F | As Part 5 |
| 11 | P0 behaviour capture and the behaviour simulator | Part 4 | As Part 4 |
| 12 | Test suites, regression check, Langfuse traces | Parts 5 E and 6 E | As Part 5 |

### R7 on a fresh clone (added done-when lines)

What the PS requires (`docs/PS.md`, section 5 and the deliverables):
- every embedding call goes through LiteLLM;
- `EMBEDDING_MODEL` is an environment variable, with the model we tested as the default in `.env.example` and named in the README;
- one `docker compose up` on linux/amd64, no GPU, images under 5 GB in total.

So R7 is done when:
- **The vectors ship in the repo** (`kg/seed/vectors.<model>.gz`, 2-byte numbers), so a judge's first start doesn't embed the whole corpus. **Check the size before committing:** about 15k vectors × 2 bytes is roughly 30 MB at 1,024 dimensions and 90 MB at 3,072. GitHub refuses files over 100 MB, so the sweep's chosen size must also fit that.
- **The only runtime embedding is the student's question,** made with the judge's own key through LiteLLM.
- **With no key, or a failed embedding call, search falls back to keyword only, and the stack still starts in one go.** The app says nothing breaks; the README says the vector half needs `EMBEDDING_MODEL` and a key.
- **The model is a setting.** It defaults to the one the sweep picks, and the choice between tech-1's OpenAI route and tech-3's local MiniLM route stays with the tech lead. A local model must fit inside the 5 GB image budget, which tech-3's D002 says is tight (Postgres alone is 3.2 GB).
- If a judge sets a different `EMBEDDING_MODEL`, the app embeds on first start, in batches, resumable, keyword-only until done (tech-1's S6).
- E5 and E6 pass their bars on the gold set (Part 3, with the 16 Nov hybrid update).

### Page citations (R6)

- **The note pieces aren't on 4.1 either** (0 `04_chunks` files on that branch; checked 16 Nov). They exist only in tech-1's local `work/` folder.
- **Task for tech-1, due by the 29 Nov build slice:** export each note's pieces (note id, order, pages, text) into the seed, as `kg_note_parts` rows.
- Once they arrive, the page is chosen by word match against the answer first, then the question (the 16 Nov update).
- If they don't arrive by 29 Nov, citations use the note's whole page range. That's honest but less precise, and it isn't a silent drop: the README says so.

### ME in 1.1

- **In core:** all ME data is in Postgres. Retrieval, sources and the Professor work for ME students, who see `me` plus `common`.
- **ME goals:** none exist, and adding them is the product lead's open decision (T015 in `ops/status.md`). We don't invent them. Until then an ME student picks Founder, Designer or no goal.
- **Planning ME students on the ME graph** needs C0 (one planner world per programme), which touches stream 5's `make_world`. It's first in "after core". Until it lands, the console marks ME plans as "planned on the CSE graph".

## After core, in this order (each with what it costs to leave out)

| # | Step | If it isn't in 1.1 |
| --- | --- | --- |
| A1 | C0 one world per programme | ME students' plans use CSE courses; marked in the console |
| A2 | P5 onboarding v2 | Onboarding stays v1, and E1 still misses its 20% bar |
| A3 | P2 parameter registry and P3 trigger bridges | Numbers don't adapt per student; those presets show red |
| A4 | Fast-forward modes beyond idle and preset, and the year view | Week and semester views only |
| A5 | P4 levels, strength bar and revision block | One proof bar; reviews run but aren't shown as a bar |
| A6 | Part 6 L2 context budgets, L3 typed memory, L4 thinking fold | The Professor keeps today's memory and context |
| A7 | Skill reranker (conditional, R7) | Only needed if E5 shows the right skill sitting in the top 20 but low |

Nothing here is dropped without tech-pm's yes, and the product lead's for anything they asked for.

## Fitting the date

The deadline is **6 Dec** (`ops/status.md`), about 14 working days from 17 Nov. The build slices are 17 Nov, 23 Nov, 29 Nov and 4 Dec.

| Core steps | Days (one person) |
| --- | --- |
| 1 R0 + re-sync | 1 |
| 2 S0–S2 | 1 |
| 3 Harness | 0.5 |
| 4 P1a panel | 1 |
| 5 Door + gold eval | 1 |
| 6 R1–R5 + L6–L8 | 4 |
| 7 R7 sweep, hybrid, RAG (gold labels included) | 3 |
| 8 R6 (once the data arrives) | 0.5 |
| 9 R8 | 1.5 |
| 10 Console shell, cohort, journey | 2.5 |
| 11 P0 + simulator | 2 |
| 12 Suites + Langfuse | 1 |
| **Total** | **about 19** |

That is about 5 days over for one person. The way to close it without cutting core:
- **tech-1 builds S0–S2 and the vector side of R7 (S5–S6) on their own branch, in parallel.** It's their plan, they own those files, and they are already iterating on it. We sync, as on 16 Nov. That saves about 4 days here and removes the cross-stream edits.
- **The console (step 10) starts with the cohort grid and student journey only.** The charts come in a second pass.

> **Reviewed 17 Nov (Part 8):** steps 1–6 add up to 8.5 days against the 6 days left before 23 Nov. Part 8, section F proposes another order of the same steps, with hybrid search gated on its own sweep and the student-facing changes moved up. tech-pm accepted it on 17 Nov, so the targets below are replaced by Part 8's slices A, B and C.

**Slice targets:**
- **23 Nov:** steps 1–6 (repair, isolation, panel, door, kind A and sources on the website).
- **29 Nov:** steps 7–9 (hybrid search, RAG, page citations, planner from Postgres).
- **4 Dec:** steps 10–12, then a fresh-clone run, the full suite and `/advisor`.

## Check: 1.1 is "fully functional" when

1. A fresh clone runs `docker compose up` once, on a machine with no prior volume, and everything starts within a few minutes with images under 5 GB.
2. All five graphs are in Postgres. Postgres itself refuses cross-graph edges, and the S3 leak tests pass.
3. No code reads `graph.json` or any copied graph file at runtime: grep finds no such read in `prototype/api`, and the parity eval passes.
4. A side question gets a RAG answer with chips citing exam, notes and page (or page range), and the gold eval shows 0 answers made up.
5. With no key: the app starts, kind A works, and search answers by keyword.
6. E1–E14 and `professor-gold` run from the console's **Run all**, with results saved and traces in Langfuse.
