# The Professor's conversation layer: plan

Status: **proposal, 2026-11-17, not committed.** It crosses streams 2 (prototype, evals, architecture docs), 6 (the Professor) and 1 (screens). It needs a yes from the tech lead, tech-pm and the product lead before a branch is opened.

"PRD.md" in the brief was read as `docs/product.md` and its parts in `docs/product/` on main; "PS.md" as `docs/PS.md` with `docs/ps-checklist.md`.

It answers five research questions (side questions, sessions, memory, a student-set system prompt, context window management) and a follow-up brief (our own memory design, boards as sessions, open-source references, 2026 agent practice, agent surfaces for onboarding, speech and plan edits, and what LiteLLM gives us). It is written so that a coding agent can build each step without making a design decision.

## How to read it

| Part | File | Read it when |
| --- | --- | --- |
| 1 | `01-gaps-and-foundations.md` | First. Which codebase to build in, what exists, the PS and PRD gap matrix, the rules every step follows |
| 2 | `02-threads-asides-context.md` | You build sessions, `/btw`, page awareness, the context budget, compaction, streaming, the door changes or the jobs table |
| 3 | `03-memory-and-instructions.md` | You build long-term memory, Forget, the You panel, or the student's standing instructions |
| 4 | `04-agent-proposals-onboarding.md` | You build the tool loop, stored plan-change proposals, the onboarding guide, or unprompted lines |
| 5 | `05-speech.md` | Before any speech work. It opens with a decision the leads must make |
| 6 | `06-litellm-and-references.md` | You are about to hand-write something LiteLLM may already do, or you want the source of a design choice |
| 7 | `07-build-order-and-evals.md` | You pick up a work package. Files, the check to write first, done-when, eval bars, risks |

Evidence tags used throughout: **[code]** read in a branch snapshot; **[pkg]** found in an installed LiteLLM 1.108.4 (the app pins 1.109.1); **[docs]** from vendor docs or a paper through a reading agent, to be opened before coding against it.

## The five questions, answered in one screen

**1. Side questions (`/btw`).** In Claude Code a side question sees the whole conversation, has no tools, can run while the main turn works, and never enters the history. Ours does the same with one difference: it is stored, as turns of `kind='aside'` on the same thread, which the main context, the summary and the turn counter never read. Code decides what is an aside (an explicit `/btw`, or any dock message while a lesson or practice question is open), and code builds the "Back to question 3 of 5" button. The MVP already answers side questions well; what it lacks is keeping them out of the main thread. Part 2 §2.4.

**2. Sessions, pages, long sessions.** A session becomes a real row, a thread. One open dock thread per student, shared by every screen, and one thread per board. The page is sent with each turn as data, validated against records, and placed at the end of the prompt. A dock thread closes after six idle hours or when the student's simulated clock moves half a day; closing writes a session note and extracts memories. Long threads are compacted after the reply, per thread, into a summary with fixed headings, while the newest 3,000 tokens stay word for word. Raw turns are never deleted. Goal, constraints, plan and evidence are rebuilt from records on every turn, so no summary can lose them. Part 2 §2.2 to §2.6.

**3. Memory.** Our own, in Postgres, no framework. Six layers, of which three already exist as systems of record (profile and evidence, plan history, behaviour patterns). The new ones are typed memories (four types, an index in every prompt, bodies fetched three at a time), session notes, and standing instructions. Writes happen when the student asks or in the background at compaction and close, always through one code gate that refuses identifiers, grades, sensitive topics, labels and commands. An inferred memory never overrides something the student said. Updates supersede; Forget removes the fact from memory, context, summaries and the call log. Part 3.

**4. The student's own system prompt.** The student sets style, never rules: tone, depth, kind of example, language, and a 600-character note. It sits in its own block under a line that says what style cannot change (truth, proof, the hint order, open questions, plan rules). Checked when saved and tested with hostile notes. Part 3 §3.9.

**5. Context window management.** One fixed order (rules, style, student card, memory index, summary, recent turns, then this turn's facts), a budget computed from the model's window, a cap per section, and a fixed shrink order that never cuts the PS's "must never be lost" list. Token counts are an estimate corrected from real usage, because the library's tokenizer can need a download. Every call logs tokens per section, which becomes the table the PS asks for. Part 2 §2.1 and §2.5.

## What the brief added

| Ask | Answer | Part |
| --- | --- | --- |
| Boards as sessions | Yes: one thread per board, listed by the Board drawer, each with its own summary and a "last time on this card" note | 2 §2.2 |
| References beyond Claude Code | Pi, oh-my-pi, T3 Code, OpenCode, Codex CLI, Letta, mem0, Zep, LangMem. A table of what each does and what we took | 6 §6.3, 3 §3.1 |
| What is still missing against the PS and PRD | A 22-row gap matrix and eight things nobody asked for that the build would trip over | 1 §1.3 |
| 2026 agent practice | Ten rules with sources, each mapped to a decision here | 4 §4.1 |
| An agent that guides onboarding | The Professor beside the existing form: one line per step, free text mapped to the offered options, read-back, side questions. The form stays the only writer | 4 §4.4 |
| An agent that changes the plan | Stored proposals, dry-run on a copy of the student before they are shown, applied on a tap, "Not this" reasons saved as memory | 4 §4.3 |
| Speech with Sarvam; one stream or two | A constraint blocks it as asked (below). The design: a speech port with adapters, two streams (text is the truth, audio is fetched per sentence), push-to-talk first | 5 |
| Comments on what the student does | Four moments only, decided by code, delivered as a chip, with a budget. This is PROF-11 | 4 §4.5 |
| LiteLLM features | 34 looked at: 18 to use or keep, 3 for later, 13 reasoned skips. Stay on the SDK, no proxy. No MCP in the running product | 6 §6.1, §6.2 |

## Decisions the leads need to make

| # | Decision | Recommendation | Who | Blocks |
| --- | --- | --- | --- | --- |
| 1 | Build in the prototype (`prototype/api`, `prototype/web`), porting memory and compaction from stream 6's package and the local experiment | Yes (PC-01) | Tech lead, tech-pm | Everything |
| 2 | Speech and the network rule. The PS allows no outbound call except the configured model provider; LiteLLM carries Sarvam chat only, no Sarvam speech | Build the port, ship with speech off, demo Sarvam on video as Later. Do not make Sarvam the configured provider three weeks out | Both leads | WP 13 |
| 3 | "Forget" (YOU-01) against "nothing is ever deleted" (EXP-04) | Forget applies to what the Professor believes from conversation; EXP-04 to evidence and plan history | Product lead | WP 5 |
| 4 | When facts are extracted from chat (open experiment EXP P2) | At compaction and thread close, plus on request. The every-turn arm is a one-line switch | Tech lead | WP 5 |
| 5 | Languages for replies and speech. The PRD has no language policy | English and Hinglish as a style choice now | Product lead | WP 6, 13 |
| 6 | The screen labels for tone (the PRD's "Voice") once speech exists | Rename the picker; the code says `tone` | Product lead | WP 6 |
| 7 | May the Professor raise a tier 3 change (a goal) unasked? | No. Only in reply to the student raising it | Product lead | WP 8 |
| 8 | Streamed replies change from a JSON object to plain text with inline citation marks | Yes | Tech lead | WP 7 |
| 9 | A consent step for students under 18 before any real pilot | Note it in the report; add the step before a pilot | Both leads | None for the submission |

## Build order in one line

Port (0.5 d) → threads (1) → context and door (1) → compaction and close (1) → asides (0.5) → memory (1.5) → standing instructions (0.5) → streaming (1) → proposals (1) → admin, seed, README (0.5). That is about 8.5 days and covers every PS line. Then the tool loop, the onboarding guide, nudges and speech. Part 7 has files, first checks and done-when for each.

## What was verified and what was not

- Verified by reading code in branch snapshots: the three Professor code lines and their differences, the turn pipeline, tables, routes, the dock's request, the reply shape, the student-copy helper, the reset list, the web proxy passing a response body through.
- Verified in an installed LiteLLM package: the functions named in part 6 marked [pkg], and that Sarvam is a chat-only provider there.
- Not run: no test, eval or app was executed for this plan. Line numbers quoted from reading agents may be off by a few lines; function names were checked by script.
- From reading agents, to re-open before coding: everything marked [docs], above all Sarvam's endpoints and model names, LiteLLM option names for streaming usage and cache markers, and provider prices.
