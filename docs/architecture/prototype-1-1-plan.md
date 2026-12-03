# Prototype 1.1: onboarding, diagnostic, evals and retrieval

> Renamed 16 Nov by tech-pm: what was planned as 2.0 and 2.1 is now one release, Prototype 1.1, on branch `wbs/2.5-prototype-1-1`. Part 2 (built) and Part 3 (next) are both in scope.
>
> Updated 16 Nov: Part 3 now takes in tech-1's retrieval plan and adds a source on every question, note and plan item, shown on the website. tech-1's plan is copied unchanged to `docs/architecture/kg-retrieval-plan.md`, and `kb/` and `kg/` were synced from `wbs/4.1-knowledge-graphs` at 00ae118. Part 3 records only where 1.1 differs from that plan. Its step numbers are written S0–S7.
>
> Updated 16 Nov, later: **Part 4** (`docs/architecture/prototype-1-1-part4-behaviour.md`) makes the loop adapt to each student's behaviour (pace, gaps, skips, hints, repeats, forgetting), lets some fixed numbers drift per student within limits, and turns `/admin` into a test panel with scenario presets and day, week and year views. Sources: tech-2's engine loop review, `docs/architecture/adaptive-difficulty.md`, `docs/architecture/retention-pipeline.md`, and the lead's panel notes.
>
> **Part 5** (`docs/architecture/prototype-1-1-part5-admin-and-testing.md`) covers the admin console: a cohort home screen across all five graphs (CS with SDE and AI, ME, Founder, Design, plus `common`), each student's full journey including their onboarding answers, fast-forward modes, automated test suites viewed in Langfuse, a retention curve and charts. It also gives the status of the T020 experiments (I-502) in this prototype.
>
> **Part 6** (`docs/architecture/prototype-1-1-part6-llm-and-context.md`) takes in tech-3's LLM and context work from `wbs/3.1-kb-ingest`: the model door (cache, cap, cost log, fake model, thinking), conversation context budgets, typed student memory, and the Professor gold eval with its baseline (0 made up, 0 hits). Its section F lists the lines it changes in Parts 3–5, including Langfuse traces in place of dataset runs.

>
> **Part 8** (`docs/architecture/prototype-1-1-part8-review-and-revised-order.md`, 17 Nov) reviews Parts 2 to 7 against the PS and against other learning products. It lists the weak points, classes every PS line as Covered, Partial or Missing, and proposes an order with acceptance criteria. tech-pm accepted its order on 17 Nov: R7 splits into R7a (keyword RAG), R7b (the sweep) and R7c (vectors, only if the sweep wins).

## Context

Prototype 1 (`wbs/2.4-prototype-v1`) runs the whole loop for 3 seeded students. The I-503 review and the 16 Nov meeting found the biggest gap at the start of the loop. **Assess** is weak. No new student can join from the website: the home page only picks one of 3 students. There is no diagnostic: the Elo check in `engine/diagnose.py` isn't wired in. A claim like "I know a little DSA" is spread evenly over a whole card and never tested.

Students also sit in SQLite, which Adminer can't see. The evals can't run end to end: `make eval` points at a missing module, and the harness is on `wbs/2.2-harness`.

**Prototype 1.1** fixes three things first:
1. A real onboarding on the website.
2. A short, adaptive diagnostic whose answers count as evidence.
3. An eval suite that runs with one command and shows its runs in Langfuse.

**Then, in the same release,** it adds retrieval and the planner reading the graph from Postgres. tech-1 is on the graph side, and nothing is assigned to them here. On 16 Nov tech-1 shared a retrieval plan (`docs/architecture/kg-retrieval-plan.md`). On wbs/4.1, all five graphs (`common`, `cs`, `me`, `founder`, `design`) now load into one database. Part 3 builds on both.

Decisions already made by tech-pm in this session:
- Students move to Postgres now.
- tech-pm builds the diagnostic end to end, which crosses into stream 5 (see "Files in other streams").
- Langfuse is self-hosted and dev-only.
- Stage A takes about 3 minutes. Everything else is asked later.

---

## Part 1: Prototype 1 against the PS, detailed

I-503 covers the deliverables (PS section 6). It has no rows for **PS 2.2 Diagnose** itself, or for the onboarding and diagnostic parts of the UX and Mastery rubric rows. The tables below fill that in. The last column says what 1.1 changes.

### 1a. PS 2.2 Diagnose, line by line

| PS line | Prototype 1 today (evidence) | 1.1 change | Check |
| --- | --- | --- | --- |
| Existing knowledge and skills (assessed or self-declared) | Claims are YAML levels (0.25/0.55/0.85) spread over a whole card. They are never tested, and a chat claim isn't saved (meeting §3; `realdata.profile_dict`) | Claims are made in onboarding and saved as "you said". Each claimed area gets 2 or 3 adaptive questions. Answers are written as `diagnostic_quiz` evidence (weight 1.2, `normalizer.py`) | E1 RMSE; E3 |
| Academic background: programme, year, completed courses | Only from seed YAML. There is no UI | Onboarding asks programme, year and semester. Past core courses are pre-ticked as "assumed passed", and the student unticks any backlog. Grades are asked later (Stage B) | E2: no backlog flood |
| Strengths and weaknesses | Shown only after practice | The reveal screen: "You know X (tested), you said Y (not tested yet), gaps Z" | Browser pass |
| Goals and ambitions | Goal picked from 7, but only 2 have a topic map; the Designer gets CSE topics (A25) | Up to 3 goals, or "not sure". Goals with no map say so and offer the nearest mapped goal. A vague goal gets a sharpening question | E3 cases |
| Learning pace and behaviour | Not collected | Hours a week and session length in Stage A. Pace is learned from practice later (no change) | — |
| Constraints: time, credits, elective slots, rules | Defaults (`StudentProfile`: 20 credits headroom, 2 electives) | Hours in Stage A. Credit cap, courses not to take together and CGPA floor in Stage B, one question at a time on the Plan tab | E2 |
| Gap between capability and goal | Computed by the planner (works) | Unchanged, now fed by tested evidence | E2 |
| Record the source of each item and weigh it | Claims never enter the evidence log | Every onboarding fact is stored with a source: `you_said`, `assumed`, `tested` or `grade`. Tested evidence goes through the existing evidence path, so the weights already apply | E1 and DB check |

### 1b. Rubric rows that onboarding and diagnostic decide

| Rubric (PS 7) | What a judge checks | Prototype 1 | 1.1 target |
| --- | --- | --- | --- |
| Mastery 15% | "Is the diagnostic short and adaptive… mastery based on tested evidence?" | No diagnostic (B13). The proof bar is reached only after 5 rounds (A21) | Diagnostic of at most 12 questions, each one picked from the answers so far. Mastery stays evidence-only. The A21 pace is in Part 3 |
| UX 15% | Intuitive onboarding; asks clarifying questions when a goal is vague | Student picker; the vague-goal question works only in chat (A38) | A 10-step website onboarding in about 3 minutes, with a sharpening step |
| Personalisation 15% | Weighs evidence by its reliability | Claims are weighed as priors only | Tested beats claimed, and the reveal shows it |
| Deliverable 3 | "Show… onboarding" | None (3.1) | Yes |
| Deliverable 1 data control | Edits re-processed; Adminer | Students invisible to Adminer (A13) | Students in Postgres. A profile edit in Adminer re-plans (W1) |

### 1c. The other I-503 "No" rows, for context only (not in 1.1 unless listed)

A2 fresh clone (partly fixed by W1 and by the seed in the repo; the graph path is Part 3 with tech-1), A35 side questions (Part 3 retrieval), A27 60 students (W1 loads all 60 profiles as seed: cheap once in Postgres), A12 profile edit (W1), A28 video, A40 README, B10 mock tests.

---

## Part 2: Prototype 1.1, first half (built: onboarding, diagnostic, evals)

### W0. Branch and ground truth (half a day)

- Branch `wbs/2.5-prototype-2` from `wbs/2.4-prototype-v1`. `prototype/` isn't on main yet, so it has to come from 2.4. Then link it to the stream 2 trail.
- The overlap check already FAILs on 2.4, which merged 4.1, 5.1, 5.2, 6.1 and 7.1. Raise this with the tech lead. 2.5 inherits it and adds no new cross-stream merges.
- **Question coverage check first.** Docker was down this session, so this hasn't been run. With SQL over `kg_questions`, `kg_answers` and the `needs` edges, count the auto-gradable questions per goal skill, for each mapped goal (`grading.parse_key`: only `mcq`, `msq` and single-value `numeric` are gradable). Write the result to `evals/out/coverage.json`.
  - Where a claimed area has fewer than 2 gradable questions, the diagnostic must show "not tested yet". It must not promise questions.
  - Uncovered areas go to tech-1 as a list. That's a list for them to read, not an assignment.
- Read stream 1's real onboarding source with `git show origin/wbs/1.1-ui-prototype:frontend/src/base/OnboardingScreen.tsx` (and `journey.ts`, `mvp/evidence.ts`), not from source maps.

### W1. Students in Postgres, and adding a student at runtime (1.5 days)

Today: `event_store.Store` (stream 5, 197 lines, 18 SQL calls, five tables of JSON blobs) runs on `sqlite3`. `prototype/api/engine.py World` fixes `student_ids` at start, and `_has_students()` resets whenever the DB's students don't exactly match the seed set. **As things stand, a restart would wipe every student who signed up.**

- New `prototype/api/store_pg.py`: `PgStore(P1Store)` swaps `self.db` for a small adapter over the existing `prototype/api/db.py` Postgres pool. The adapter turns `?` into `%s`, `INSERT OR REPLACE` into `ON CONFLICT`, and `executescript` into per-statement calls. Tables are prefixed `eng_` (`jsonb` for profile and state), so Adminer shows them. `event_store.py` stays as it is; if a dialect gap needs an edit there, it becomes a task for tech-2.
- `World` changes:
  - `student_ids` becomes seed ids plus onboarded ids, read from the DB.
  - `_has_students()` only checks that the seed ids are a subset of the DB's students.
  - Add `add_student(profile) -> plan`, which calls `store.add_student`, `buddy.initial_plan` and `register`.
  - Onboarded ids are `N0001…`, so they never clash with the seed.
- **Reset** brings back the seed students and deletes the onboarded ones. That keeps A9's "restores the original state" true.
- Load all **60** stream-2 profiles as seed (A27). They come from `evals/students/profiles`, which is in git, so the fresh-clone problem goes away for students. `course_alias.json` goes into git as well. Ask tech-1 first, since it's derived from the graph.
- An Adminer edit to `eng_students.profile_json` fires `pg_notify('profile_changed', sid)`. The API listens and re-plans with trigger `T7_ADMIN_EDIT`, which closes A13 for students. Course edits wait for Part 3, when the planner reads the graph from Postgres.
- Gate: the A9 reset hash test and the A10 re-run test still pass on Postgres. A new test checks that an onboarded student survives a restart and disappears after a reset.

### W2. Onboarding API (1 day)

New `prototype/api/onboarding.py`, mounted in `main.py`:

| Route | Does |
| --- | --- |
| `GET /api/onboarding/options` | Programmes, semesters, goals (from `kg_goals`, each with a `mapped` flag and its nearest mapped goal), claimable areas per goal (the goal's L2 topics that have questions), and the core courses per semester |
| `POST /api/onboarding` | Creates a draft (in a Postgres `p1_onboarding` table), returns `draft_id` |
| `PATCH /api/onboarding/{id}` | Saves one step: who, background, goals, claims, time. Each field is stored with its source |
| `POST /api/onboarding/{id}/check/next` · `/check/answer` | The diagnostic (W3). Grading happens on the server through `grading.py`, and the key never leaves the server |
| `POST /api/onboarding/{id}/finish` | Builds a `StudentProfile` (past cores `assumed` unless unticked; claims go to `self_declared_skills`; hours), then `World.add_student`. Writes the diagnostic answers as evidence and returns the student id plus the reveal |

Defaults that aren't asked in Stage A (credit headroom, elective slots) come from the programme's rules and are stored with source `default`, so the Plan tab can show "assumed, tell us if wrong".

### W3. The diagnostic (2 days)

New `prototype/api/diagnostic.py`. **There is one belief model.** The diagnostic only chooses the questions and decides when to stop. Every answer is written through the existing evidence path as `diagnostic_quiz`, so mastery, the proof gates and the plan all keep using `kt_engine`. That keeps I-501's open contest (Elo vs IRT) out of the student model.

- **Selection (the meeting's proposal):**
  - For each claimed area (an L2 topic), sample gradable questions from different L3 leaves under it, in rising difficulty (`kg_questions.difficulty` 1–10).
  - The selector is a grid posterior over ability with a **guessing floor** of 1/number of options for MCQs (I-501 recommendations a and b): the next item is the one that gives the most information, and an item that just failed is never repeated.
  - Areas the student didn't claim get no questions. Their prior comes from grades or the cohort mean.
- **Stopping, per area:** stop after 2 questions if both are right with high confidence ("you know this, we'll skip ahead") or both are wrong ("we'll start here"). Otherwise ask a 3rd. Every question has a "Don't know" option, which counts as wrong without a guess.
- **Budget:** at most 3 per area and 8 in Stage A, so a student who claims 3 areas sees 6 to 8 questions. The cap of 12 for the "find my gaps" check later stays as in `engine/diagnose.LIMITS`.
- **Skip a level:** if every question in an area is right, the L3 leaves under it that weren't tested get a raised prior, marked "likely known, not proven". They are never marked proven. That is the meeting's "2 or 3 right in a row" idea, kept below proof so PS 2.4's "tested evidence" still holds.
- **The numbers are proposals, not decisions** (meeting §3, "a reason behind every number"):

| Number | Proposed | Decided by |
| --- | --- | --- |
| Questions per area | 2–3 | E1: RMSE against hidden truth vs questions asked; pick where the curve flattens |
| Stage A cap | 8 | E1, plus the product lead's yes on the time budget |
| Skip-level prior raise | +0.15 on the mean, never proven | E1 false-skip rate (a raised leaf whose hidden truth is under 0.5) ≤ 10% |
| Guessing floor | 1/number of options | E1 side run with and without it |

  These go to tech-2 as a finding on trail 5 for review, since the belief model is theirs.
- LaTeX: render questions with KaTeX in `prototype/web` (meeting priority 4; diagnostic questions include maths).

### W4. Onboarding on the website (2 days)

Built in `prototype/web` (stream 2). Stream 1's `frontend/` is untracked and belongs to them; its ten steps (ONB-02…10, `docs/product/systems.md` §8.6) are the base.

Route `/start` (Next App Router), linked from the home page as "I'm new". The student picker stays as "Demo students".

1. **Meet** – what Funda does, 18+ and consent to store answers.
2. **Who** – display name only. No roll number.
3. **Background** – programme, year, semester. Then "We assumed you passed these N core courses", with a checkbox for each. Unticking marks a backlog.
4. **Goals** – up to 3, or "Not sure". Unmapped goals show "We can't plan this one in depth yet" plus the nearest mapped goal.
5. **Sharpen** – one clarifying question when the goal is vague or "not sure" was picked (the same rule as chat, A38).
6. **Claim** – tap the areas you know: a few, then "something else". Claims show as outlines.
7. **Check** – the adaptive questions, one per screen, with "Don't know" and a progress dot per area. Shows "a quick check, about 2 minutes".
8. **Time** – hours a week and session length.
9. **Voice** – tone, as in the prototype.
10. **Reveal** – "You're N skills from {goal}". Three groups: tested and known, said but not tested, gaps. Then **See my plan**, which opens `/s/{sid}`.

- The draft is saved at every step, so a refresh resumes.
- Works at phone width and in light mode.
- **Stage B** (asked later, once): a card on the **Plan** tab asks "Add your grades and limits (2 min)". It lists the grade for each ticked course, the credit cap, courses not to take together and the CGPA floor. Submitting re-plans with `T7_ADMIN_EDIT`, or with a new `T8_PROFILE_UPDATE` if tech-2 agrees.
- Copy goes through `/humanizer`, and the design follows the `design` and `ui-craft` skills.

### W5. Evals that run with one command, viewed in Langfuse (2 days; changed by Part 6 E: the lab is events-only, so traces with outcomes on spans, not dataset runs)

- Bring in the harness from `wbs/2.2-harness`. It is stream 2's own branch: merge it, or cherry-pick `evals/__main__.py`, `evals/sim/`, `scorecard.py` and `measures.py`. Fix `make eval` so it calls `python -m evals`.
- New suite `evals/onboarding/` (pytest plus a runner). **The JSON results file is the source of truth, and Langfuse is the view.**
  - **E1 diagnostic accuracy:** all 60 synthetic students. A simulated answerer answers from the hidden mastery (`evals/students/hidden`, using `evals/sim`), through the W2 and W3 routes in-process. It reports:
    - RMSE and rank correlation of the post-diagnostic belief against the hidden truth;
    - the same against a **cohort-mean, no-questions baseline** (I-501's lesson);
    - median questions and false-skip rate;
    - truth taken **before** the diagnostic, with drift reported.
    - Bar: beat the baseline's RMSE by at least 20% within 8 questions.
  - **E2 first-plan validity:** every onboarded student's first plan passes `verify.py`, has 0 completed or assumed courses planned again, fits the weekly hours, and has 0 backlog floods (backlog count ≤ unticked count).
  - **E3 onboarding API end to end:** 10 scripted onboardings, including an unmapped goal, "not sure", 0 claims and every answer "Don't know". Checks that the student survives a restart and is gone after a reset.
  - **E4 Professor smoke:** the existing 13 cases (`prototype/eval_professor.py`), with the two-traces split fixed (15 Nov handoff, step 1) by calling the turn in-process.
- **Langfuse upload:** `evals/onboarding/langfuse_runs.py` reuses T018's dataset code from `evals/kb_runs.py`.
  - When `LANGFUSE_*` is set, it creates the datasets `onboarding-diagnostic` and `p2-professor-smoke`, with one item per student or case.
  - It records each run as a dataset run named `<git sha>-<date>`, with a score per item.
  - With no keys it writes only the JSON. Tests keep tracing off, and the egress test still passes.
- **Self-hosted, dev only:**
  - Default: the team's existing self-hosted Langfuse (over Tailscale) through `prototype/compose.tracing.yaml`.
  - Fallback for anyone off the tailnet: a new `prototype/compose.langfuse.yaml` that runs Langfuse locally. It is never in the submitted compose, and nothing in it is on by default.
- **One command:** `python -m evals.onboarding --upload`. It prints a pass/fail table and writes `evals/out/p2_results.json`.
- **How you see it** (goes into `evals/README.md`):
  1. Open the Langfuse UI at your `LANGFUSE_HOST`, project `funda-dev`.
  2. Go to **Datasets → onboarding-diagnostic → Runs** to compare runs side by side. Each item links to its trace: the questions asked, the answers and the belief after each answer.
  3. **Tracing** shows live app requests from a `compose.tracing.yaml` session.
  - Step 0 of W5 is to confirm that the Datasets and Runs pages render on our 4.80 server. The 15 Nov handoff says some list endpoints return 404 in events-only mode. If those pages don't render, the fallback is to read the JSON report and the observations API.
- Posting to the trail: after a run, `entire trail finding` on stream 2's trail with the E1 to E4 table (T013 is unblocked by this).

### W6 (replaced by Part 3). The contract for the KG in Postgres

> Replaced on 16 Nov. The contract is now tech-1's S3 function signatures (`retrieve.py`). Only the parity eval below is kept, and it moves to R8.

A short spec, `docs/architecture/kg-pg-read-contract.md` (stream 2 path), so Part 3 slots in cleanly:
- What the planner needs: `load_graph(program) -> {nodes, edges, courses}`, with the exact key names `kglib.load` returns today (`from/to` against Postgres's `src/dst`).
- The disk reads that must move too: `elective_slots` (`program.json`) and `base_source` (`SOURCE.json`).
- A `WITH RECURSIVE` closure over `requires` (prerequisites), alongside the existing `part_of` walk in `kg_read.skill_courses`. The index `kg_edges (dst, type)` already exists.
- **A parity eval (stream 2 owns it):** `evals/onboarding/test_kg_parity.py` compares the Postgres graph with `graph.json` (node, edge and course counts, plus 20 sampled prerequisite chains). It fails on drift, so tech-1's swap has a ready-made check.

### Files in other streams (crossing them, as tech-pm chose)

| File | Stream | Touch |
| --- | --- | --- |
| `engine/diagnose.py` | 5 | Read only. `diagnostic.py` reuses `p_correct` and `LIMITS` |
| `experiments/prototype_1/event_store.py` | 5 | No edit planned. If the Postgres adapter needs one, it becomes a task to tech-2 |
| `experiments/prototype_1/kt_engine.py`, `normalizer.py` | 5 | Read only. The diagnostic writes evidence through them |
| `experiments/prototype_1/data/real/course_alias.json` | 5/4 | Commit to git, after a one-line yes from tech-1 |
| `kg/*`, `kb/migrations/*` | 4 | Synced from wbs/4.1 on 16 Nov. Part 2 doesn't edit them. Whether Part 3 does is the open decision at the top of Part 3. New `eng_*` and `p1_onboarding` tables stay in `prototype/api/db.py`'s own migrations |
| `kb/src/kb/eval/*` | 2 | Ours. The retrieval gold set and the size sweep go here (R7) |

Finding for tech-2 on trail 5: the diagnostic numbers above, and the guessing floor. Note for tech-1 (no task): the coverage list from W0 and the W6 contract.

### Tasks to file (on main, numbered at filing time)

All are owned by tech-pm in stream 2 unless noted:
- W0 + W1: Postgres students and runtime add
- W2 + W3: onboarding API and diagnostic
- W4: onboarding website
- W5: evals and Langfuse
- W6: KG contract and parity eval (optional)

Each task file's **Done when** is the matching check below.

---

## Part 3: Prototype 1.1, second half (retrieval, RAG and sources)

**What it adds:** every question, note, resource, plan item and Professor reply carries a `sources` list, and the website shows it. A student can then see where each item comes from: which exam and year, which notes and pages, which link. The PS asks for data "traceable to its source" (PS.md:43) and for "sources cited" (PS.md:229).

**Base:** tech-1's plan (`docs/architecture/kg-retrieval-plan.md`). It has two kinds of lookup:
- kind A follows edges in plain SQL;
- kind B is hybrid keyword and vector search, then hands over to kind A.

The sections below record only the changes and the order. The **user-visible sources come first**. The vector work comes after.

> **Superseded by Part 7** (`prototype-1-1-part7-full-retrieval.md`): option (a), full retrieval in core.

### Open decision (tech-pm): who does S0–S2

S0–S2 remove AGE, add the graph isolation migration and merge the seeds into one file. All of it is in tech-1's loader, seeds and migrations (stream 4 paths), on a branch that isn't merged yet.

| Option | Cost | Saving |
| --- | --- | --- |
| a. We do S0–S2 here | Edits in stream 4 (D007) and likely merge conflicts with 4.1. tech-1 has to agree first | We don't wait for anyone |
| b. **Proposed cut:** leave S0–S2 to tech-1 and build on the five seeds as they are | Postgres doesn't enforce isolation. Our `retrieve.py` enforces the graph scope in its SQL instead, and the S3 leak tests catch any breach. S0 (dropping AGE) is still needed for the kb tests, so it goes to tech-1 as a task. R6 and R7 still need new tables (`kg_vectors`, full-text columns, `kg_note_parts`). Under (b) they become prototype tables (`p1_vectors`, `p1_fts`) in `prototype/api/db.py`'s migrations, with the vectors file under `prototype/data/`. tech-1 would move them into `kb/` later | About 1 day. S0–S2 stay off stream 4's files. R6 and R7 still add tables, but on our side |

The user's request was to implement tech-1's plan on this branch, so (a) is the default ask and (b) is only a proposal. **tech-pm picks before R3.** R0–R2 are the same either way.

### R0. Repair what the 4.1 sync changed, and set a baseline (half a day)

- `prototype/api/db.py:20` loads only `kg/cs/seed`. The 4.1 loader refuses `cs` before `common` (`_clear`, `kg/load_pg.py:228`), so the stack won't seed as things stand.
  - Load in order: `common`, `cs`, `me`, `founder`, `design`.
  - `load_pg.py` reads `FUNDA_GRAPH` once, at import (line 21), so `db.py` sets it and imports the module fresh for each graph, passing that graph's seed path.
  - A reset can't empty `common` while `cs` or `me` is loaded (line 233), so a reset drops the volume (`up.sh reset`), not the graphs one at a time.
- **Per-graph counts in the baseline:** gradable questions, notes, resources and `needs` edges for each of the five graphs. The `founder` and `design` seeds are small (30 KB and 15 KB), so they may hold skills and resources but no gradable questions. Only after the count do we decide whether those goals count as "mapped" in Part 2's onboarding. Re-check the E3 cases either way.
- `kg_read.py` has no graph filter, and `find_skill` searches "the whole graph", which now includes the other four. Give every function a `graph` argument (R1).
- Old Docker volumes hold the cs-only graph. Run `up.sh reset` once.
- **Baseline before anything new:** run `pytest prototype/api/tests`, then `python -m evals.onboarding` (cap 8, 63 students), then re-run the W0 question coverage, since moving the first year into `common` may move questions. Write the numbers down. Every later step is compared with them.

### R1. Which graph a call uses

- The student's programme picks `cs` or `me`, and each of those sees its own graph plus `common`.
- Each goal picks its own graph. `founder` and `design` see only themselves.
- A CS student with a founder goal therefore needs two calls: `cs` for the programme's skills and `founder` for the goal's. Merge the two by rank and keep each result's `graph` tag.
- Added 17 Nov: a Mechanical student with a Software or AI goal gets `me` for the programme and `cs` for the goal, merged the same way (D016).
- New helper `graphs_for(student) -> list[str]` in `prototype/api`. The retrieval functions keep `graph` required with no default, as in S3.

### R2. Source coverage first (a gate)

The schema already records sources. There's no need to invent a format:

| Item | Where its source lives | Shown as |
| --- | --- | --- |
| Past paper, tutorial, assignment question | `kg_question_sources` → `documents` (`exam`, `year`, `number`, `course_code`) | "ESE 2023 · CS201 · Q4" |
| Derived question | its `derived_from` edge → a note → that note's document and pages | "Made by AI from notes: CS201 · pp. 12–14". It also says "not checked by a person", because no one has checked Haiku's answer keys (`kg/SCHEMA.md`) |
| Note | `kg_notes.document_id` + `pages` | "CS201 notes · pp. 12–14" |
| Resource | `kg_resources.url`, `licence` (`document_id` is null for links) | the link, plus its licence |

- New `evals/sources/coverage.py` writes `evals/out/source_coverage.json`. For each graph it reports the share of questions, notes and resources whose source resolves to a document (with a page or number) or to a URL.
- Anything that doesn't resolve shows "Source not recorded" in the UI. It is never hidden and never guessed. The gaps go to tech-1 as a list to read, not a task.
- **Anonymity:** labels are built from `course_code`, `exam`, `year`, `number` and `pages`. They never use `documents.title` or `dev_path`, because titles can name the institute. A document with `dev_only = true` gets a label but no file link. Check: run every label through `scripts/anonymity-check.sh`.

### R3. Kind A and `source_of` (S3, with 1.1's changes; changed by Part 6 F: L7 replaces `find_skill`)

- The functions and signatures are exactly S3's: `questions_for`, `skill_materials`, `source_of`, `prereqs`, `goal_skills`, `skill_courses`. Under (b) they live in `prototype/api/retrieve.py`, so tech-1 can lift them into `kb/src/kb/retrieve.py` unchanged. Under (a) they go there directly.
- `kg_read.py` keeps item lookups and grading keys. Its skill, note and course reads move to `retrieve.py`.
- S3's foreign-key indexes go into `prototype/api/db.py`'s own migrations under (b), written with `IF NOT EXISTS`, and are noted for tech-1.
- **Tests:** S3's four (real rows for each graph; every `source` resolves or is flagged; `founder` never sees another graph; `me` never sees `cs`), plus one for the merge across two graphs from R1.

### R4. `sources` in every API payload (changed by Part 6 F: adds `doc_sha`)

One shape for every route:

```
Source = {kind: pyq|tutorial|assignment|derived|note|resource,
          label, course_code, exam, year, number, pages: [int],
          url, licence, graph, recorded: bool,
          from: [Source]}   # derived questions only: the notes it was made from
```

These routes carry it: diagnostic `check/next` and `check/answer`, practise items (`item_public`) and their reveal, plan items (through `skill_materials`) and Professor replies. Find the call sites again in prototype 1.1 (27 `kg_read.` calls today). S7's line numbers are prototype 1's.

### R5. Sources on the website (`prototype/web`)

- One `SourceChip` component: a single line such as "From ESE 2023 · CS201 · Q4". A tap opens the details: pages, licence and a link where one may be shown. "Source not recorded" appears muted.
- Where it shows: the onboarding check, practise questions, the Professor dock (one chip per cited passage), and plan items and topic pages ("Read: CS201 notes pp. 12–14").
- Follows the `design` and `ui-craft` skills. Copy goes through `/humanizer`. Works at phone width and in both light and dark mode.
- **Check:** a browser pass on each surface, plus E7 (below).

### R6. Page-level citations (S4): blocked on data

S4 needs the pieces in `work/<graph>/04_chunks`, and those aren't in git (0 files). Until tech-1 ships `kg_note_parts` in the seed, a note is cited by its whole page range. File a task for tech-1 asking for note parts in the seed.

**How the page is picked, once parts exist** (tech-1's 16 Nov update, `kg-retrieval-plan-hybrid-update.md` item 5). This changes the design; it is still blocked on the data.
- Word match only, against the note's original pieces.
- **For a Professor reply, match the generated answer first, then the question.** The answer reuses the note's wording, so it matches better. This means a reply's page is chosen *after* the answer is written: `sources` on a reply are final only after generation, and the API sends them with the finished reply, not before.
- **Plan items, materials and check questions have no answer,** so they match on the question text or the skill's name.
- If no part matches, cite the note's whole page range, as now.
- Embed the pieces too only if the page hit rate comes out low.
- E5 reports two page hit rates: **question-match** (free, no model call) and **answer-first** (needs one model call per row through the door, so it runs in the real-model tier only).

### R7. Size sweep, kind B and RAG (S5, S6; changed by Part 6 F: tech-3's gold set read only, keyword-only and MiniLM rows in the sweep)

- **Gold set:** see Part 6 F. tech-3's 50 rows are used unchanged (read only), and S5-style rows go in `kb/src/kb/eval/retrieval_gold_extra.jsonl`. The bake-off script sits next to it.
- **The right skill per row.** tech-3's rows give a document and page, not a skill. For those rows, the right skills are worked out once, in code: the notes on that document whose pages include the gold page, then the skills those notes `covers`. Rows that resolve to no note are `not_in_kb` and are left out of the skill numbers. The extra file's rows name their skills directly. **The denominator is small:** about 18 of 50 targets were reachable on tech-3's copy (re-counted on the 4.1 graphs in R0). So "95%" means "miss at most one row", and a one-row difference is noise.
- **Sweep:** as S5, using `text-embedding-3-large` through LiteLLM, cut to 3072/1536/1024/512/256, with `-small` as the comparison row. Pick the smallest size within about 2 points of 3072 on recall@5.
- **Hybrid search, from tech-1's 16 Nov update** (`docs/architecture/kg-retrieval-plan-hybrid-update.md`; its item 3 was missing from the note as shared):
  - **Merge:** Reciprocal Rank Fusion, each item scoring 1 ÷ (k + rank) from the word list and the meaning list, summed. Start at **k = 60**. The sweep also scores k = 10 and 30; that needs no API calls, since it re-ranks cached results.
  - **Skills kept from the first search:** not fixed up front. Take the smallest count that catches the right skill for about 95% of rows, then check that the larger pool doesn't make note ranking worse. Lean towards keeping more, since a dropped skill can't be recovered and a wrong note can be ranked down.
  - **The second search stays:** the first finds the topics, the second finds the passage inside them. It reuses the question's embedding, so it adds no API call.
  - **Order of tuning, one setting at a time, on the free tier first:** (1) word-match config and query style (Part 6 L7); (2) embedding model and size; (3) k; (4) skills kept. **Tie rule:** a default (k = 60, the current kept count, the current size) stays unless another value beats it by more than one gold row.
  - **Reranker:** none on notes. An optional one on skills only (below the cut line): the model we already call picks from the top 15–20 skills, through the door. Under `LLM_FAKE`, the daily cap or an outage it falls back to the RRF order, and it counts in the fallback report. **It's added only if** recall@20 minus recall at the kept count is at least 2 reachable rows. That is the "right skill is in the top 20 but not near the top" case, as a number.
- **Storage and search:** `halfvec`, exact search, no index. This replaces the HNSW bullet from the earlier version of this plan. Vectors go in `kg/seed/vectors.<model>.gz` (or next to the five seeds under (b)), and the app embeds on first start if they're missing, as in S6.
- **RAG for side questions (A35):** the Professor calls `passages(graph, question)`, answers only from what comes back, and cites each passage with a `Source`. R5 then shows the citations as chips, and the Professor goes back to the plan. When nothing comes back, it says it has no notes on that rather than answering from memory.

### R8. The planner reads the graph from Postgres

- The planner's goal skills, prerequisites and courses come from `retrieve.py`, not `graph.json` (S7's task for stream 5).
- S3's six functions aren't enough on their own. The planner also needs these, carried over from W6:
  - `load_graph(program) -> {nodes, edges, courses}`, with the key names `kglib.load` returns today (`from/to`, not Postgres's `src/dst`);
  - the two disk reads, `elective_slots` (`program.json`) and `base_source` (`SOURCE.json`).
- **The wiring is an adapter in `prototype/api`** (`pg_graph.py`) that returns `kglib.load`'s shape. Stream 5's planner isn't edited. Making the planner read Postgres directly stays S7's task for tech-2.
- W6's parity eval checks it: `evals/onboarding/test_kg_parity.py` compares the adapter's output with `kg/cs/out/graph.json` as built on 4.1 at 00ae118 (after the first year moved to `common`). It compares nodes, edges and courses, plus 20 sampled prerequisite chains. A `cs` load must include the `common` part. That closes A2 for the graph and A13 for courses.

### Evals added to the suite (in Langfuse, as in W5)

| Eval | Measures | Bar |
| --- | --- | --- |
| E5 retrieval | Per gold row: the rank of the right skill and the right note. Recall@5 and MRR for skills and notes; scores for k = 10, 30 and 60; recall at each kept-skill count (1 to 20); page hit rate, question-match and answer-first separately (R6); reachable vs `not_in_kb` | Proposal: kind B beats keyword-only on recall@5 by more than one row. The insight records every number |
| E6 side questions (changed by Part 6 F: code checks first) | 20 side questions: every claim in the answer cites a passage that contains it (LLM judge), and every citation resolves | Proposal: ≥ 90% grounded, 100% resolvable |
| E7 sources | every item served in E1–E3 has a `sources` list. Share that resolves, by graph. No label fails the anonymity check | 100% have the field. The resolve share is reported, not gated, until R2's gaps are fixed |
| E8 isolation | the S3 leak tests run against the live API | 0 leaks |

### Moved to Part 4

"Find my gaps", mastery levels, runtime questions by difficulty, pacing toward proof (A21) and the trigger fixes are now in Part 4 (`docs/architecture/prototype-1-1-part4-behaviour.md`). Generated questions get `kind: derived` sources (R4).

### Order

| Step | Needs | Size |
| --- | --- | --- |
| R0 repair and baseline | Docker | half a day |
| R1 graph rule | R0 | 2 hours |
| R2 source coverage | R0 | half a day |
| R3 kind A | R1 | 1 day |
| R4 API `sources` | R2, R3 | half a day |
| R5 website chips | R4 | 1 day |
| R7 sweep, kind B, RAG | the gold set, an OpenAI key in `.env` | 2 days |
| R8 planner from Postgres | R3 | 1 day |
| R6 page citations | tech-1's note parts | waits |
| S0 remove AGE | (a) only, otherwise a task to tech-1 | an hour |
| S1 isolation migration | (a) only | half a day |
| S2 one seed file | (a) only, after S1 | 2 hours |

**Tasks to file for Part 3** (stream 2, tech-pm, numbered at filing): R0+R1 (repair, graph rule), R2+R4+R5 (sources end to end), R3 (kind A), R7 (sweep, kind B, RAG), R8 (planner adapter and parity). For tech-1: S0 (if (b)), note parts in the seed (R6), and the source-gap list from R2. All go through `ops/tasks/`, not messages.

---

## Verification (1.1 is done when all of these pass, plus Part 3's evals)

1. `cd prototype && docker compose up --build` from a **fresh clone**: the API is healthy, and 60 + 3 seed students are listed.
2. Browser at phone width and in light mode: `/start` → finish in under 3 minutes with 3 claims. The reveal shows tested, said and gap groups, and **See my plan** opens a valid plan.
3. Restart the stack: the new student is still there. `up.sh reset`: the new student is gone, and the A9 hashes match the seed.
4. Edit a student's profile in Adminer: the plan version goes up with `T7_ADMIN_EDIT`.
5. `python -m evals.onboarding`: E1 to E4 pass their bars, and `evals/out/p2_results.json` is written.
6. With the dev Langfuse overlay: the dataset run shows up under Datasets → Runs, one trace per item, scores present. Without it, there are no Langfuse calls (egress test green).
7. `pytest prototype/api/tests` (in the image) is green, including the new restart and onboarding tests.
8. Part 3: from a fresh volume, all five graphs load in order. `pytest` covers retrieve and isolation (E8 has 0 leaks). `evals/out/source_coverage.json` is written.
9. Browser: a practise question, a check question, a plan item and a Professor side-question reply each show a source chip. Opening one gives the exam and year, or the pages, or the link. A missing source says so.
10. E5–E7 are in Langfuse next to E1–E4. The sweep's chosen size is in `ops/insights/` and `.env.example`.
11. Part 4's checks (end of `prototype-1-1-part4-behaviour.md`) pass.
12. Part 5's checks (end of `prototype-1-1-part5-admin-and-testing.md`) pass.
13. Part 6's checks (end of `prototype-1-1-part6-llm-and-context.md`) pass.
13b. Part 7's "fully functional" checks (end of `prototype-1-1-part7-full-retrieval.md`) pass.
13c. Every PS line that Part 8 (section C) marks Missing has an owner and a task, or a lead's written "not in 1.1". Part 8's edge cases (section G) each have a test or a suite row.
14. `/advisor` before calling 1.1 done. Then post the E1 to E4 table as a trail finding.
