# Plux architecture: speaker notes

These notes go with `index.html` in this folder (the same drawing is in `plux-architecture.svg`). The notes have one section per sheet, in sheet order. Each section gives what to say, then the reasons behind it. The numbers come from code or from a measured run. A label marks anything that is only a target or not built yet.

Source: `origin/v2-final` e7b82252, checked against the judged build `v2-final-demo` c85b1776.

---

## Overview

- **Say:** Plux is one agent that code checks at every step. Answers are grounded in a knowledge graph stored in Postgres. Read the columns left to right: the student, the guardrails and context, the agent and its tools, then knowledge and memory, the core loop, and grounding and scale.
- **Bottom band:** the core loop, drawn as a real loop. It runs answer → grading → CoreLoop (mastery) → Engine B (triggers) → planner → verify_plan → plan_versions → Today, then back to the next check. The three engines (personalisation, mastery, adaptability) and the tables they write sit under it. Arrows from the turn path show the three ways in: the student answers a check, `sync_student` copies the profile, and an approved proposal arrives.
- **Rule to repeat:** the model proposes, code checks, and the student decides (E1).
- **Tech stack:**
  - Backend: Python 3.12, FastAPI.
  - Data: Postgres 16 with pgvector 0.8 (halfvec). OR-Tools CP-SAT does the planning.
  - Models: gpt-5.6-terra and text-embedding-3-large (768 dimensions), called directly on the OpenAI API through LiteLLM 1.109.1 (`LLM_MODEL=openai/gpt-5.6-terra` in the submission env). The code also accepts OpenRouter or Azure by changing only the env settings.
  - Voice: speech in is Parakeet, running in the browser; speech out is Supertonic 3 on CPU.
  - Web: Next.js 16 and React 19.
  - Ingest: pypdfium2 renders PDF pages; gpt-5.6-terra reads them as images.

## 01 End-to-end turn

- **Say:** A question goes through code first. A regex guard runs, then code picks the lane: main, side, off-record or system. Context is built at the same time as a "presearch" (one embedding plus one notes search, waiting at most 1.2 s). Next comes one bounded model loop:
  - gpt-5.6-terra at effort low
  - at most 4 model calls and 5 tool calls
  - a 20 s deadline, with no new round started after 12 s

  Then code checks every sentence. Writes are saved only if the turn did not fall back.
- **Why:**
  - A guard match never reaches the model, so abuse and distress get a safe fixed line for free.
  - Code picks the lane, so the model can never route itself into more tools.
  - The staged ledger means a failed turn leaves no half-written memory or plan.
- **Measured:** 88 scripted turns for 4 students (`evals/tool_rounds`, 3 Dec).
  - 0.95 loop calls per turn on average; 34 turns needed none.
  - About 3.0 model calls per turn, background work included.
  - 3.7 s mean turn time, p95 7.1 s.
  - $0.0052 per turn.
- **Caveat:** that run used the older `/api/professor/turn` route. These are scripted cases, not real traffic.

## 02 Model door

- **Say:** Every call goes through seven steps in order: registry, redact, answer cache, slots, breaker, LiteLLM, provider.
- **Why:**
  - **Registry:** an unknown call type costs nothing, because it is refused before any provider call.
  - **Redact before the cache key and the log:** personal details are never stored.
  - **Slots as Postgres advisory locks:** the limit of 8 holds across any number of API processes, with no Redis needed (E9).
  - **Breaker:** when the provider fails, the student gets a code line at once instead of waiting 20 s.
  - **Effort low everywhere:** I-606 found that medium gave no gain.
- **Limits:**
  - 500 calls a day and 5,000 embeddings a day.
  - The per-student cap is off, so a judging session cannot hit it.
  - The 04g budget of 300,000 tokens per student is not built.

## 03 Context per call

- **Say:** Blocks go in a fixed order, with stable blocks first. That front part (about 2,700 tokens) is cached by the provider at about 0.1× the price.
  - Ceiling: 50,000 tokens for a main call, 5,000 for a side question, 6,000 for role play.
  - Recent turns are kept word for word, up to 35,000 tokens.
  - Older turns are folded into a summary by a job after the reply.
- **Why word for word:** I-602 compared three setups.
  - Recent turns plus a summary scored 0.94 at 851 tokens.
  - Full history scored 1.00 at 2,120 tokens.
  - A memory card alone scored 0.50, because it loses facts that changed.
- **Why re-read records every turn:** goal, plan and evidence come from tables, not from the summary, so folding can never lose them.

## 04 The 15 tools

- **Say:** There are 15 tools: 12 core tools (ceiling E17) plus 3 add-ons (rehearse_switch, end_roleplay, attach_figure). The model picks a tool and its arguments; code does everything else.
  - Every tool has a strict schema and one error shape.
  - The lane gate limits what each lane can use: the side lane gets 3 tools, off-record gets none, and pasted text drops the write tools.
  - Writes are staged until the turn ends.
- **Why:** with 12 core tools (ceiling E17) the model chooses reliably. With one error shape, the model can recover in a single pattern.
- **Honest gap:** five `propose_change` kinds are accepted but do not change the engine yet: add_review, pin_first, defer, set_minutes, set_steps_done.

## 05 Retrieval: graph first

- **Say:** Words find graph nodes using three ranked lists fused by RRF with k = 30:
  - full text, where a name counts more than an alias, and an alias more than body text
  - vectors
  - the student's frontier skills

  Then:
  1. Keep at most 10 skills, only in graphs the student can see.
  2. Walk edges to build the scope.
  3. Rank passages only inside that scope, against floors (note 0.43, link 0.49).
  4. Return 4 passages, or nothing.
- **Why:**
  - I-405 measured skill recall@5 of 92.9 vs 83.3, and note recall@5 of 88.1 vs 64.3, against words only.
  - An earlier gold set gave dense-only search 0.52, so vectors never run alone.
  - Ranking cost follows the scope size, not the corpus size.
- **Privacy:** a fallback is logged as a hash of the question, never its text or the student.
- **Target, not measured:** `ground()` p50 350 ms / p95 900 ms.

## 06 Graph traversal in SQL

- **Say:** The whole graph is two Postgres tables, `kg_nodes` and `kg_edges`. Prerequisites are a `WITH RECURSIVE` walk over `requires` edges:
  - cycle-safe through a path array
  - scoped to the visible graphs
  - ranked by 1 / depth

  `_scope()` combines prerequisites (depth < 2), parent topics and sibling skills, then joins `covers` edges to reach the material.
- **Why no graph database (D013):**
  - Walks are shallow (2–3 hops), and Postgres does them well.
  - One store means one backup, one transaction for forget, and one place for vectors.
  - Apache AGE would add an extension and a second query language for no measured gain.
- **Note:** `explain_path` uses an in-memory copy built from the seed JSON, not this SQL.

## 07 Grounding and citations

- **Say:** Every taught fact carries its source.
  - The model cites `[id]`.
  - `_cites()` keeps only ids retrieved in this turn.
  - Code builds the label from course, exam, year, question number and pages.
  - Sources ride on the `done` event and show as chips under the reply.
- **Guards:**
  - A teaching reply with no citation triggers a deeper pass. That pass forces a search and allows only read-only tools; its answer replaces the first one only if it cites a note.
  - The side lane with no citation gets the NO_NOTES line.
  - "A needs B" survives only if a real `requires` edge exists.
  - A record number survives only if it was in the data shown this turn.
  - Notes written by the model say "not checked by a person".
  - Documents marked dev_only get no link.
- **Why labels never use titles:** titles can carry names. Course, exam, year and number keep the source traceable and anonymous.
- **Honest number:** the claim validator measured 73% recall with 1% wrong blocks, against a target of 95% / 2%.

## 08 Knowledge graph schema: justification

- **Spine (`kg_nodes` + `kg_edges`):** every walk, search and view uses one shape. A new node kind needs a twin table, not a new graph.
- **Twin tables per level** (`kg_courses` L1, `kg_topics` L2, `kg_skills` L3, plus goals, questions and notes):
  - Each level keeps its own typed columns (for example, `aliases[]` on skills).
  - The spine stays narrow and fast to join.
- **Three levels since 17 Nov:** course, then topic, then skill. Students plan by course, teachers write by topic, and mastery is proven per skill.
- **Typed edges:**
  - `part_of` builds the tree.
  - `requires` gives prerequisites.
  - `tests` links questions to skills.
  - `covers` links notes to skills.
  - `derived_from` gives provenance.
  - `same_as` dedupes across graphs.
  - `status = proposed` marks edges no person has reviewed.
- **Content at the bottom:**
  - Notes are split into `kg_note_parts` (with page numbers and a generated tsvector), so a citation can point to a page.
  - Questions carry trust (proposed → calibrated) and difficulty 1–10 for the mastery engine.
  - `kg_question_sources` keeps exam, year, number and marks for labels.
  - `documents` keeps a sha256 for dedupe and a `dev_only` flag.
- **Vectors:** halfvec(768) in separate tables (`kg_vectors`, `kg_part_vectors`), so they can be re-embedded without touching content rows.
- **Sizes:**
  - CSE: 129 courses, 390 topics, 1,583 skills, 3,922 questions.
  - AI&DS, ME and Econ are similar.
  - Total: 32,380 nodes and 25,147 vectors.

## 09 Content pipeline

- **Say:** A student uploads a PDF, and it moves through seven steps:
  1. A sha256 check skips a file already stored.
  2. pypdfium2 renders each page and gpt-5.6-terra reads it as an image (4 pages at once, at most 40 pages).
  3. Code strips names and roll numbers, splits the text into parts with page numbers, and embeds them.
  4. An off-topic gate rejects anything below 0.45 similarity to the graph.
  5. The model guesses the top 3 courses, then a shortlist of skills.
  6. The model tags each part with skills, and code checks every tag.
  7. Notes, parts and covers edges are saved in one transaction.
- **Tables written:** documents, kg_notes, kg_note_parts, kg_edges (covers) and kg_part_vectors.
- **Why:** the model is good at tagging but code is the gate, with up to 2 retries before a reject. Anonymity is cleaned before anything is embedded or stored.
- **Honest gap:** there is no human review. Edges stay `proposed`.

## 10 Memory and chat schema: justification

- **`p1_memory`:**
  - Columns: four types (about, learning, goals, pointers); a status (active, proposed, superseded, archived, expired); an origin (stated or inferred); `pinned`; and expiry.
  - At most 40 per student. UNIQUE (student_id, name) WHERE active means one live fact per name.
  - Old versions are kept through `superseded_by`, so a change keeps its history.
- **`p1_memory_log`:** before/after JSON for every operation, so memory can be audited. Bodies become NULL after a forget.
- **`p1_memory_tombstones`:** the sha256 of a forgotten name, so a forgotten fact is never learned again. Storing the hash means the name itself is not kept.
- **`p1_vectors`:** halfvec without an ANN index, because 40 rows are scanned exactly. Memory search reuses the turn's query vector.
- **Threads and turns:**
  - Turns are never deleted by folding (`summary_upto` is the cursor).
  - `client_turn_id` is UNIQUE, so a retried request is idempotent.
  - There is one open thread per surface (dock, board, onboarding), and 2 h idle closes it into a "last time" note.
- **`retrieval_events`:** holds a query hash only, with no student.
- **Off-record:** RAM only, at most 20 messages for 2 h, and no rows at all.
- **Why not mem0, Letta, Zep or LangMem** (03 §3.1):
  - mem0 extracts on every message and is add-only, so stale facts sit beside new ones.
  - Letta lets the model edit its own memory every turn, which gives too many write paths to audit.
  - Zep needs a graph store, which D013 rules out.
  - LangMem is a framework dependency we don't need.
  - We kept one write gate (`save()`), extraction after the reply, and plain rows.
  - Evals: 0 privacy leaks stored, 0 poisoned facts active, 0 rows left after forget.

## 11 Student profile schema: justification

- **`engine.students.profile_json` (StudentProfile):**
  - It holds programme, year and semester, CGPA, goals, completed courses with grades, self-declared skills, weekly hours (1–40, default 8), preferred modalities and interests.
  - It is a typed Pydantic model. The engine store is its only writer, and every change is logged (planlog).
  - **Why one record:** the planner, CoreLoop and the context card must agree on the same facts.
- **`p1_onboarding`:** each fact is tagged `you_said`, `assumed`, `default` or `tested`, so Plux knows how far to trust it, and the You page shows where a fact came from.
- **`p1_you_settings` and `p1_instructions`:** style settings (language, tone, effort, voice, memory pause) are kept apart from facts, so changing tone never touches the plan.
- **`p1_you_disputes`:** the student can say "that's wrong", and the dispute is kept, not overwritten silently.
- **Engine tables** (`evidence_log`, `student_skill_state`, `plan_versions`, calendar) hang off the same `student_id`.
- **Path for the agent:** `update_profile` only stages a change; the engine store writes it if the turn did not fall back.

## 12 Core loop (overall)

- **Say:** answer → `grading.py` (against `kg_answers`) → `bridge()` → `CoreLoop.record_answer` (posterior and review due) → engine B `submit_block` (evidence, triggers, micro re-plan) → planner → `verify_plan` → `plan_versions` → the Today view.
- **Tables:** each step owns its table, and `cl_answer_log` is append-only.
- **Why:**
  - There is no model in this loop, so it is cheap, repeatable and fast.
  - Measured in I-504: micro re-plan p50 343 / p95 436 ms; macro p50 548 / p95 1,523 ms; goal switch 1,393 ms.
- **How the three engines fit:**
  - Mastery decides what the student can do.
  - Adaptability decides what changes.
  - Personalisation sets the starting points.
  - All three read the one student profile.

## 13 Mastery evaluation

- **Say:**
  - **Model:** a 1PL IRT model with a guess floor. The posterior lives on a grid of 221 points from −5 to 6, with prior N(0, 1.5).
  - **Credit weights:** hint 0.7, retry 0.5, reveal counted as wrong at 0.5, after a lesson 0.8, a changed answer 0.85, slow 0.85, a rapid guess half.
  - **Forgetting:** half-life of 30 days.
  - **Question choice:** the next question is picked near P(correct) 0.70.
  - **Proven** needs three things: P ≥ 0.80; 2 clean answers in 2 question families; and a fresh confirm. "Advanced proven" uses τ 0.90 on the hard band.
  - **Reviews:** FSRS-7 at retention 0.90, with a two-strike lapse.
  - **Calibration:** nightly at 03:00 IST, after 3 answers, anchored.
  - **Fallback:** engine B gives Elo proof at 0.85 for topics CoreLoop has not seen.
- **Why:**
  - A posterior tells "not enough evidence" apart from "weak".
  - The two-family rule stops memorising one question from counting as proof.
  - Weights mean help still counts, just less.
- **Not built:**
  - LLM grading of open answers (04e §9 is a spec only).
  - prove_it and test_out.
  - The research-confidence formula.

## 14 Adaptability engine

- **Say:**
  - **Triggers:** T1–T7. Micro triggers T1–T3 re-plan the week; macro triggers T4–T7 can re-plan the semester with CP-SAT over degree_rules, returning a minimal conflict set when nothing fits. Priority order is T7, T6, T5, T2, T3, T1, T4.
  - **Week presets:** PROTECT_CPI, BALANCED, GOAL_SPRINT.
  - **Checking:** `verify_plan` is independent, and a PlanInvalid plan is never saved.
  - **Busy days:** TAKERS = 2 other days absorb the work, up to 56 days ahead.
- **Proposals from the agent:**
  1. Dry run on a copy.
  2. `control.decide` returns invalid, ask or apply_undo.
  3. The student approves, by tap or by saying "confirm" within 20 s.
  4. The plan version is re-checked before applying.
  5. Proposals go stale after 7 days.
- **Why:** the agent can never change the plan directly. Code checks the plan, the student agrees, and every change can be undone.

## 15 Personalisation engine

- **Say:**
  - `sync_student` copies programme, semester, goals, grades, hours and CPI into CoreLoop.
  - Rapid-fire placement asks 3–8 questions from a pool of 40 and stops when the week-1 set is stable.
  - Claims such as "I know X" set priors only and never move theta (PRN-01).
  - You settings shape tone, language and effort.
  - Modality offers come only from the MOD-11 OFFERS table, inside the fit band.
- **Why:** what students say about themselves is useful as a starting point but is not proof. Only graded answers move mastery.
- **Not built:** the research-confidence formula.

## 16 Voice calls

- **Say:**
  - **Speech in:** Parakeet TDT 0.6B int8 runs in the browser and takes 0.37–0.76 s. Audio never leaves the device.
  - **Reflex line:** "Okay, one moment." plays at 65 ms.
  - **Speech out:** Supertonic 3 on CPU, with first audio in 0.40–0.67 s.
  - **Between sentences:** sentence n+1 is fetched while sentence n plays, so the gap is at most 53 ms.
  - **Tools:** voice uses the same 15 tools. A plan change is a pending action that needs "confirm" within 20 s.
  - **Code grammar:** "cancel", "stop" and "haan" are matched by code and never reach the model.
  - **Say by reference:** the voice can only say text the server has stored.
  - **Barge-in:** `/api/plux/heard` trims the stored reply to what the student actually heard.
- **Research pauses:** presearch runs beside the context build, so most graph retrieval hides inside the reflex window. A deeper pass shows "Searching your notes" on screen.
- **Honest gap:** there is about 2 s of silence after the reflex line while the model writes; reflex to reply measured 3.2–3.4 s. Nothing is spoken during a deeper pass.

## 17 Scale, caching and cost

- **Say:** the system is built and checked for one judge at a time. No load test has been run.
- **What lets it grow:**
  - All state lives in Postgres: threads, memory, plan, slots, cache and voice confirms. Any API process can serve any turn.
  - There are six caches: provider prefix, door answer cache, query-embedding LRU, seeded vectors, lesson scenes and speech clips.
- **Capacity arithmetic** (inputs are measured; this is not a load test):
  1. 1,000 students × 20 turns × 3 calls ≈ 60,000 calls a day.
  2. In a 3-hour peak that is about 5.6 calls a second.
  3. At about 2 s a call (assumed), about 11 calls are in flight.
  4. So 8 slots cover about 700 active students.
- **Cost:** $0.0052 a turn, which is about $0.10 per student-day.
- **Next levers:**
  - more slots
  - a second provider
  - job consumers with leases
  - HNSW when p95 shows the need
  - turning on the per-student cap
