---
id: prd-v2
title: "PRD v2: Plux"
version: 2.1-draft (round two: the Plux brief, 2026-11-19)
date: 2026-11-19
owner: product-lead
status: draft for the product lead's review
supersedes_when_agreed: docs/product.md v0.2 (kept as it is until this is agreed, D008)
submission: 2026-12-06
---

# PRD v2: Plux

**Plux** is the product and the agent (product lead, 2026-11-19). Version 2 of what we build. It does not start from zero. It keeps what v0.2 got right (proof as the currency, one next step, the agent proposes and code checks) and what MVP 1.1 already runs, and adds what the brief for v2 asks for: real mastery modalities, voice, a generative Board, a much bigger trusted question bank, an eval lab, a game layer that brings students back, a copy voice with character, a woman mentor with a real character, proactive to-dos found in the graphs, and a Board driven by tool calls.

**How to use this PRD in auto mode.** Pick a row from `05-requirements.md` (it names the part to read, the owner stream, the slice and the acceptance check). Read only that part. Write the check first, then build until it passes (the team's eval ratchet). Where this PRD and `docs/product.md` disagree, this PRD wins once the product lead agrees it; until then, flag the drift, never pick silently.

Internal document. Anything copied into a judge-facing file needs the `/humanizer` pass and `scripts/anonymity-check.sh`. Say "the institute", never its name. Interview facts appear only as counts and paraphrase.

Markers used everywhere:

- **[built]** runs today on MVP 1.1 (`origin/wbs/2.5-prototype-1-1`) or the design prototype (`origin/wbs/1.3-holo-card`).
- **[v0.2]** carried over from `docs/product.md` with the same requirement ID.
- **[new]** defined here for the first time.
- **[untested]** a number or claim nobody has measured. Each says how we would.
- **[proposal]** an idea of ours that goes beyond the brief. The product lead decides.

## Read this when

| File | Read it when | Requirement prefixes |
| --- | --- | --- |
| `01-problem-and-strategy.md` | You need the why: the problem, what students told us, the market, our thesis and moat, the north star | none |
| `02-scope-and-students.md` | You need what we declare to judges: programmes, goals, the ICP and segments, the students we build for, branch-to-goal fit | SCO, PER |
| `03-experience.md` | You build or review anything a student sees or hears | LOOP, MOD, MOCK, VOX, YAP, BRD, TRL, CPY, LANG, AIR, MDL, OUT, NB, NAV, EXM, YOU |
| `03d-rewards-and-comebacks.md` | You build or tune the daily deck, packs, points, the shop, chalk tiers, stamps, streaks or comebacks | DLY, PACK, ECO, WHEN, CMB |
| `03c-day-to-day-and-loops.md` | You need how a student uses Plux day to day and in the first month, or the product, retention and growth loops | CLS, REM, BUD, CAP, CHT (REM-02 is in `03d`) |
| `03b-plux.md` | You write anything Plux says, design her avatar or voice, or build the persona, abuse or dependence evals | PLX, MOOD |
| `03e-data-first.md` | You build or review anything that shows, retrieves, reasons over or is tested against the graph: cards, the plan, Plux's lines, retrieval, tools, memory, question generation or evals | DAT, DSY |
| `03f-plux-knows-you.md` | You build or review what Plux remembers, recalls or brings up later: the student model, memory writes, the semester arc, follow-ups, the session-start line, the What Plux knows view, forget, or the continuity, no-creep and forget evals | KNW |
| `03g-studio-and-deep-goals.md` | You build or grade work a multiple-choice question can't test (Studio: Canvas, Pad, Sheet, Talk, Game; modalities M12 to M23), or you need what makes Quant, Designer, Founder, UPSC and higher studies deep, or how campus data stays anonymous | STU |
| `04-system.md` | You build the engine, the graph, the question bank, the agent, the model layer or the eval lab | ENG, KG, QB, AGT, LLM, EVL |
| `04b-board-tools-and-todos.md` | You build the Board's tool calls and pointer, retrieval, or Plux's proactive to-dos | BT, L, TODO |
| `04c-agent-and-tools.md` | You build Plux's turn loop, a lane, one of the twelve tools, the frontier block, the claim validator or the prompt layout | (AGT, DSY mechanisms) |
| `04d-retrieval-and-memory.md` | You build how Plux finds and cites material, grounds a to-do, or stores and recalls memories by skill | (KG-03, KG-06, DSY mechanisms) |
| `04e-engine-and-learning-math.md` | You build or tune belief, evidence weights, proof, levels, practice units, reviews, item selection, triggers or plan order | (ENG mechanisms) |
| `04f-question-bank-pipeline.md` | You add, generate, check, release or calibrate questions, or write an item family | (QB mechanisms) |
| `04h-contracts.md` | You code against a tool schema, a result shape, a new table or a file path named in `04c` to `04g` | (contracts) |
| `04g-runtime-budgets-and-egress.md` | You add a model call, set a budget or timeout, add a service, or check what happens when something is down | (LLM mechanisms) |
| [04i-endterm-agent-memory-context.md](04i-endterm-agent-memory-context.md) | You build the agent, context, memory, fallbacks or open-answer marking | (AGT, LLM mechanisms) |
| `05-requirements.md` | You pick work: the P0 register, ranked, with an acceptance check a judge could run | R |
| `05b-requirements-p1-p2.md` | The P1 and P2 register | R |
| `05c-requirements-tech.md` | The tech-mechanism rows, R-246 on (P1, with the P0 ones noted in `05`) | R |
| `05d-requirements-endterm.md` | Rows from the endterm guidelines, R-340 to R-378 (P1, 2026-11-29) | R |
| `06-measures-and-evals.md` | You write a metric, an eval or a benchmark | M |
| `07-rubric-and-demo.md` | You check rubric coverage, script the demo or rehearse a judge's session | JDG, DEMO |
| `08-tradeoffs-and-risks.md` | You weigh a trade-off or a risk | none |
| `09-v1-to-v2-and-build.md` | You need what changes from v1, what we reuse, and the build order to 6 Dec | none |
| `10-decisions-and-questions.md` | You need the answer we picked for each open question, the drift we found, and what we still need from the product lead | none |
| `10b-decisions-2026-12-02.md` | You need the product lead's 2 Dec calls: the PS audit's approved changes and the settled product questions | none |
| `llm_v2/` | The Plux turn spec ("LLM_v2"): streaming, lanes, guard, validators, ledger, side questions, compaction, context budget, memory, preferences, plan edits, narrator, voice, onboarding, evals. Cited as "LLM_v2 §N": §0 to §3 in part a, §4 to §9 in b, §10 to §17 in c | none |
| `research/` | Deep research behind each part, written by five research threads. Their requirement IDs are cited as `res01:USR-05` and so on | none |

## The product in one paragraph

A buddy for engineering students at one institute. It knows two things a general chatbot does not: **the institute** (its courses, rules, calendar and past papers) and **what this student has actually proven**. It turns a goal (a software job, an MS abroad, the civil services, a startup) into a route through the student's own degree plus open resources from its own catalogue, scaffolds each step on an interactive Board or by voice and links the learning material to its source, checks skills with the kind of test the goal itself will use (a timed set, a mock interview, a role play, an answer-writing drill), and changes the plan when the evidence changes. It is playful like the best learning games, and honest in the way a good senior is. It advises and checks; it is not a content library (organisers: "not a learning app").

## What is new in v2, in twelve lines

1. **Every goal gets its own way to prove things.** Timed mocks, voice mock interviews, role plays, answer writing, project vivas. Not every student gets every one (`03` §3.3).
2. **Voice is a first-class way in.** Voice is back in scope. The speech models and what ships in the image are open (Voice-1, supersedes E14; `03` §3.4).
3. **"Just talk" mode** for students with no goal yet, or thinking of switching (`03` §3.5).
4. **The Board generates lessons for any card** as a list of tool calls (`board_write`, `board_draw`, `board_zoom`, `board_point`, focus tags for the pointer), inside a component library whose answers code computes (`03` §3.6, `04b` Part A).
5. **Daily cards and timed packs.** Swipe revision, one hard problem a day, and packs that open on a schedule (`03d` §1).
6. **The goal trail.** A top-to-bottom trail that ends in a trophy, with an easter egg past it (`03` §3.8).
7. **Mastery has levels** a student can see and climb: Beginner, Intermediate, Advanced (`03` §3.2).
8. **A question bank that grows safely.** Item families whose answers code computes, plus generated items that pass gates before any student sees them (`04` §4.3).
9. **The admin page becomes an eval lab.** Hidden test students, adversarial profiles, model-against-model runs, results in Langfuse (`04` §4.8).
10. **A model and effort picker**, with GPT-5.6 Terra as the backend default (E10, `03` §3.12).
11. **Plux, a woman mentor with a character**: who she is, why she helps, her moods, her limits (`03b-plux.md`).
12. **Plux finds things for you to do outside the product** (a lecture moment, a professor, a hackathon, an exam booking), grounded in the graphs and seed data, and checks them when you come back (`04b` Part B).

## Principles

v0.2's eight principles stay (PRN-01 to PRN-08, `docs/product.md` §2). Two are amended and four are added. Amendments need the product lead's yes (`10-decisions-and-questions.md`, Q-PRN).

| ID | Principle | Change |
| --- | --- | --- |
| PRN-01 | Proof over claims | Kept |
| PRN-02 | The institute is the ground | Kept |
| PRN-03 | The agent proposes, code checks, the student decides | Kept. Also binds voice: a spoken turn goes through the same checks as a typed one |
| PRN-04 | Explore first, converge on evidence | Kept. "Just talk" mode is its front door |
| PRN-05 | One next step | Kept |
| PRN-06 | Help is free | **Kept, against our internal brief's "points buy hints"** (not an Adobe rule). Hints stay free and lower evidence strength. Points buy other things (`03d` §2) |
| PRN-07 | Show the model | Kept |
| PRN-08 | No guilt | **Amended to "Playful, never guilty".** Humour, character and cheeky reminders are in. Shame, fake urgency and punishment stay out (`03` §3.10) |
| PRN-09 | **Every action is a data point** [new] | We log before we model. Every attempt, hint, pause, swipe, skip and spoken turn becomes an event with a time and a source |
| PRN-10 | **No two journeys feel the same** [new] | Modalities, pace, session length, language and voice differ by goal and by student |
| PRN-11 | **Honest about AI** [new] | When a student fears AI will take their job, we answer with evidence and a plan, never hype or false comfort (`03` §3.11) |
| PRN-12 | **Works when the model doesn't** [new] | Home, plans, checks and grading never wait on a model. Every model surface has a code-led fallback |

## Vocabulary changes

v0.2's glossary stands (`docs/product.md` §3). New or changed words:

| Word | Meaning |
| --- | --- |
| **Skill card** | Now one L2 topic in the graph (D018): 3 to 8 micro-skills a student can name. Proof is computed per **practice unit** (neighbouring micro-skills sharing 5 or more gradable questions) while the bank is thin, if Q-UNIT is agreed; micro-skills stay visible |
| **Mastery level** | Beginner, Intermediate or Advanced on a card. Set by the kind of evidence, not the count (`03` §3.2) |
| **Modality** | A way to prove something: quick check, timed set, mock test, voice mock interview, role play, answer writing, project viva, say-back |
| **Daily deck** | The day's swipe cards: reviews due, one daily problem, and sometimes an insider tip or a challenge |
| **Pack** | A bundle of cards that opens on a schedule (bronze every 3 days, silver every 7, gold every 30) |
| **The trail** | The goal plan drawn top to bottom, ending in a trophy |
| **Just talk** | The goal-free conversation mode, by voice or text |
| **Eval lab** | The admin area where hidden students, edits and models are run against the product and scored |
