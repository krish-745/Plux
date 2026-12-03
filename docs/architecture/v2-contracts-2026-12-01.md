---
title: v2 HTTP contracts for the one-day build
owner: tech-pm (stream 2)
status: frozen at W1 for the day; additive changes allowed (section 5)
updated: 2026-12-01
task: T054
---
# v2 HTTP contracts, 2026-12-01

This file lists **HTTP endpoints only**: path, request, response and error shape. Everything else has one home and is linked, never copied:

| What | Where |
| --- | --- |
| Tool schemas the model calls (12 tools) | `docs/prd_v2/04h-contracts.md` §3 |
| The tool result and error shape (`{"error": ..., "detail": {}}`) | `04h` §2 |
| `ground()`, `Grounding`, `TurnIn.lane` | `04h` §4, `04d` §2 |
| New tables (`p2_*`, `retrieval_events`, `bank_releases`, ...) | `04h` §5 |
| Call types, timeouts and fallbacks | `04g` §1 |
| `Page` (what the screen sends with a turn) | `04c` §3 and its A7 row |

Drift: T054's "Done when" says "endpoints and schemas", while the own-tracks handoff says "endpoints only". This file goes by the handoff: request and response bodies are here, and model-facing schemas and tables stay in 04h. Base: `wbs/2.5-prototype-1-1` at the step-zero push.

## 1. Rules every lane follows

- All routes sit under `/api`. Bodies are JSON unless noted. The web reaches them through the Next proxy, which forwards GET, POST, PATCH and DELETE.
- **HTTP errors** use FastAPI's shape `{"detail": "<plain sentence>"}` (validation: `{"detail": [...]}` with 422). Status codes: 400 a request that doesn't fit this student's state, 404 unknown id, 409 state moved on (block not in plan, mock locked, draft finished), 422 bad input. Don't use 5xx for an expected failure: a model timeout or 429 is answered by the call type's fallback in `04g` §1 (R-012), not by an error status.
- The 04h §2 error shape is for **tool results inside a turn**, not for HTTP. When a turn has to report a tool error, it travels in the turn's `tool` event (section 3.1).
- **One router per lane**: `prototype/api/<lane>/router.py`, mounted with one `app.include_router(...)` line in `prototype/api/main.py`. tech-pm resolves conflicts on that line at each window.
- No model name in a route, a body or a response. The model id lives in `.env` (Q-MODEL).
- No route calls any host other than the provider through LiteLLM (PS §5). The egress test (`prototype/api/tests/test_egress*.py`) covers each new call type once it lands.

## 2. Frozen today: what the screens call now

Every one of these is called by `prototype/web` and served by the base. **Freeze rule:** a lane may add optional fields to a request or new keys to a response. It may not rename, remove or retype a field, or change a status code, without a note in section 5 and tech-pm's yes before the next window. TypeScript types are in `prototype/web/lib/api.ts` (student) and `prototype/web/lib/admin-a.ts` (admin). Where it says "local", the type is declared in the calling component.

### 2.1 Student app

| Method and path | Request | Response | Errors | Handler |
| --- | --- | --- | --- | --- |
| GET `/api/students` | none | `Student[]` (id, programme, goal, readiness) | none | `main.py` students |
| GET `/api/students/{sid}/today?minutes=5..600` | query | `Today` (student, step, alternatives, changes, readiness, outside, progress, coverage) | 404 | `main.py` today |
| GET `/api/students/{sid}/plan/semester` | none | `SemesterPlan` | 404 | `main.py` |
| GET `/api/students/{sid}/plan/week` | none | `WeekPlan` (blocks, each with items and `done`) | 404 | `main.py` |
| GET `/api/students/{sid}/plan/past` | none | `PastWeeks` (`{weeks}`, newest first) | 404 | `main.py` → `livesim.past_weeks` |
| GET `/api/students/{sid}/history?limit=1..500` | query | `Change[]` | 404 | `main.py` |
| GET `/api/students/{sid}/changes/{version}/explanation` | none | `{text, source}` | 404 no such version | `main.py` |
| POST `/api/students/{sid}/changes/{version}/feedback` | `{verdict, reason?}` | `{feedback: ChangeFeedback}` | 404; 422 first plan isn't a change | `feedback.py` |
| GET `/api/students/{sid}/model` | none | `Model` (mastery, evidence, memory) | 404 | `main.py` |
| DELETE `/api/students/{sid}/memory/{memory_id}` | none | `{ok}` | 404 | `main.py` |
| GET `/api/students/{sid}/progress` | none | `Points` | 404 | `main.py` |
| GET `/api/students/{sid}/ready-next` | none | `ReadyNext` | 404 | `strength.py` |
| GET `/api/students/{sid}/options` | none | `Record<topic, OptionRow & {name}>` | 404 | `main.py` |
| POST `/api/students/{sid}/options/choose` | `{choice, topic?}` | `CommandOut` (changed, version, change) | 422 | `main.py` |
| POST `/api/students/{sid}/reject-course` | `{code, reason}` | `CommandOut` | 404 unknown course; 422 | `main.py` |
| POST `/api/students/{sid}/goal` | `{goal_id}` | `CommandOut` | 422 unknown goal | `main.py` |
| POST `/api/students/{sid}/profile` | `{grades, cgpa?, credit_headroom?}` (`onboarding.ProfileUpdate`) | `CommandOut` | 422 | `main.py` |
| GET `/api/goals` | none | `Goal[]` (id, name, mapped) | none | `main.py` |
| GET `/api/students/{sid}/blocks/{topic}` | none | `BlockDetail` (topic, topic_name, reason_words, minutes, recommended, questions) | 404 topic not in this week's plan | `main.py` |
| POST `/api/students/{sid}/blocks/{topic}/answers` | `{answers: Answer[] ≤200}`; `Answer = {item_id, response, seconds, hints 0..3, session, shown}` | `SubmitOut` (results, recorded, changed, version, triggers, invalid, change, moved, progress, proven_now) | 409 block no longer in plan; 400 item not in block; 422 | `main.py` |
| POST `/api/items/{item_id}/hint` | `{rung 1..3, student_id, session}` | `{rung, text, source}` | 404 no such question | `main.py` |
| POST `/api/items/{item_id}/flag` | `{student_id, reason, note}` | `{message?}` | 404 | `flags.py` |
| GET `/api/topics/{skill_id}/past-papers?student_id=&limit=1..20` | query | `PastOut` (local) | 404 no such topic | `main.py` |
| GET `/api/students/{sid}/mock` | none | `Mock` (local) | 404 | `main.py` |
| POST `/api/students/{sid}/mock/answers` | `{answers: [{item_id, response, seconds}], seconds}` | `MockResult` (local; results, right, of, within_time, before, after, change, progress, proven_now) | 409 locked; 400 item not in this mock | `main.py` |
| POST `/api/students/{sid}/outside/{skill}` | `{done}` | `{skill, done}` | 404 | `main.py` |
| POST `/api/students/{sid}/sessions` | `SessionIn` | ignored by the web | none | `behaviour.py` |
| GET `/api/students/{sid}/conversation` | none | `ConvRow[]` | 404 | `main.py` |
| POST `/api/professor/turn` | `{student_id, text, session_id?, screen?, topic?, item_id?}` | `Turn` (kind, text, actions, sources), not streamed | 404 | `main.py` → `professor.py` (see 3.1) |

### 2.2 Onboarding

| Method and path | Request | Response | Errors | Handler |
| --- | --- | --- | --- | --- |
| GET `/api/onboarding/options?semester=1..8&programme=` | query | `Options` (local) | 422; 404 unknown goal | `onboarding.py` |
| POST `/api/onboarding` | none | `{id}` | 409 | `onboarding.py` |
| GET `/api/onboarding/{id}` | none | `Draft` (local) | 404 start again | `onboarding.py` |
| PATCH `/api/onboarding/{id}` | `{step, value}` (one model per step) | `{next_step}` | 422 per step; 409 | `onboarding.py` |
| POST `/api/onboarding/{id}/check/next` | none | `CheckQ` (local) | 409 | `onboarding.py` |
| POST `/api/onboarding/{id}/check/answer` | `{item_id, response, dont_know, seconds}` | `{correct, dont_know, answer}` | 409; 422; 500 can't be graded (see 6) | `onboarding.py` |
| POST `/api/onboarding/{id}/check/skip` | none | untyped | none | `onboarding.py` |
| POST `/api/onboarding/{id}/finish` | none | untyped | 409 | `onboarding.py` |

### 2.3 Admin and clock

All under `/api/admin` unless shown. Types are in `admin-a.ts`.

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| GET `status` | none | `FullStatus` (llm, tracing, explanations, flags, students) | none |
| POST `reset` | none | `{ok}` | none |
| GET `attention`, `overview`, `feed?after=&limit=`, `digest/cohort` | query | `Attention`, `Overview`, `Feed`, `Digest` | none |
| GET `students`, `patterns`, `patterns/{sid}`, `journey/{sid}`, `digest/student/{sid}` | none | `AdminStudents` (local), `Patterns`, `PatternOne`, `Journey`, `Digest` | 404 unknown student |
| POST `journey/{sid}/fast-forward` | none | `FastForward` (runs on a throwaway copy) | none |
| GET / POST `live/{sid}`, POST `live/{sid}/undo` | `{weeks 1..8, pattern}` | `LiveStatus`, `LiveRun`, `LiveUndo`. **Writes to the real student** | 404; 400 on a `~` copy |
| GET `checks`, POST `checks/run`, GET `situations`, POST `situations/{key}/run` | none | `Checks`, `Situations`, `SituationRow` (local) | 404 unknown situation |
| GET `onboarding`, `coverage`, `coverage.csv`, `cost?days_per_week=` | query | `OnboardingFunnel`, `Coverage`, CSV, `Cost` (local) | none |
| PATCH `edit/student/{sid}`, `edit/course/{code}`, `edit/question/{qid}`; POST `edit/score` | partial fields | `EditResult` | 404; 422 |
| GET `lookup/courses?q=`, `lookup/questions?q=`, `lookup/question/{qid}`, `edits?limit=` | query | `{rows}`, `QuestionFull` (local), `Edits` | 404 |
| POST `twins?student=` | query | `Twins` (local) | none |
| GET `time/personas`, `time/scenarios`, `time/scenarios/{id}`; POST `time/scenarios`, `time/compare`; DELETE `time/scenarios/{id}`; GET `digest/scenario/{id}` | `{students, persona, days, seed}`; `{a, b}` | `Personas`, `ScenarioList`, `Scenario`, `Compare`, `Digest` (local) | 422; 404; 409 scenario not finished |
| POST `/api/students/{sid}/clock/advance` | `{days 0..120}` | `{day}` | 404 |
| POST `/api/sim/{sid}/week` | `{quality: strong \| weak \| mixed}` | `SimOut` (local) | 404 |

Served but called by no screen: `GET /api/health` (the start-up probe, R-001), `POST /api/admin/score` (legacy, use `edit/score`), `GET /api/students/{sid}/changes/{version}`, `GET /api/admin/feedback`, `GET /api/admin/flags`, `POST /api/admin/flags/{id}/clear`, `GET /api/admin/time/presets`. They stay. Nothing is removed today.

## 3. New today, by lane

These are **proposed by tech-pm**. The owner confirms or edits them in this file before W1. After W1 they are frozen like section 2. The Python call is the contract between lanes; HTTP exists only where a screen, the admin eval lab or an eval needs it.

### 3.1 Agent: Plux (tech-3, T050, `prototype/api/plux/`)

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| POST `/api/plux/turn` | `{student_id, text, session_id?, lane?: "main" \| "side" \| null, page: Page}`. `lane` and `page` are as in `04h` §4 and `04c` §3; the code picks talk, roleplay, offrecord and system | `text/event-stream`. Events, one JSON object each: `status {line}` (04c's fixed map), `text {delta}`, `tool {name, result}` (result is 04h §2's success or error shape), `show {kind, data}`, `resume {}`, `done {turn_id, lane, cites, fallback: bool}` | 404 unknown student; 422. After the stream opens, failures are a `done` with `fallback: true` and the 04g §1 fallback text, never an HTTP error (R-012) |
| GET `/api/students/{sid}/conversation` | as section 2 | as section 2. Plux writes the same rows, or the dock shows none | 404 |
| DELETE `/api/students/{sid}/memory/{id}` | as section 2 | as section 2. "Forget" must reach Plux's memory too (E3) | 404 |

**`/api/professor/turn` stays** and keeps its shape until `/api/plux/turn` passes T050's checks. The dock (`components/funda/professor-dock.tsx`) moves to the new route at a merge window, a frontend edit owned by tech-pm. After that, the old route either calls Plux and returns the final text as `Turn`, or is removed. tech-3 decides which, at that window.

**Voice (T053, ladder):**

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| POST `/api/plux/voice/stt` | `multipart/form-data`: `audio` (≤30 s), `student_id` | `{text, lang, ms}`. The text then goes through `/api/plux/turn` like typed text (PRN-03) | 413 too long; 503 `{"detail": "voice is off"}` when the flag is off |
| POST `/api/plux/voice/tts` | `{text}` (one sentence) | `audio/wav` | 503 when the flag is off |

### 3.2 Grounding (tech-1, T051, `prototype/api/ground/`)

The agent calls `ground()` in-process (`04h` §4). HTTP is for the admin eval lab and the retrieval evals only.

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| POST `/api/ground` | `{text, student_id?, graph?, k?: 1..20}` | `Grounding` (`04d` §2) plus `{ms, fallback: "none" \| "words_only"}` | 422 for invalid input. An embedding timeout (`EMBED_TIMEOUT_MS`, default 2,500 ms) falls back to word search. |
| GET `/api/ground/events?student_id=&limit=` | query | rows of `retrieval_events` (`04h` §5) | 404 |

### 3.3 Engine v2 in shadow (tech-2, T052, `prototype/api/engine2/`)

v1 keeps driving the plan. Engine v2 runs in shadow on every submit (Q-ENGINE) through an in-process hook in the submit handler. It has no HTTP write route.

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| GET `/api/engine2/{sid}/state` | none | `{units: [{id, name, level, proof_word, mastery, last_evidence_at}], calibration}`. Admin and eval use only until Q-ENGINE turns it on | 404 |
| GET `/api/engine2/{sid}/next` | none | `{unit, item_ids, reason}` (the one picker) | 404 |
| GET `/api/admin/engine2/shadow?limit=` | query | `{rows: [{sid, event_id, v1, v2, agree}], agree_rate, false_proven_rate}`: the T046 table the e12 bar is read from | none |

**Additive change to a frozen route (R-031, confidence tap):** `Answer` in `POST .../blocks/{topic}/answers` and in mock answers gains an optional `confidence: 1 | 2 | 3`. A missing value means "not asked". tech-2 owns the field. tech-pm wires the tap on the practice screen.

### 3.4 Evals and the admin eval lab (tech-pm, T055, T059)

| Method and path | Request | Response | Errors |
| --- | --- | --- | --- |
| GET `/api/admin/evals/suites` | none | `[{name, quick, live_allowed}]`, including Adobe's eight use cases (T059) | none |
| POST `/api/admin/evals/run` | `{suite, mode: "fake" \| "live", students?: "dev" \| "held_out"}` | `{run_id}` | 403 `live` without `EVAL_LIVE_OK=1` (the tech lead's yes); 403 `held_out` unless sealed-run mode (R-051) |
| GET `/api/admin/evals/runs` and `/api/admin/evals/runs/{run_id}` | none | `{run_id, suite, mode, status, summary, results}` | 404 |

**Change to a live route:** `POST /api/admin/live/{sid}/undo` answers 409 `{"detail": "the student answered after this run; undo would delete their answers"}` when the student has real evidence after the batch. Today it deletes those answers (`livesim.py` undo). tech-pm makes this change.

## 4. Gaps, and who owns each

| Gap | Owner | When |
| --- | --- | --- |
| The student shell (`components/funda/shell.tsx`) calls `GET /api/admin/status` for the day. Add `GET /api/clock` → `{day}` and move the shell to it | tech-pm | W2 |
| Response keys for the admin routers are read from their handlers, not written out here | tech-pm | as each screen changes |
| Proof and to-do routes for R-038 (proactive to-dos) need seed rows (R-125) first | tech-3 with tech-1 | ladder |
| Board, trail and holo routes (R-037, R-043 to R-045) | nobody today (the plan's cut list) | not today |
| `check/answer` returns 500 for an item it can't grade. It should be 409 or a skip | tech-pm | W2 |

## 5. Change log

Add one line per change: date and time, route, what changed, who agreed. Additive changes still get a line.

| When | Route | Change | Agreed by |
| --- | --- | --- | --- |
| 2026-12-01 | all | First freeze from the base at the step-zero push | tech-pm |
