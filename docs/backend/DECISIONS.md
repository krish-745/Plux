# Backend decisions register

**Frozen v1.0, 1 Dec 2026 (tech lead).** Every backend decision in one place, with who made it and where it came from.
[ARCHITECTURE.md](ARCHITECTURE.md) is built from this list, and [PLAN.md](PLAN.md) builds it. A change after the freeze
gets a dated row in §6, signed off by the tech lead, and the other two files follow.

Status words: **decided** (an owner said yes), **default** (set at the freeze from evidence, overturn by a §6 row),
**open** (needs the named owner; the plan says what happens until then), **later** (agreed to wait).

## 1. Decided tonight (tech lead, 1 Dec, evening)

| # | Decision | Notes |
| --- | --- | --- |
| N1 | **`wbs/6.4-unified-backend` is the one backend base.** Every lane merges into it: tech-1's `ground()`, tech-2's engine2 shadow, tech-3's Plux v2, tech-pm's evals and fixes from `wbs/2.5-prototype-1-1` | The two split on 30 Nov at `f8643633`; 75 backend files changed on both sides |
| N2 | **Plux v2 replaces the Professor.** It reuses 6.4's model door, memory, context, threads, proposals, retrieval and engine bridge as libraries. The Professor stays only until Plux passes the cut-over gate (ARCHITECTURE §4.9), then is retired | tech-3 builds it (T050); the tech lead owns stream 6 and signs the gate |
| N3 | **Board runtime (04b), proactive to-dos, talk and role-play lanes, and Studio grading come later,** once the core build is good. Not cut: scheduled as phase L in PLAN.md | Product lead keeps the say on scope (D008) |
| N4 | Key spend allowed: the memory calibration (under a cent) and the LiteLLM tune plan (about $2 to $5, [untested]). **Live eval runs are not approved;** ask first | |
| N5 | Engine: keep the current deterministic engine (`experiments/prototype_1_3`), not Prototype 2 | Earlier tonight |
| N6 | Chat tables: `p1_*`. The Professor lab's `student_*` tables are not ported (`docs/architecture/professor-conversation/01-gaps-and-foundations.md`) | Earlier tonight |
| N7 | Demo goals as PRD v2 sets them (`02` §2.3, `03g`) | Earlier tonight |
| N8 | Missing course notes: teammates write them in their own sessions | Earlier tonight |
| N9 | Milestone scheduling (projects, internships, exam timelines): later | Earlier tonight |
| N10 | Memory search: decided by the offline switch-on test. Result: meaning match plus stemmed word match wins; stemmed word match ships now, meaning match turns on after the calibration (N4) | `docs/backend/report-2026-12-01.md` |

## 2. Decided earlier (in force)

| # | Decision | Who, when | Source |
| --- | --- | --- | --- |
| E1 | The model proposes, code checks, the student decides. Plans, mastery, grades, keys and rules are code | Both leads, v0.2 | PRD v2 `04` §4.1 (PRN-03) |
| E2 | One agent with tools (not a fixed workflow), guard before the model, lanes picked by code, a bounded tool loop (see §6 Loop-1), fixed routes for "what next / why is this here / show my plan" | Tech lead, 30 Nov | `04i` §1 |
| E3 | One validator module for every model output, and a turn ledger (a turn's writes commit together) | Tech lead, 30 Nov | `04i` §1 |
| E4 | Context: 50K ceiling, about 35K recent turns word for word, fold in about 10K chunks; facts read fresh from the database every call; fixed block order, stable parts first | Tech lead, 30 Nov | `04i` §2 (overrides `04c` §5's 8,000) |
| E5 | Sessions close after 2 h idle; a sweep about every 10 min closes them and writes their notes | Tech lead, 30 Nov | `04i` §2 |
| E6 | Memory saved on the turn (rules plus a "worth remembering" check after the reply), up to 5 saves a turn, summary as a checked form of about 2K tokens, plan read-only to the model | Tech lead, 30 Nov | `04i` §3 |
| E7 | LLM trouble: timeout per call type, 2 retries with backoff on 429, a concurrency limit counted in Postgres, a fallback reply everywhere, a start-up probe of model features | Tech lead, 30 Nov | `04i` §4 |
| E8 | Open answers are marked by a fixed code recipe; the model only plays the character and gives feedback after the score is set | Tech lead, 30 Nov | `04i` §6 (replaces `04e` §9) |
| E9 | One Postgres 16 + pgvector database `funda`: `public` (graph `kg_*`, app `p1_*`, question bank), `engine`, `llm`. No Redis, no queue service | Tech lead, 30 Nov | `docs/backend/status.md` |
| E10 | Model `openrouter/openai/gpt-5.6-terra` through LiteLLM 1.109.1; embeddings `text-embedding-3-large` at 768, stored as `halfvec`, keyed by the plain model name | Tech lead, 30 Nov; product lead 29 Nov (768, GPT 5.x) | `status.md`, `10` §10.1c |
| E11 | The knowledge graph is plain Postgres tables queried with recursive SQL, no Apache AGE | tech-1, agreed | D013 |
| E12 | Langfuse tracing in development only, off unless keys are set | Both leads | D015 |
| E13 | Images under 5 GB; the database volume doesn't count; amd64 and arm64 builds | Organisers; product lead 29 Nov | D003, `10` §10.1c |
| E14 | ~~Voice is deferred: no work on the voice container or speech models until the tech lead brings it back~~ Replaced by §6 Voice-1 (2 Dec): voice is back in scope | Tech lead, 1 Dec | HANDOFF.md |
| E15 | A judge may change course data at runtime through the admin course-change pipeline (6.5): checks, preview, apply, revert, re-embed | Tech lead, 30 Nov | `docs/architecture/course-data-pipeline/README.md` |
| E16 | Graph-first retrieval: the student's words resolve to graph nodes first, material comes through edges, hybrid search ranks inside that set | Product lead delegated, 21 Nov | `04d` (DSY-01) |
| E17 | Tool ceiling 12; tools are strict schemas; write tools are removed on untrusted turns | Product lead, 21 Nov | `10` §10.1, `04c` §7 |
| E18 | Never push, merge into a shared branch, or push a checkpoint without the tech lead's yes, each time. No `Co-Authored-By` lines; commits end with `(tech lead)` or a handle | Tech lead | main's CLAUDE.md, `docs/anonymity.md` |

## 3. Defaults set at the freeze (overturn with a §6 row)

| # | Default | Why | Overturn if |
| --- | --- | --- | --- |
| F1 | One chat model for every call type (`gpt-5.6-terra`); effort and token cap per call type come from the tune plan. The model picker (MDL-01, Luna/Terra/Sol) shows only models the start-up probe passed | Only Terra has been run; the probe now turns off what a model can't do | The tune plan shows a cheaper model holds quality on a call type |
| F2 | Daily cap: the door's `LLM_DAILY_CAP` (500 calls a day) and `LLM_STUDENT_DAILY_CAP=0`. `04g` §3's 300,000 tokens per student is not built | `04i` §4 is newer; a judging session must never hit a cap | The tune plan measures cost per student-day |
| F3 | Message-embedding wait: one setting, `EMBED_TIMEOUT_MS`, default 2,500 ms, for memory and graph search alike (tech-1's 0.6 s, `04d`'s 1 s and 6.4's 2.5 s become one) | Measured on OpenRouter at 768: p50 0.76 s, p90 0.94 s, spikes 2 to 4 s; below about 1 s many turns fall back to words | The tune plan sets it from turn latency |
| F4 | The live proof rule is the engine's current one (D017). D019 stays open and is not in this build (see §6 Proof-1, Proof-2) | N5 keeps the current engine | tech-2 and the tech lead settle D019 |
| F5 | engine2 (Prototype 2) runs only in shadow, off by default (`ENGINE2_SHADOW=0`), read only by the admin lab. It never feeds a student screen or the plan | N5 | — |
| F6 | One students table: `engine.students`. Plux reads the profile through the engine bridge (`World.profile`) | The one-day plan's "Professor rule"; N1 | — |
| F7 | Plux's 12 tools are `04h` §3's list. 6.4's `check_change` and `look_up` stay as code functions the tools call, not as tools | Ceiling 12 (E17) | — |
| F8 | Student note uploads (`notes-and-course-pipeline-plan.md`) are out of this build | Not decided before; no owner; not a PS hard requirement | The product lead asks for it |
| F9 | Job worker: one in-process worker thread, as today. 4 to 8 workers and a pool are later | One judge at a time; jobs are small | Load test shows a queue |
| F10 | ~~`p1_course_changes` survives a reset on purpose; reset restores everything else, including the `engine` and `llm` schemas and memory seed~~ Replaced by §6 Reset-1 (2 Dec): reset returns everything to the initial seed, course changes included | 6.5's design; PS asks reset to restore seed data | — |
| F11 | Feature freeze at the end of 4 Dec; 5 Dec hardening only; 6 Dec submission. Phase L items start only if the core gate (PLAN §3) is green by noon 4 Dec | `09` S4 had freeze from 3 Dec; tonight's build moved it | Tech lead |

## 4. Open (owner, and what the build does meanwhile)

| # | Question | Owner | Meanwhile |
| --- | --- | --- | --- |
| O1 | D009 names Alembic as the one migration chain; the running backend uses SQL migrations (`kb/migrations`) and module `SCHEMA` strings. Update D009, or move to Alembic | Tech lead with tech-pm (stream 7 owner per D009) | Keep the SQL migrations; don't delete the Alembic set |
| O2 | Adobe case 8: is "no valid plan" read as the one-day plan's `blocked` reply (rule plus nearest)? | tech-pm | Build `blocked` with rule and nearest (04h §2) |
| O3 | T033 owner (minors, open electives, academic rules as sourced tables); blocks Adobe cases 2 and 3 | tech-pm to assign (tech-3 in the plan, "no active owner" in T057) | Cases 2 and 3 show "not published" for missing rules |
| O4 | T045: the Advanced level conflict | Tech lead | Levels as `04e` §5-6 |
| O5 | Whether the old `Co-Authored-By` commits on main are rewritten before submission (T003) | Tech lead | Anonymity check fails on old history until then |
| O6 | Q-EDGES / G-EDGE: the graph edges `explain_path` walks back along | tech-1 | `explain_path` back path returns `gated` (04c) |
| O7 | Q-CLAIM: the claim validator's lexicon and stop list | Tech lead with tech-3 | tech-3 proposes in T050; tech lead signs |
| O8 | Notes coverage: which courses get notes first (R1: 10 of 364 CS courses) | Product lead and tech lead | Answers say "no notes yet for this course" |
| O9 | Who rotates the OpenRouter key that was pasted in chat (status.md §7) | Tech lead | Rotate before the submission push |

## 5. Later (agreed to wait)

Board command runtime and its lints (`04b` A), proactive to-dos (`04b` B), talk and role-play lanes, Studio and the
deep-goal open-work grading, milestone scheduling, voice, student note uploads, 4 to 8 job workers, the dev MCP
server, PPR, LLM rerank (measured worse on 30 Nov).

## 6. Changes after the freeze

| Date | Change | Signed |
| --- | --- | --- |
| 1 Dec, night | **The turn is not one chain.** Every message pays only for the guard and "pick a path" (code); then it runs one of five paths: A tap (0 AI calls), B fixed question (0-1), C learn (1), D change or unclear (1-4, the only path with the tool loop and the ledger), E side or small talk (1). Rule-based path picking replaces the separate lane step, fixed routes and the routing model call; anything unclear goes to D, whose AI works out the meaning. ARCHITECTURE §4.1-4.2, PLAN B-2a.2-3, `diagrams/` updated | Tech lead |
| 2 Dec | **Memory search is final: meaning + stemmed word match** (confirms N10). It passed the switch-on rule on all three local models (reworded + Hinglish recall 0.51 today → 0.81 to 0.84; same-words 1.00; off-topic noise 0.63 of 3). It becomes the default only after the production calibration passes the same rule (PLAN B-2d.1 to 2d.2); if it fails, stemmed word match ships and meaning match stays an option | Tech lead |
| 2 Dec | **Meaning + stemmed word match is on.** Production calibration on `text-embedding-3-large@768` passed: reworded + Hinglish recall 0.975 (held-out 1.00), same-words 1.00, noise unchanged; safety rows 0 in both modes. Settings: `MEMORY_SIM_FLOOR=0.35`, `MEMORY_DUP_COS=0.65`. **Memory waits at most 150 ms for the message vector (`MEMORY_WAIT_MS`), then uses stemmed word match for that turn**, so the v2 §9 latency bar holds (the embedding is 0.68 s p50; kb note search keeps its full wait and shares the vector). `report-2026-12-01.md`, "Update, 2 Dec" | Tech lead |
| 2 Dec | **T010 EXP P2 (facts from conversation) settled as E6, as built:** rules + "worth remembering" on the turn, plus summary candidates at fold and close. Together: recall 1.00, no false facts on 24 synthetic chats (turn alone 0.82, session end alone 1.00 with one "what if" leak; the model on every message 0.96 with 2 false facts at 2.6× the calls). `ops/insights/I-601` | Tech lead |
| 2 Dec | **T010 EXP P3 ("why" text) settled as built:** code template + one model reason sentence + the claim check. On 20 real plan changes the model invented nothing (40 of 40 pass); the check stays as the safety net. Free text read more specific; a fact-based opener for the template is the cheap next step. `ops/insights/I-603` | Tech lead |
| 2 Dec | **T010 EXP A5 (teaching approach): baseline (fixed), no clear winner.** Not run: no approach set or bandit exists, and only real students can show learning. Revisit with usage logs. `ops/insights/I-605` | Tech lead |
| 2 Dec | **T010 EXP P1 (context per call) settled as E4, as built:** recent turns word for word + running summary. Correct 0.94, 25/25 on changed facts, no stale answers, at 40% of full history's tokens; a memory card alone scored 0.50 with 8 stale answers. Found: a student's stated update of a numbered fact waits as a proposed row, so the card keeps the old value until confirmed (memory backlog). `ops/insights/I-602` | Tech lead |
| 2 Dec | **T010 EXP M1 (open-answer grading) settled: code only, E8 stands.** The code recipe is 100% stable but scored correct answers in other words 0.00-0.25, and stuffing reaches the mid band (cap 0.4). The rubric option (the model ticks points, code scores; 94% stable, 0.83 in band) was weighed and not taken: no model in grading. Follow-ups for the recipe: more accepted phrasings per required point, and the stuffing cap below the low band; agreement with 20-30 team-marked answers per kind still to check. `ops/insights/I-604` | Tech lead |
| 2 Dec | **Merge-1: `wbs/6.4-unified-backend` takes `codex/prd-v2-eval-stack`** (merge `4acbef08`) and stays the one base (confirms N1). The codex branches and `wbs/2.5-prototype-1-1` are no longer integration bases. Record: `merge-audit-codex-2026-12-02.md` | Tech lead |
| 2 Dec | **Merge-2: one engine, `experiments/prototype_1_3`** (confirms N5). codex's `experiments/prototype_1` fixes are ported into it, and every runtime, test and eval import points there. `experiments/prototype_1` is a legacy copy: nothing may import it, and it can be deleted after the merge gate | Tech lead |
| 2 Dec | **Merge-3: the live proof preset stays `d017`** (F4). codex's `d019` default is not taken: its replays failed the false-Proven bar. D019 stays open with the tech lead and tech-2 | Tech lead |
| 2 Dec | **Merge-4: the engine2 shadow on submit is off by default**, on only with `ENGINE2_SHADOW=1` (confirms F5). The engine2 and levers routes ship for the admin lab and the Adobe cases | Tech lead |
| 2 Dec | **Merge-5: a goal change from a tap goes through `_ui_change`** (change log, undo, memory "Still true?"). A goal that no valid plan meets returns the blocked answer (rule plus nearest), not an error. Part of O2 | Tech lead |
| 2 Dec | **Merge-6: the student web app keeps 6.4's pages** (copilot hooks, memory panel, speech card). codex's restyle of the plan, You and shell screens is deferred to the frontend owner | Tech lead |
| 2 Dec | ~~Merge-7~~ (replaced by Merge-8 for the drafts, Merge-9 for the branches) **Merge-7: `codex/prd-v2-learning-loop`'s unreviewed question drafts stay out of the shipped bank** until a person reviews them. The rest of that branch, plus `codex/prd-v2-source-intake`, `codex/prd-v2-delivery-tracker` and `codex/team-ops-branch-discovery`, are not merged: each needs its own yes (PLAN B-1.10) | Tech lead |
| 2 Dec | **Reset-1: a reset returns the whole system to the initial seed.** Admin edits (courses, profiles, scores), `p1_course_changes` included, user history, plans, chats and memory are cleared, and every seeded row is reloaded. Replaces F10. A replay of course changes, if the admin lab wants one, is its own action, never part of reset (T153) | Organisers' answer, 2 Dec (`docs/organiser-answers.md`): "Admin changes, user history and conversation history are all cleared"; PRD `10b` P7 | Tech lead |
| 2 Dec | **Voice-1: voice is back in scope; E14 no longer holds.** Which speech models ship, and what is bundled in the image, is still being decided: image size and token cost are being measured. Until that row lands, the speech work on `wbs/3.1-kb-ingest` and the voice plan are the inputs | Organisers allow an open-source speech model inside the image (counts toward 5 GB) | Tech lead |
| 2 Dec | **Merge-8: machine-checked generated questions enter the bank, tagged unreviewed.** A generated question whose key is computed by code and that passed the shape, grading, skill-tag and graph checks ships with `source = 'generated'` and `trust = 'machine-checked'` (already in `PROOF_TRUST`), so selection and proof serve it like a reviewed one. A person reviews them later and moves the trust up. Replaces Merge-7's hold | Tech lead's call, 2 Dec | Tech lead |
| 2 Dec | **Merge-9: the four codex branches Merge-1 left out are merged** on their own branch first, landing on the base after the merge-gate tests (`codex/prd-v2-source-intake`, `codex/prd-v2-delivery-tracker`, `codex/team-ops-branch-discovery`, `codex/prd-v2-learning-loop`) on `wbs/6.4-merge-codex-rest`. Ops-file conflicts took main's copy (main's ops tree is the live register). Closes B-1.10 | Tech lead's call, 2 Dec | Tech lead |
| 2 Dec | **Loop-1: the tool loop keeps today's limit for now**: at most 4 model calls per turn (3 tool rounds, then a forced reply) and 5 tool calls. The loop already stops as soon as the model answers without asking for a tool, so the limit is a ceiling, not a target. The final number comes from measurement (PLAN B-2d.7): calls per turn on real model runs, then a ceiling just above what real turns use, plus a time budget and a repeat guard if the data supports them. Replaces E2's "at most 4 tool rounds" | Tech lead's call, 2 Dec | Tech lead |
| 2 Dec | **Proof-1: the Proven line stays at a skill score of 0.85** (`ELO_PROVEN`, D017; `d017` stays the live preset). The score is the chance the student answers a typical question on the topic correctly; it runs 0 to 1, starts at 0.5, and is not capped at 0.85. Proven also needs right answers on 2 different questions and a latest answer that isn't wrong, and it can fade at review | Tech lead's call, 2 Dec | Tech lead |
| 2 Dec | **Proof-2: the proof rule becomes flexible.** An uncertainty-aware rule (Proven once we are confident enough in the score, so a consistent student proves sooner and an erratic one needs more evidence) is the direction. Order: simulator comparison against `d017` (PLAN B-2c.5), then a new `proof_rule` value in the engine, then a preset switch only if it keeps false-Proven at `d017`'s level. Settles D019's direction | Tech lead's call, 2 Dec | Tech lead and tech-2 |
| 3 Dec | **Loop-2: the tool loop stays at 4 model calls per turn (3 tool rounds, then the reply) and 5 tool calls; final.** Measured on 88 real turns with the cap raised to 10 (`evals/tool_rounds/`): no turn used more than 4, none repeated a tool, mean 0.95 calls. Settles Loop-1 and PLAN B-2d.7. A per-turn time limit (slowest plan change 15 s) stays open | Tech lead's call, 3 Dec | Tech lead |
| 3 Dec | **Proof-3: the flexible proof rule goes live at the middle setting.** Proven = right on 2 different questions, latest answer not a miss, and the low end of the score's 90% confidence band at least 0.75 (`confident_elo`, `CONF_Z = 1.28`, `CONF_BAR = 0.75`). Simulated: 0.1% wrong proofs, about 5 fewer checks on known topics, about 25% fewer topics proven than `d017`. `d017` stays one switch away; it comes back if any eval shows false Proven above 1%. Replaces Proof-1's fixed 0.85 line and settles D019. Plan: `docs/backend/plan-flexible-proof-2026-12-03.md` | Tech lead's call, 3 Dec | Tech lead; tech-2 reviews |
