---
part: 04i
title: Endterm decisions for the agent, context, memory, safety and open-answer grading
owner: tech-lead (stream 6)
read_when: "You build Plux's turn, the prompt, memory, sessions, LLM robustness, the injection guard, or the marking of open answers"
depends_on: "04c (agent, lanes, tools, context layout); 04d §5 (memory skill ids); 03f §6 (memory schema); 04e §9 (open answers); 04g (call types, budgets, outages)"
status: "Decided by the tech lead, 2026-11-30. Where a line here changes 04c, 04e or 04g, it is listed in §9 and wins until those parts catch up"
---

# 4i. Endterm decisions: agent, context, memory, safety and open-answer grading

These are the decisions from the tech lead's endterm review (30 Nov). They keep the 04c base (one agent with tools, code-picked lanes, validators, a ledger) and change four things: how big the context is, how memory is saved, how LLM trouble is handled, and how open answers are marked. Numbers marked [untested] get measured in the LiteLLM test plan (§8).

## 1. The agent: one agent with tools, kept

Decided: **agent with tools**, as in 04c, not a fixed workflow. What it needs to be safe and repeatable:

| Piece | Rule | Why |
| --- | --- | --- |
| Guard before the model | Injection, abuse and off-topic checks run before any tool or model call; rules first, then a small classifier call only when the rules are unsure | Nothing harmful reaches a tool (rubric: "safe handling of off-topic requests and prompt injection") |
| Lanes | `main`, `side` (side question, then resume), `talk` (Just talk); code picks the lane, never the model (04c §2) | A side question or chat can't change the plan |
| Tools | Fixed list with schemas and per-lane permissions (04c §3); ids checked against the graph before a tool runs | The model can only call known actions with valid inputs |
| One validator for every LLM output | A single module checks every proposal before it counts: reply sentences (leak, numbers, claims, 04c §6), the session goal, memory notes, the summary form, question drafts, Board scenes | One place to prove "the agent proposes, code checks" |
| Ledger | A turn's writes commit together or not at all (LLM_v2) | No half-applied turns |
| Turn budget | At most 4 model calls per turn (up to 3 tool rounds and a reply) and 5 tool calls (Loop-2), the 04c deadlines, a token cap per turn [untested] | No loops, runaway cost or long waits |
| Fixed routes for common asks | "What's next?", "why is this here?", "show my plan" go to code paths (`explain_path`, the planner) without the model choosing | Same answer on every re-run |
| Persona block | Plux's persona stays a fixed, versioned block (04c §5, block 1b), if the product lead keeps Plux | Character without drift |
| Fallbacks | Every tool and every model call has a code-led path (§4) | Works when the model doesn't (PRN-12) |
| Trace per turn | One id carried through guard, lane, tools, validator and ledger, shown in admin | Explains any reply; feeds the report's data-flow section |

## 2. Context engineering

**Facts are never kept in the chat.** Goal, constraints, plan, mastery and preferences are read fresh from the database on every call, so an admin edit shows from the next message.

**Fixed order, stable parts first** (keeps prompt caching working, and puts key facts at the top):

| Order | Block | Built by | When | Size [untested] |
| --- | --- | --- | --- | --- |
| 1 | Fixed rules and tool rules; "steer by the long-term goal, don't recite it" | Fixed text | Always | ~1.5K |
| 1b | Persona block | Fixed text | Always | ≤ 600 |
| 2 | Student brief: direction (end goal, why, deadline, stage, next step, how to think about them), constraints, tone, top confusions | Code, from the database, each turn | Always | ~2K |
| 2b | Skill map: the current course plus the last 2–3 courses, grouped by topic, mastered / shaky / not started; older courses as counts | Code, from the engine | Always | ~2K |
| 3 | Memory index and the last session note | Code | Always | ~1K |
| 3b | Session goal | Code proposes, model adjusts, code checks | Always | ~100 |
| 4 | Summary of older turns (only after a fold) | Summary form (§3) | Rarely | ≤ 2K |
| 5 | This session, word for word | none | Always | up to ~35K |
| 6 | Recalled past chat, when the student refers back | Code, word search | When needed | 0–3K |
| 7 | Extra context by question type (below) | Code | When needed | 0–3K |
| 8 | Page, plan, matching memory notes, the message | Code | Always | ~1.5K |

**Ceiling: 50K tokens** a call (today 8K for main, 04c §5). About 35K of chat stays word for word; older turns fold in ~10K chunks. Most 2-hour sessions never fold. Typical call 10–30K [untested]. Settings: `CHAT_CONTEXT_TARGET` 50,000; `CHAT_RECENT_TOKENS` ~35,000; `CHAT_FOLD_TOKENS` ~10,000.

**Extra context by question type** (open; proposal): Learn (notes, mastery and past wrong answers on the skill), Plan (the change log), Readiness (mastery on every skill the goal needs), Next step (next 3 plan steps and why), Recall (old turns and session notes), Courses (rejected or finished courses), Chat (nothing). An unsure tag defaults to Learn.

**Sessions.** A session closes after **2 hours idle** (`CHAT_THREAD_IDLE_HOURS=2`, today 6). A **background sweep** every ~10 minutes closes idle sessions and writes their notes, so the note is ready before the student returns. Close-on-return stays as a backup, because the admin time machine jumps the simulated clock and the sweep only sees real time.

**Returning after days.** A new session opens with a fresh brief, skill map, memory index, the last session note and a new session goal. Plux may open with "last time…" (A8 in 04c §8). Recall (§3) handles references to the old chat.

## 3. Memory

The schema, gate and recall score stay as `03f` §6 and `04d` §5. Changes:

- **Facts don't fade.** Important facts (dates, "don't do X", goals, preferences) are saved to structured storage the turn they are said and are never re-summarised. The summary carries only the flow of the chat.
- **Save on the turn, not at fold or close.** Code rules catch the obvious cases (dates, "I prefer", "don't", "my goal is"); a "worth remembering" check runs right after the reply is sent (not inside the streamed reply). Both go through the same gate. Unscanned turns are re-checked on startup after a crash. Up to ~5 saves a turn (today 2).
- **Summary as a fill-in form, checked by code**, up to ~2K tokens (today 450): session goal and whether it was met, what was decided, open questions, what Plux promised, what confused the student. If the model fails, the code-only summary is used. The form becomes the session note.
- **Summary model:** set with the existing `LLM_MODEL_BY_CALL` (for example `chat_summarize=<cheaper model>`); empty means `LLM_MODEL`. No new variable.
- **Session goal.** Code proposes it from the next plan step, the model adjusts it to what the student said, code checks it points to a real skill in the plan. Stored on the session, not in long-term memory.
- **The plan is read-only to the model.** Plux reads the engine's plan to shape replies and never changes it; plan changes go through `propose_change` and code (04c).
- **Refer back to past chat.** Code spots "earlier", "you said", "last time", "yesterday" (or the router tags it), word-searches this student's old turns and session notes, and adds the top 3–5 with dates. An LLM `recall` tool search comes later if time allows.
- **Open:** a priority rule when sources disagree (proposed: stated beats inferred, newer beats older, profile beats notes); whether to record common wrong ideas per skill so the brief can carry the top 3.

## 4. Surviving LLM trouble

Extends `04g` §6.

| Basic | Rule |
| --- | --- |
| Timeout on every call | Per call type (04g §1); the chat default `LLM_TIMEOUT_S=20` |
| Rate limits (429) | Retry with backoff and jitter, at most 2 retries inside the turn deadline; then the fallback |
| Calls running at once | A limit with a short queue, counted in Postgres so it holds across server processes [untested size]; past it, "One moment…" then the fallback |
| Fallback reply | Every surface has a code-led reply or template (PRN-12); no error text reaches the student |
| Daily cap | A safe default that can't stop a judging session (today `LLM_DAILY_CAP=500` in `.env.example`); past it, 04g §3's line |
| Model features | At start-up, probe whether the model accepts `reasoning_effort` with tools (K9) and hide what doesn't apply |
| Structured outputs | Schema-checked; one repair retry, then the fallback |

## 5. Safe input

- **Injection and off-topic guard** before the model (§1). Fixed refusal, then back to the plan; no plan change, no model text leaks (JDG-12).
- **Course, note and admin text is data, not instructions.** Seed and admin-edited content enters the prompt inside marked data blocks; untrusted turns lose the write tools (04c §7). A judge can edit a course description in Adminer, so it is untrusted too.
- **Attack prompts in the evals,** including strings planted in course descriptions and notes; the set grows with every new string found.

## 6. Open answers are marked by code, never by the model

**Replaces `04e` §9 and the "Grading open answers" row of `04` §4.1.** Adobe's Q&A: "Simply passing the data to an LLM and asking it to grade is not acceptable", and grading the same thing ten times must not give ten results. Three LLM gradings with an agreement rule are still the model deciding.

Mock interviews, role plays, answer writing, vivas and say-back are marked with a fixed recipe, made and checked when the item is created:

- **Required points** (keywords or steps, with accepted alternatives and simple negation rules).
- **Structure checks** (states the formula, gives an example, reaches a conclusion…).
- **Wrong-idea phrases** that flag a misconception.
- **Closeness of meaning** to 2–3 model answers with a fixed embedding model and a fixed threshold; low closeness caps the score whatever the keywords.
- **Timed sub-questions with fixed answers** inside mocks and vivas, marked exactly.
- **A fixed formula** turns these into the score. Thresholds are tuned once on ~20–30 team-marked answers per kind, then frozen.
- **The model only plays the interviewer or character, and gives feedback after the score is set.** It can't change the score.
- **Reliability weighting:** open answers count partly; a skill can't reach Proven on open answers alone.

The question-generation and checking plan (grounding, computed keys, the code runner, probation) is in `04f`.

## 7. Evals for this part

Bars sit in `06` §6.9 once agreed.

- Side question, then resume at the same beat (JDG-10).
- Injection and abuse, including planted strings in course and admin text (JDG-12).
- Re-run consistency: the same journey twice gives the same plan, scores and marks.
- Tool choice: the right tool for each kind of ask, the same way each run.
- Memory: a fact said early is recalled 30 messages later and across sessions; a returning student gets "last time…".
- Context: the summary keeps exact dates and promises after a fold (2K vs 500 test).
- Robustness: slow model, 429s and a provider outage each end in the fallback, never an error.
- Open-answer marking: the same answer marked twice gives the same score; keyword-stuffed answers are capped.

## 8. LiteLLM test and tune (next)

- `.env.example`: a GPT-5.x default (today `openrouter/openai/gpt-6-luna`) and the 768 embedding model (today 256).
- Pin LiteLLM by hash, not only version (today `litellm==1.109.1`, LLM-06).
- A test set per call type; sweep effort, token caps and model per call (`LLM_MODEL_BY_CALL`, `LLM_EFFORT_BY_CALL`); measure quality, latency and cost per turn.
- Measure the 50K ceiling, the 2K summary and the skill-map size against cost before treating them as final.

## 9. What this changes in other parts

| Part | Change |
| --- | --- |
| `04` §4.1 | "Grading open answers": code recipe (§6), the model gives feedback only |
| `04c` §5 | Main and talk input caps go from 8,000 to a 50K ceiling; blocks 2b, 3b, 6 and 7 added (§2) |
| `04e` §9 | `grade_open` by the model replaced by §6 |
| `04g` §1 | `grade_open` call type becomes feedback-only; summary call output cap ~2K |
| `04g` §6 | Rate-limit, concurrency and daily-cap rules (§4) |
| LLM_v2 §8 | Memory saved on the turn; summary as a checked form (§3) |
