# Funda: product V1 system architecture (deep, v1)

> **Status:** proposed, 12 Nov 2026. The tech lead signs off (architecture, backend, models, data). Scope trade-offs go to both leads.
> **Sources:** `docs/PS.md`, `docs/product.md` (+ `docs/product/`), decisions D003, D004, D005, D009, D011, insights I-401 and I-403 (on `wbs/4.1-skill-graph`), tasks T004–T010, `kb/plan_kbv1.md` and `kb/cse_kbv1.md` (on `wbs/3.1-kb-ingest`), `kg/SCHEMA.md` and code on `wbs/4.1-skill-graph`.
> **Rule:** where this doc and a dated decision disagree, the decision wins. The drift is listed below so nothing gets resolved silently.
> **Versions:** "Funda V1" is the product release. Plan versions 1 → 2 → 3 are snapshots of one student's plan **inside** V1.

New to the system? Start with [architecture_overview_v1.md](architecture_overview_v1.md) (box diagrams).

## Parts

| Part | Sections | What's in it |
|---|---|---|
| [1. Stack, scope, status](deep/1-stack-scope-status.md) | §0–§3 | Stack table, PS constraints (5 GB, egress), what exists on which branch, the end-to-end diagram |
| [2. Knowledge and retrieval](deep/2-knowledge-retrieval.md) | §4–§5 | KG lifecycle, load contract, trust rules, notes/chunks/windows, retrieval, **embedding window fix (§5.3)**, pilots |
| [3. Student model, planning, tutor, adaptation](deep/3-learning-planning-adaptation.md) | §6–§9 | Evidence and mastery, `plan`/`check`/`next_step`, the Professor turn and Board, events and change cards |
| [4. Contracts, ops, build order](deep/4-contracts-ops-build.md) | §10–§18 | API map, schema alignment, code layout, gates, deployment, D009 slices, open items OQ-1–13, research, summary |

## What changed from the draft (v0 → v1)

The draft was written outside the repo from a handoff and two attachments. v1 checks it against the repo.

| # | Draft said | Repo says | v1 does |
|---|---|---|---|
| 1 | 5 GB "open interpretation"; budget the DB image too | I-401 records the organisers' **written** answer: all images count, the data volume doesn't. D003 is stale | States the rule, cites I-401, flags D003 (OQ-2) |
| 2 | AGE "locked (D005)" | I-401: recursive SQL is correct and ~30× faster at our size; the slim image ships AGE 1.6.0-rc. I-403 (stream 4 owner, 12 Nov): use recursive SQL, drop AGE | Recursive SQL on plain tables, per I-403. D005 still names AGE until the tech lead agrees (OQ-1) |
| 3 | Postgres image unspecified | Current 3.22 GB; slim `pgvector:pg16` + `postgresql-16-age` 626 MB passes all checks | Slim image, pinned by digest, without the AGE package (I-403) |
| 4 | Open items numbered D006–D018 | D007, D008, D009, D011 already exist | Renumbered OQ-1–13 |
| 5 | `backend/app/domains/*`, own interface names, 12 uppercase events | D009 fixes the `app/` and `kb/` roots, engine function names, three shared records (Evidence, Change, Fact) and 11 snake_case events | Defers to D009; draft names mapped (part 4 §12, part 3 §9) |
| 6 | `halfvec(384)` | `003_retrieval.sql` uses `vector(384)`; `halfvec` appears only in the I-401 spike | `vector(384)` |
| 7 | Embeddings via LiteLLM | `retrieval.py` uses `fastembed` in-process, and its first run downloads weights | Flagged as a PS §5 gap with a fix (OQ-3) |
| 8 | Retrieval is "Stream 3" | `retrieval.py` is stream 4 (`ops/streams.yaml`) | Fixed |
| 9 | "Exists" with no location | None of `kb/`, `kg/`, `pipeline/`, `frontend/` is on main | Branch named for each item |
| 10 | Create `kg/SCHEMA.md` | It exists on `wbs/4.1-skill-graph` | Use it as the loader contract |
| 11 | Tailwind, shadcn, React Flow, TanStack | Not in `frontend/package.json`; D005 names Cytoscape.js / vis-network | Marked as proposals (OQ-9) |
| 12 | Next.js "16" | 16.4.3 / React 19.3.1; D011 (standalone, `@fontsource`, telemetry off) | Pinned, D011 cited |
| 13 | `Adobe.pdf`, "attached" files, `plan_kbv1.md` missing | `docs/PS.md`; both KB plans are in the repo | Repo paths; §17 corrected |
| 14 | Surfaces `/today`, `/map` | `surfaces.md`: Desk, Plan, Board, You, Professor and dock, Admin; Fork in `explore-converge.md` | Product names; routes marked as placeholders |
| 15 | Mastery states, CP-SAT, ranker presented as decided | D009 EXP slots (R1, A1–A6, M1, P1–P3) are settled by T010 on 17 Nov; `next_step` is a fixed rule | Defaults named; T010 decides |
| 16 | Every discretionary change is a proposal | HOME-02: applied changes show Undo, proposed ones show Approve / Not this; autonomy tiers (D009) | Aligned |
| 17 | Parent/child chunking is an eval-gated pilot | Notes run up to 600 words and page chunks ~250–400 words, but MiniLM reads ~256 word pieces | **Windowed vectors become a baseline fix** (part 2 §5.3, OQ-4) |
| 18 | Build order as 11 undated steps | D009 §7: four dated slices (17 Nov – 4 Dec) | Slices are the plan; the 11 steps are kept, with owners, as a mapping (part 4 §15) |
| 19 | D002 cited as a default | D002 exists only on `wbs/3.1-kb-ingest` (provisional): MiniLM recall@5 0.80 vs BM25 0.92, so retrieval is always hybrid | Cited; merge to main (OQ-8) |
| 20 | "Stop unredacted external exam-paper OCR" | D002/D006 keep exam papers local; the branch D007 sends them to Datalab and reuses the number D007; `CLAUDE.md` forbids it | Kept the draft's line as the proposal; flagged (OQ-12) |
| 21 | Ranker unspecified | `next_step` order differs between D009 §4 and HOME-09 | Flagged (OQ-14) |
| 22 | Board steps teach → example → guided → independent | BRD-02–08 arc; component code computes answers (BRD-12) | Product arc cited (part 1 §1, part 3 §8) |

Nothing from the draft was dropped silently. Where D009 or the product docs replaced a draft item, the draft version is kept and labelled as a proposal (event JSON, persistence tables, the Desk card example, the LLM/code table, the 11 steps).

## The embedding-window question (answer in short)

A teammate asked whether MiniLM truncation hides the second half of long notes. **Very likely, and if so it's wider than notes.**

The model card confirms that, by default, input longer than **256 word pieces** (~200 words) is truncated, and that the model was trained on 128. Our code embeds through fastembed, whose cap has not been checked yet; a tail-change test settles it. If the cap applies, the baseline page chunks (~1,500–2,000 chars) are at or past it too.

The fix they proposed (≈150-word windows, several vectors per note, any matching window returns the whole note) is right and cheap. v1 adopts it as a baseline fix once the test confirms a cap, with three additions:

1. Dense hits **collapse to the parent note before RRF**.
2. Windows are sized in **word pieces including the context header**, not in words.
3. The embedder's real cap is confirmed first.

How many notes are over the limit is **not measured yet**, because note text isn't in git; part 2 §5.3 gives the count to run. Full write-up: [part 2 §5.3](deep/2-knowledge-retrieval.md#53-the-embedding-window-limit-windowed-note-vectors-new-in-v1).
