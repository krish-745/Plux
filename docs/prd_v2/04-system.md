---
part: 04
title: The system
owner: tech-lead (architecture), product-lead (what it must do)
read_when: "You build the engine, the graph, the question bank, the agent, the model layer or the eval lab"
depth: "This part fixes what each system must do and the split between code and model, and keeps the canonical ids. How each is built (mechanism, interface, numbers, failure modes, evals) is in 04c to 04g; see §4.9."
---

# 4. The system

## 4.1 What code does and what the model does

The PS asks us to justify the split (§5). v2 keeps v0.2's rule, **the agent proposes, code checks, the student decides** (PRN-03), and sharpens it: **numbers, rules, answers and state belong to code; words, voice, character and judgement calls on open answers belong to the model.**

| Job | Code | Model | Why |
| --- | --- | --- | --- |
| Belief per micro-skill, proof, levels, review timing | All | None | Must be the same on every re-run (v0.2 NFR-05) |
| Plan: semesters, credits, prerequisites, offerings, weekly hours | All (CP-SAT planner, independent verifier) [built] | None | Every plan must be valid and checkable (PS §2.3) |
| Next step, change cards and their numbers | All | Writes the one-line reason, checked for numbers not in the facts [built] | Explanations must not invent |
| Fit band, CPI runway, readiness, oracle ceiling | All | None | Deterministic and explainable |
| Grading objective items | All [built] | None | "Answers are worked out by code" (v0.2 BRD-12) |
| Grading open answers (interviews, role plays, answer writing, vivas, say-back) | All: required points, structure checks, closeness of meaning to model answers, timed sub-questions with fixed answers, a fixed formula (`04i` §6) | Plays the interviewer or character; gives feedback after the score is set | Adobe's Q&A rules out LLM grading; the same answer must get the same mark (decided 2026-11-30, `04i`) |
| Writing Board scenes | Validator, component answers, cache, stock fallback | Writes the scene JSON | Variety needs a model; correctness needs code |
| Generating questions | Gates (§4.3) | Drafts items and distractors | The bank must grow; keys must be right |
| Conversation, Just talk, role plays, voice | Guard, lanes, tool permissions, validators, ledger (LLM_v2 §2) | Talks, picks tools | Character lives here |
| Memory | Gate, caps, supersede, student edits (LLM_v2 §8) | Proposes memories | The student owns their model (PRN-07) |

## 4.2 The engine

Today (MVP 1.1, `experiments/prototype_1/` behind `prototype/api/engine.py`) [built]:

- **Belief:** Beta grade buckets plus a hidden-Markov mastery probability with forgetting, and an Elo ability with item difficulty from a frozen calibration. Pure functions: the same events give the same state.
- **Proof rule:** preset `d017`: at least 3 checks, two passes on different items, the latest not a miss, Elo at least 0.85 (D017). D019 proposes a faster Elo step while the bank is thin.
- **Struggle:** wheel-spin, 10 tries without 3 right in a row (D017).
- **Reviews:** fixed ladder 1, 3, 7, 14, 30, 60, 120 days, at most 8 a week (D017).
- **Triggers:** admin edit, goal switch, student override, struggle, completed but unproven, proven, goal out of reach.
- **Planner:** CP-SAT with programme core and slots, odd and even offerings, prerequisites, credit caps, mutex pairs, and a minimal conflict set when nothing fits; an independent `verify.py`.

v2 asks the engine for more. Each is a requirement in `05`. **Mechanism: `04e`** (one model with two branches for Q-ENGINE, belief, practice units, evidence weights, levels, item selection, reviews, triggers, plan ordering).

| ID | Engine capability | Why |
| --- | --- | --- |
| ENG-01 | **Difficulty as a percentile within the skill**, from calibrated item difficulty, with a cold-start estimate for new items | Mastery levels (MOD-02) and the brief's "percentile-based difficulty" |
| ENG-02 | **Mastery by kind of evidence**: recall, apply, unseen, alone, timed, interleaved, spoken, written | Levels are defined by evidence type (MOD-01) |
| ENG-03 | **A richer event log**: every attempt with time to first action, time to answer, hint rungs, answer changes, confidence, swipe, skip, abandon point, energy tap, modality and language | PRN-09; the brief: "increase the number of data points" |
| ENG-04 | **Calibration triggers**: surprise detection (prediction error) re-checks a branch | LOOP-20 |
| ENG-05 | **Per-student pace and lesson size** from completion and drop-off history | LOOP-22 |
| ENG-06 | **Behaviour signals into the plan**: regularity, help-seeking, guessing and claim bias estimated from events, used to size steps and choose modalities, never shown as a label (v0.2 YOU-06) | The brief's "analyse the student's behaviour" |
| ENG-07 | **Triggers T8 to T11** from the engine review on `wbs/2.4`: slow but right, drifting away, exam coming, review due | Not built yet |
| ENG-08 | **Season-aware planning** (campus weather, OUT-12) | P1 |

## 4.3 The question bank

**The constraint that shapes v2.** About 4,900 questions exist across the graphs, **all still `proposed`, none checked by a person** [built, `kg/*/questions/`]. 917 of 1,583 CSE skills have no question. Of the topics a goal needs, 61% (software) and 64% (AI) have no quick question, and only about a quarter have the two different questions the proof rule asks for (D019). Mechanical has no gradable question; Founder and Design have none. **Daily problems, mocks, mastery levels and proof all draw on this bank, so its size and trust gate most of v2.**

Requirements (method in `research/02_knowledge_graph.md`; **mechanism: `04f`**, the family interface, the gates with thresholds, releases and cost):

- **QB-01 Item families with computed answers [new].** A template plus a small program that generates fresh values and computes the key (a tree insert, a SQL query on a seeded table, a probability, a contrast ratio). Infinite unseen variants, keys guaranteed by code. This is how the bank grows **without giving up the deterministic loop**.
- **QB-02 Generated items pass gates before any student sees them.** At minimum: the key is recomputed or independently solved; several model solvers agree; distractors are each wrong for a stated reason; no near-duplicate; mapped to a skill and a difficulty estimate; a human samples a share. Items that fail stay `proposed` and unused.
- **QB-03 Past papers first.** Institute past-paper questions (about half the bank) are the most trusted source and are labelled with their year (v0.2 LOOP-18).
- **QB-04 Coverage target for the demo goals:** at least 3 quick questions on **every** topic the deep goals need, before 29 Nov. D019 says to switch the proof rule back to plain bar + Elo at 60% coverage of 3 or more.
- **QB-05 Pre-generated answers are checked.** Every stored key, including old ones, goes through the same gates (the brief's OQ: "how can we ensure our answers are correct?"). A key that fails is retired, not fixed silently.
- **QB-06 Calibration from use.** Item difficulty moves with real and simulated answers; badly behaving items (everyone gets it right, or strong students fail it) are flagged in admin.

## 4.4 The knowledge graph

Facts [built]: plain Postgres tables queried with recursive SQL (D013); CSE 1,583 micro-skills in 402 topics (D018); ME as a second root sharing the first year (D014); Founder and Design as separate outside-only graphs, Design thin at 67 files (D016); Economics graph in progress (T029). Student-facing unit: three levels, course, topic, micro-skill; proof on micro-skills only (D018, proposed).

v2 requirements (method in `research/02_knowledge_graph.md`; practice units in `04e` §3, retrieval in `04d`):

- **KG-01 Merge skills until each card is worth teaching.** The brief: about 2,000 skills leave too few resources and questions each. The **student-facing card is the L2 topic** (3 to 8 micro-skills, D018); proof is computed on **practice units**, the smallest run of neighbouring micro-skills inside one topic holding 5 or more gradable questions (6 skills at most), because 67% of CSE leaves can't be proven alone today (`research/02` §4; Q-UNIT, which changes D018 point 6). Micro-skills stay in storage and on screen.
- **KG-02 A readiness report per goal and programme**: share of a goal's cards with a teaching source, a practice source, 3 or more questions, and a timestamped video segment. Shown in admin's Coverage view. Goals below a bar are declared "Supported", not "Deep" (`02` §2.3).
- **KG-03 Timestamped citations.** NPTEL and YouTube transcripts let Plux cite the exact minute. Rule of thumb: cite a timestamp when pointing at one idea inside a long lecture; cite the whole video when it is short or entirely on topic. Policy in `research/02`.
- **KG-04 New branches for v2 goals:** research skills (reading papers, technical writing, contacting faculty) for higher studies; UPSC optional-subject and general-studies outlines; an AI-native branch for every journey (AIR-01).
- **KG-06 Data first** (product lead, 2026-11-21). The graph answers first and the model words it: graph-first retrieval, the student's frontier in context, no claim without a graph fact, memories keyed by skill, and evals made from edges. All programmes share one code path. See `03e` §3 (DSY-01 to DSY-10).
- **KG-07 The tiers judges see** (product lead, 2026-11-29). In the report, schema and README the about **35 journey cards are the "skills"** (the list in `docs/product.md` Appendix A and `evals/students/cards.yaml`: 37 listed, about 35 after the two cuts in `ops/status.md`; frozen; the product lead may audit them), L2 topics are **"modules"** and L3 are **"micro-skills"**, shown as detail. This matches the guidelines' words (courses, modules, skills, exercises) without changing storage. **The list grows with the new deep goals**: the 37 cards cover Software, AI, Founder and Designer only, so **16 more were frozen by the product lead on 2026-11-29** (Quant 5, Designer 3 for UX research, accessibility and AX, Founder 1 for market sizing, UPSC 4, Higher studies 3; ids in `10` §10.1c and `evals/students/cards_deep_goals.yaml`, keyed to the T041 source map). That makes 53 listed, about 51 after the two cuts. Each skill gets a definition, a level scale and an anchor to an outside standard (ACM/IEEE CS2023 knowledge areas; ESCO skill URIs for job skills). Only the audited tier is called verified; micro-skills keep `proposed` and the report says so. Work: T034.
- **KG-08 Minors, open electives, academic rules and online credit as data** (top priority, product lead 2026-11-29; stream 3 with stream 4, T033). Today the graph has course types Core, DE, IDE and External only, and **0 minor rows and 0 rule rows**. Yet PER-01, DEMO-22 and a twin pair depend on a minor cut-off we have no source for, and the planner's credit cap is a placeholder (`max_credits_per_sem: 8`). The scraper on `wbs/3.2-site-scraper` and `wbs/6.1-integration` already extracts minor course lists, ordinance clauses (labelled credit_limit, minor_eligibility, online_credit, prerequisite) and course mode and type, each with source and date, but its output isn't in git. New tables: `minor`, `open_elective`, `rule` (each value with the quoted clause, page, `as_of` and `verified_by`), `online_course`, plus `mode`, `course_type`, `semester_offered`, a masked source locator and `as_of` on `course` (real URLs stay in the private manifest, `10` §10.1c). **If the institute publishes no CGPA cut-off for a minor, the row says "not published"**, and the student or admin enters it. The planner reads every limit from `rule`. Field list: T033.
- **KG-09 Campus and goal data, anonymised** (product lead, 2026-11-29). Collect faculty research areas, the incubation cell, clubs, competitions and the event calendar. Ship them with neutral labels ("Prof. A (machine learning)", "the entrepreneurship cell"), with the mapping kept private (`03g` §5). New goal graphs and branches: a quant goal node, a UX research and an AX branch for design, a numbers branch for founders, UPSC general studies, CSAT and optional outlines, and GATE CS mapped to the CSE graph. Work: T034.
- **KG-05 Faculty pages as seed data** for faculty matching (P14), public information only, no live fetch.

## 4.5 The agent

Plux's turn architecture is specified in `LLM_v2` ("Plux, live", supplied by the product lead, filed in `docs/prd_v2/llm_v2/`: §0 to §3 in `llm_v2_a.md`, §4 to §9 in `llm_v2_b.md`, §10 to §17 in `llm_v2_c.md`): one agent, one loop, at most twelve tools (raised from ten, AGT-02), lanes (main, side, system), a guard before the model, sentence-level validators after it, a ledger so no turn is half-applied, append-only compaction, our own memory with a gate, profile preferences turned into fixed sentences, plan changes by tier, a narrator with hard limits, and evals graded by code. **v2 adopts it as the base.** v2 adds the items below; **mechanism: `04c`** (lanes, the twelve tool contracts, the frontier block, the claim validator, the prompt layout, and the additive changes to LLM_v2 as A1 to A7):

- **AGT-01 More lanes:** `talk` (Just talk, more freedom, still no direct plan writes) and `roleplay` (a character with a brief, a rubric and its own voice; no plan tools).
- **AGT-02 Two new tools, and a ceiling of twelve** (product lead, 2026-11-21; the tech lead confirms the design, Q-TOOLS). `start_modality(kind, card)` starts a mock, an interview or a role play, which is how Plux opens Arena. `explain_path(card, direction)` returns the goal-to-card-to-skill path for "why is this here?" (YAP-03). Notebook edits stay on `propose_change` (§3.15 NB-05) by design. The twelve stay consolidated: a new tool needs an eval case that the existing ones can't pass.
- **AGT-03 Scenes as a tool output:** the Board generator is called as a structured-output call, not inside the chat loop.
- **AGT-04 Character:** Plux's persona sheet (name, humour, habits, the three tones and the mood table, `03b` §3.1) is a fixed block in the system prompt, versioned, and evaluated for consistency (`research/05`).
- **AGT-05 Disagree when it should.** An eval set of weak plans Plux must push back on (`research/01` §5).

## 4.6 Voice

Product requirements are in `03` §3.4 (VOX-01 to VOX-06). Constraints for the build: inside the compose project, no GPU, total images under 5 GB, models baked in at build time and passing with no network, permissive licences recorded, and every model call (including speech, where possible) routed through LiteLLM. LLM_v2 §12 picked a cascade with push-to-talk and a spike first; the v2 brief asks for a two-stream, realtime-like design. Choice, latency budget and fallback: `research/04_voice_tech_genui.md`; its call types, budgets and degraded mode sit with every other call in `04g`.

## 4.7 The model layer

**Mechanism: `04g`** (every call type with its default, caps, timeout, schema and fallback; latency and cost budgets; the egress allowlist; degraded modes).

- **LLM-01** Every model call goes through LiteLLM, configured by `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE` and `EMBEDDING_MODEL` (PS §5) [built]. No model names in code or image (I-503 found one in the image; to fix).
- **LLM-02** Default **GPT-5.6 Luna at low effort**, stated in the README and `.env.example` as the model we tuned on (judges' answer). Luna, Terra and Sol at none, low, medium and high are the benchmark grid. The evaluation uses **GPT 5.x models with a context window of at least 200K** (endterm guidelines), so every default and benchmark cell must be a GPT-5.x id; `gpt-6-luna` in the MVP's `.env.example` is wrong and is replaced. A start-up probe records each model's context window and hides any under 200K. Exact id strings still to confirm (`10` Q-MODEL).
- **LLM-03** **Model and effort per call type**, set in admin, overridable per request by the picker (MDL-01 to MDL-03) [built in part: `LLM_MODEL_BY_CALL` and effort per call].
- **LLM-04** **Tool calling, structured outputs, streaming, usage and cost per call**, through LiteLLM (LLM_v2 §15).
- **LLM-05** **MCP.** The brief wants MCP; LLM_v2 §15 ruled it out for the turn loop (it adds a process and a protocol for in-process tools). Recommendation (`research/04` §3.2): keep in-process tools for the student's turn, and add a **dev-only MCP server** inside compose, under a profile that is off by default, wrapping the admin and eval API, so Claude Code can hill-climb against the real system. It never runs in the judged build, so the egress test is unchanged (R-175, Q-MCP). Detail and the LiteLLM audit: `research/04_voice_tech_genui.md`.
- **LLM-06** Pin LiteLLM to a version the maintainers' advisory lists as safe, installed by hash (team memory: versions 1.82.7, 1.82.8 and 1.107.0 were compromised).
- **LLM-07** Langfuse traces model calls, evals and backend surfaces, **off unless keys are set, with no keys in the submission** (D015). The egress test runs with it off.

## 4.8 The admin page becomes an eval lab

MVP 1.1's admin is already strong [built]: an attention feed, per-student timelines, an onboarding funnel, a time machine with simulated behaviour, twin students (strong versus weak), ten situation presets, checks, cost and speed, coverage, data edits that re-plan, and a system page. The brief asks for more: **eval-centric, benchmarking, test sets the system hasn't seen, and a loop that improves the product, like a GAN but not one.**

- **EVL-01 A generator and a judge.** One side makes hard cases: new synthetic students, adversarial edits, tricky questions, injection attempts, held-out profiles. The other side runs the product on them and scores it by code (validity, oracle efficiency, calibration, determinism, latency, cost). Failures become new eval cases. This is the "GAN, but not a GAN" loop.
- **EVL-02 Held-out set.** The 30 held-out students (`02` §2.6) are used only for reporting, never for tuning.
- **EVL-03 Same-model baselines and the oracle ceiling** (`01` §1.7), runnable from admin.
- **EVL-04 Model grid.** Luna, Terra and Sol at each effort, per call type, with quality, latency and cost side by side. The winners become the per-call defaults (LLM-03).
- **EVL-05 Every lever editable**, every edit re-plans, and the change card names the edit (judges' answer).
- **EVL-06 Hill-climb ready.** Each eval has a bar; when a bar passes two runs in a row it rises (the team's eval ratchet). Claude Code can run the suite from the command line and through MCP.

Design of the cases, metrics and the benchmark plan: `research/03_engine_evals.md`. Each mechanism's eval and bar: `06` §6.9.

## 4.9 Where each mechanism lives

| Ids here | Mechanism | Part |
| --- | --- | --- |
| ENG-01 to ENG-08, KG-01 (units), DSY-06 | Belief, evidence, proof, levels, selection, reviews, triggers, plan order | `04e` |
| QB-01 to QB-06, DSY-07, DAT-07 | Families, generation queue, gates, trust, releases | `04f` |
| AGT-01 to AGT-05, DSY-02 to DSY-04 | Lanes, tools, frontier, claim validator, prompt layout | `04c` |
| KG-03, KG-06, DSY-01, DSY-05, `04b` B.4 step 2 | Graph-first retrieval, citations, memory by skill | `04d` |
| LLM-01 to LLM-07, §4.6 voice budgets, PRN-12 | Call types, budgets, cost, egress, degraded modes | `04g` |
| EVL-01 to EVL-06, DSY-08 | The eval for every mechanism | `06` §6.9 |
| All of the above | Tool schemas, the result shape, new tables, file paths | `04h` |

