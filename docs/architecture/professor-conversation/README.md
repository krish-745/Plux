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
| 4 | `04-agent-proposals-onboardingV2.md` | You build the tool loop, stored plan-change proposals, when a change needs approval, the change log and putting a change back, the onboarding guide, or unprompted lines |
| 5 | `05-speechV4.md`, then `05-speechV3.md` | Before any speech work. v4 swaps the models: Whisper-tiny Hinglish for speech in and Kokoro-82M (kokoro-js) for the voice, both in the browser, with Indus kept behind `SPEECH_TTS=indus`. v3: A voice agent on local models: speech input in the browser, an Indian voice from a `voice` container, and spoken approve, decline, Undo and put back through a confirm step run by code. `05-speechV2.md` holds the browser input details v3 builds on |
| 6 | `06-litellm-and-references.md` | You are about to hand-write something LiteLLM may already do, or you want the source of a design choice |
| 7 | `07-build-order-and-evals.md` | You pick up a work package. Files, the check to write first, done-when, eval bars, risks |
| 8 | `08-reading-panel-and-genui.md` | You build the reading panel for references, components in the Professor's replies, or need to know what GPT-5.x through OpenRouter can do. Added 2026-11-19; its work packages are listed in part 4 §4.8 |
| 9 | `09-copilot-actions.md` | You make the Professor move the screen itself (open, focus, a tab, a hint, a source) with action levels fixed in code, or let screens declare what can be done on them. Added 2026-11-29, a proposal |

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
| Speech; one stream or two | Local models only. Input: Moonshine base in the browser, so audio never leaves the device. Output: Indus Pocket TTS (Indian voice, Hinglish, streaming, one CPU thread) in a `voice` container. Two streams: the text reply is the truth; audio is fetched per stored sentence. A voice agent can act on part 4's items, with a read-back and a confirm word that code checks; tier 3 stays a tap (v3) | 5 |
| Comments on what the student does | Four moments only, decided by code, delivered as a chip, with a budget. This is PROF-11 | 4 §4.5 |
| LiteLLM features | 34 looked at: 15 to use or keep, 2 for later, 17 reasoned skips (the four speech rows became skips in v2 of part 5). Stay on the SDK, no proxy. No MCP in the running product | 6 §6.1, §6.2 |

## Decisions the leads need to make

| # | Decision | Recommendation | Who | Blocks |
| --- | --- | --- | --- | --- |
| 1 | Build in the prototype (`prototype/api`, `prototype/web`), porting memory and compaction from stream 6's package and the local experiment | Yes (PC-01) | Tech lead, tech-pm | Everything |
| 2 | Speech licence. v3 drops Kokoro and its eSpeak NG (GPL) dependency; the voice is Indus Pocket TTS, CC-BY-4.0 with Kyutai's use terms (part 5 v3 S5) | Accept; credit it in the README and on You | Tech lead | WP 14 |
| 3 | "Forget" (YOU-01) against "nothing is ever deleted" (EXP-04) | Forget applies to what the Professor believes from conversation; EXP-04 to evidence and plan history | Product lead | WP 5 |
| 4 | When facts are extracted from chat (open experiment EXP P2) | At compaction and thread close, plus on request. The every-turn arm is a one-line switch | Tech lead | WP 5 |
| 5 | Languages for replies and speech. The PRD has no language policy, and no model under 100M gives usable Hindi speech input out of the box (part 5 S1) | Replies: English and Hinglish as a style choice. Speech: English now, Hindi only if the WP 13b spike passes its bar | Product lead | WP 6, 13 |
| 6 | The screen labels for tone (the PRD's "Voice") once speech exists | Rename the picker; the code says `tone` | Product lead | WP 6 |
| 7 | May the Professor raise a tier 3 change (a goal) unasked? | No. Only in reply to the student raising it | Product lead | WP 8 |
| 8 | Streamed replies change from a JSON object to plain text with inline citation marks | Yes | Tech lead | WP 7 |
| 9 | A consent step for students under 18 before any real pilot | Note it in the report; add the step before a pilot | Both leads | None for the submission |
| 10 | A tier 2 change the student asked for in their own words, whose dry run shows nothing beyond it: apply with Undo instead of a second Approve tap. TIER-2 says every tier 2 change needs approval (part 4 §4.7.1) | Yes | Product lead | WP 8b |
| 11 | Changes that follow from the student's answers are shown in the log but cannot be put back, with a "This was marked wrong" objection instead. TIER-1 says tier 1 changes are undoable (part 4 §4.7.2) | Yes, as the brief asks | Product lead | WP 8c |
| 12 | Which model is current: `ops/insights/I-503` names a GPT-6 model as the default; the brief says GPT-5.x through OpenRouter only (part 8 §8.2.3) | Settle and update `.env.example` | Tech lead | None; no step depends on the id |
| 13 | Hinglish replies written with Hindi words in Devanagari when speech is on, so the voice reads them as Hindi (part 5 v3 S3) | Yes, only for students who chose Hinglish and turned speech on | Product lead | WP 14 |
| 14 | Speech may approve tier 2 changes and put changes back after a read-back and a strict confirm word; replaces "a spoken yes never approves" (part 5 v3 S4) | Yes, as the brief asks; tier 3 stays tap only | Product lead | WP 15 |
| 15 | Default speech engines become Whisper-tiny Hinglish (in) and Kokoro-82M (out), both in the browser; Indus moves behind a switch. No Indian voice and no Hindi audio under Kokoro (part 5 v4 S5 to S10, including two licence calls) | Yes | Both leads | WP 17 |
| 16 | May the Professor move the screen without a tap (view-only moves, the `auto` level in part 9 §9.2)? | Yes, on by default in speech mode and off in typed mode, with a setting on You; check with 3 students | Product lead | WP 18, 21 |
| 17 | The turn body gains `available` (each screen's allowed moves) and the `show` tool gains `tab` and `source` (part 9 §9.3) | Yes | Tech lead | WP 19, 20 |

## Build order in one line

Port (0.5 d) → threads (1) → context and door (1) → compaction and close (1) → asides (0.5) → memory (1.5) → standing instructions (0.5) → streaming (1) → proposals (1) → admin, seed, README (0.5). That is about 8.5 days and covers every PS line. Then the tool loop, the onboarding guide, nudges and speech (WP 13 to 16, part 5 v3 §5.12). Part 7 has files, first checks and done-when for each.

## What was verified and what was not

- Verified by reading code in branch snapshots: the three Professor code lines and their differences, the turn pipeline, tables, routes, the dock's request, the reply shape, the student-copy helper, the reset list, the web proxy passing a response body through.
- Verified in an installed LiteLLM package: the functions named in part 6 marked [pkg], and that Sarvam is a chat-only provider there.
- Not run: no test, eval or app was executed for this plan. Line numbers quoted from reading agents may be off by a few lines; function names were checked by script.
- From reading agents, to re-open before coding: everything marked [docs], above all speech model sizes, licences and browser latency, LiteLLM option names for streaming usage and cache markers, and provider prices.
