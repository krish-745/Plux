---
source: LLM_v2.md, "The Professor, live: implementation spec", supplied by the product lead on 2026-11-19 (project library)
part: c of 3, source lines 531 to 766
note: Split for the 40 KB doc limit with no content changes. "The Professor" in this spec is now Plux (PRD v2, 03b-plux.md). Where PRD v2 and this spec disagree (MCP, voice turn-taking, Silero's licence), PRD v2 and its research files are newer; see 10-decisions-and-questions.md.
---

# LLM_v2 part c: Plan edits, unprompted lines, voice, onboarding, evals, LiteLLM features, build order (§10 to §17)

## 10. The agent edits the plan

**Rule (PRN-03): the model proposes, code checks, the student decides.** `make_plan` leaves the tool list. `Chat.make_plan()` (`chat.py:404`) stays for the first plan in onboarding only.

**What the 6.1 planner can and cannot do** (read on the branch):

- `Planner.plan(*, programme, goal, done_courses, proven_topics, minutes, steps, evidence_rows, with_states)` (`plan.py:186`) builds a whole ordered list of steps from inputs. Each step has `topic`, `course`, `semester`, `weight`, `needs_first` and `preview`; the plan has `journey.readiness_now`.
- **It has no function that edits a plan, and no rule checks for credit caps, compulsory courses or semesters.** `checker.py` only checks answers.
- So a change is one of two things: a new **input** to the planner, or an **override** applied by code to the planner's output. Semester-level edits (move, drop or swap a course) are not possible on this engine and are out of scope here; the Professor says so plainly (PROF-09 wording) until the semester planner from the prototype is brought across.

```sql
CREATE TABLE IF NOT EXISTS student_changes (
    id           bigserial PRIMARY KEY,
    student_id   text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    tier         int  NOT NULL,
    kind         text NOT NULL,
    args         jsonb NOT NULL,
    title        text NOT NULL,            -- CHG-01
    why          text NOT NULL,            -- CHG-02
    cost         jsonb NOT NULL,           -- CHG-03: {readiness_before, readiness_after, minutes_before, minutes_after, first_step_before, first_step_after}
    source       text NOT NULL,            -- "You said, in the dock"
    state        text NOT NULL,            -- proposed | applied | approved | undone | declined
    base_plan_id bigint,
    new_plan_id  bigint,
    alt          jsonb,                    -- CHG-06
    reason       text,
    turn_id      bigint,
    created_at   timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE student_plans ADD COLUMN IF NOT EXISTS overrides jsonb NOT NULL DEFAULT '{}';   -- {minutes, pinned: [topic], deferred: [topic], reviews: [topic]}
```

**Kinds and tiers** are a dict in new `professor/src/professor/changes.py`. The model never picks a tier.

| Tier | Kind and args                | How code applies it                                                          | Rule check in code                                                            |
| ---- | ---------------------------- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 1    | `add_review(topic)`          | Append to `overrides.reviews`; a review step is inserted after step 1        | Topic is in `journey.topics` and has passed evidence                          |
| 1    | `pin_first(topic)`           | Add to `overrides.pinned`; that step moves to position 1                     | The step's `needs_first` is empty. Otherwise blocked, naming the prerequisite |
| 1    | `defer(topic)`               | Add to `overrides.deferred`; the step moves after the last non-deferred step | Not the only remaining step; nothing un-deferred lists it in `needs_first`    |
| 2    | `set_minutes(minutes)`       | Re-run `Planner.plan` with `minutes`                                         | One of 5, 10, 30 (BRD-01)                                                     |
| 2    | `set_steps_done(course_ids)` | Add to `student_courses_done`, re-run the planner                            | Every id exists in the graph (`graph.lookup`)                                 |
| 3    | `change_goal(goal)`          | Never applied by the agent                                                   | Goal is in `GOALS`; the card links to the goal screen                         |

Anything else returns `{unsupported: true, supported: [...]}` and the model must say it is outside what it can change.

New `changes.build(planner, profile, evidence_rows, overrides) -> dict` calls `Planner.plan` and then applies overrides in the order deferred, pinned, reviews. It is pure, so the same state always gives the same plan (NFR-05). New `Students.latest_plan(sid)` is `SELECT * FROM student_plans WHERE student_id = %s ORDER BY id DESC LIMIT 1` (only `plans()` exists today).

**`changes.propose(sid, kind, args, why, source, ledger)`**

1. Unknown kind: refuse, as above.
2. Run the rule check from the table. On failure save nothing and return `{blocked_by, rule_text, nearest}`, for example `{blocked_by: "needs_first", rule_text: "Search trees needs Recursion first", nearest: {kind: "pin_first", args: {topic: "recursion"}}}`. The model must state the rule and the nearest option (PROF-08).
3. `changes.build` before and after gives `cost`.
4. Stage a row: tier 1 as `applied` with the new plan saved (`save_plan` plus `overrides`); tier 2 as `proposed` with no plan saved; tier 3 as `proposed` with the student-only action.
5. After commit, emit `show {kind: "change", change}`. The shape matches `Change` in `frontend/src/mvp/log.ts:15-32`, so `ChangeCard` renders it unchanged.

**Student actions**

- **Approve:** rebuild against the latest plan and re-run the rule check. If it now fails, return 409 with the blocked reason. Otherwise save the plan and set `approved`.
- **Undo** (tier 1): save the `base_plan_id` plan's steps and overrides again as a new row and set `undone`. History is never rewritten.
- **Not this:** a one-tap reason from `NOT_THIS` (`mvp/ChangeCards.tsx`), stored through `memory.propose` as a preference, then `alt` is proposed when the rule check produced a `nearest` (CHG-06).

The model's `title` and `why` pass the number check against `cost` and `args` before saving; a failure swaps in the template for that kind.

Frontend: `mvp/log.ts` `add/approve/decline/undo` call the routes, and `log.changes` loads from `GET /changes`.

## 11. Speaking unprompted

Two requirements pull against each other: you want a narrator that comments, and the product says the Professor "speaks rarely" and only at four moments (PROF-11, BRD-16). The narrator is therefore an **allowlist in code with hard limits**. The model never decides to speak.

**Allowed events** (`POST /event`, new `professor/src/professor/narrator.py`)

| Event           | Fired by                                     | Line comes from                                                                   |
| --------------- | -------------------------------------------- | --------------------------------------------------------------------------------- |
| `session_start` | First screen of a visit                      | Model, one sentence, from the plan head and the last episode. Template on timeout |
| `evidence`      | Board, after an answer or a finished lesson  | **Template only**, by reaction kind and voice. No model call                      |
| `plan_changed`  | A change row is created outside a chat turn  | Template from the change's `title` and `why`                                      |
| `checkpoint`    | First open of a new week (LOOP-10), the Fork | Model, three lines at most (LOOP-11). Template on timeout                         |

Any other event type returns `{line: null}`.

**Six reaction kinds for `evidence`**, chosen by code from `sEvidence`, `hint` and `sTries`: first-try success, success after help, careless slip, named misconception, repeated failure, comeback. Each has one line per voice, 18 templates in all, in `narrator.py`. The line states what the evidence was ("Right on the first try, with no hints"). Templates keep the Board fast and make it impossible to shame a student (PRN-08).

**Limits**, all checked in `narrator.allow(sid, event, page) -> bool`:

- One line per event, 30 words at most.
- At least 45 seconds between unprompted lines, and 6 per visit.
- **None while the student is thinking:** `page.stage` in `ask`, `ladder` or `sayback` with no answer yet.
- None within 10 seconds of the student typing or speaking.
- A blocked event is dropped and logged, never queued. A plan change still shows as its card.

Counters live in a per-process dict keyed by student, reset after 30 idle minutes. Lines are stored as turns with `lane = 'system'`, so they show in the thread and stay out of the model's context.

## 12. Voice, with local models in compose

Your choices: local models, and both shapes (every reply spoken, plus the narrator). Voice is "Later" in the product (`scope.md:84`), so it is **last in the build order, behind `VOICE_ENABLED=0`, and starts with a spike**.

**Design: a cascade.** Speech to text, then the same text turn as §3, then text to speech. A speech-to-speech model would bypass the validators and the tool loop.

```
mic -> 16 kHz mono WAV -> POST /voice/stt -> {text}
     -> POST /turn (input: "spoken") -> say events
     -> POST /voice/tts per sentence -> WAV -> playback queue
```

- **Speech stays behind the model door.** The installed LiteLLM's `transcription()` and `speech()` both take `api_base`. A new `speech` service in compose exposes the OpenAI-shaped `/v1/audio/transcriptions` and `/v1/audio/speech`. The door gets `transcribe(wav: bytes, language: str | None) -> str` and `speak(text: str, voice: str) -> bytes`, calling `litellm.transcription(model="openai/" + STT_MODEL, api_base=SPEECH_API_BASE, api_key="local", ...)` and the matching `litellm.speech`. So §5's "every call through LiteLLM" holds and nothing leaves the network.
- **New env vars:** `VOICE_ENABLED`, `SPEECH_API_BASE` (default `http://speech:8000/v1`), `STT_MODEL`, `TTS_MODEL`, `TTS_VOICE`. All four names from the brief are untouched.
- **Separate streams.** Text arrives on the turn stream and audio is fetched per sentence. Text works with voice off or broken, and the sentence splitter from §3 is reused.
- **Recording.** An `AudioWorklet` captures PCM and the browser builds a 16 kHz mono WAV, 30 seconds at most. This avoids `ffmpeg` in the image. No Web Speech API: in Chrome it sends audio to a third party.
- **Turn-taking: push to talk**, ending on release or after 1.2 s of low RMS. No voice-activity model, because Silero's licence is stated inconsistently.
- **Barge-in.** Pressing the mic or typing during playback stops audio, aborts the turn stream and calls `POST /turn/{id}/truncate` with the characters actually spoken, so the stored reply matches what the student heard.
- **Board.** `S.muted` (set but never read today) gates playback. With voice on, `say()` (`LearnBoard.tsx:260-272`) spreads its word reveal over the clip's duration; with voice off it keeps the 52 ms timer.
- **Narrator.** `evidence` templates are synthesised once per voice and cached on disk in the `speech` volume, so Board reactions add no delay.
- **Onboarding** uses the same `/voice/stt` for "typed or spoken" (ONB-16).

**The spike comes first, because I have not verified any model.** Build the `speech` image twice at most and measure.

| Candidate                                                   | Why it is first in line                                                                 |
| ----------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| sherpa-onnx (Apache-2.0) as the runtime for both directions | ONNX runtime, no PyTorch, one small FastAPI wrapper (about 150 lines, ours)             |
| Whisper `base` or `small`, int8 ONNX, multilingual          | Hindi and English in one model; `base` is about 140 MB                                  |
| Kokoro ONNX (Apache-2.0, 82M, lists Hindi)                  | Fallback: a VITS or Piper-format Hindi and Indian-English voice run through sherpa-onnx |

**Pass bar** (all must hold, on a 4 vCPU machine with no GPU):

1. 20 sentences read by the team (10 Indian English, 10 Hindi or Hinglish, with course codes): at least 17 transcripts keep the meaning. Interview recordings are not used.
2. Speech to text takes at most half the clip's length.
3. Text to speech returns a 15-word sentence in under 700 ms.
4. The image adds at most 1.2 GB; the total stays under 5 GB.
5. Models are baked in at build and the container passes with `--network none`.
6. Every model and voice has an Apache-2.0, MIT or similarly permissive licence, recorded with its URL.

**If the spike fails:** ship text only, leave the flag off, and report the numbers. Nothing else in this spec depends on voice.

## 13. Agent-guided onboarding

**First task: read `prototype/api/onboarding.py` on `wbs/2.5-prototype-1-1`** and reuse its field names and persistence. I have not read it.

**Design: a step machine owned by code, with the model as the voice and the parser.** A free agent loop would break the three-minute target (ONB-01) and the rule that the same input gives the same plan.

- Steps stay as `STEPS` in `frontend/src/base/OnboardingScreen.tsx`: meet, who, goal, sharpen, background, claim, check, time, voice, reveal.
- **Every step completes by tapping, with zero model calls.** `test_onboarding_no_model_path` proves it.
- `POST /onboarding/step` takes `{step, fields?, text?}` and returns `{saved, next, say, options?}`. The `who` step creates the profile (`s-<n>`) and returns its id; steps before it need no `X-Student-Id`. Every field is saved with source "you said" (ONB-11), which fixes the fields the MVP drops today.
- **When the student types or speaks,** one `complete_json(call_type="onboarding_parse", schema=<that step's fields>)` call turns the text into fields, shown back as chips to confirm. A field the schema rejects is asked again by its normal control.
- **Sharpen** (ONB-05, PROF-05): a vague goal gets one `ask_choice` with example roles from the knowledge graph's goals. One question, never a chain.
- **Late joiners** (ONB-16): free text or speech becomes a list of claims, confirmed one by one. Claims are weak evidence (PRN-01).
- `say` is a template per step and voice. The model is not used for wording.
- **Stage B** (ONB-12 to ONB-15) is asked later from the main lane through `ask_choice` and `update_profile`, only when a `propose_change` needs the missing fact. The reply states what the answer buys.

## 14. Quality: evals, traces, numbers

- **Tests** use the existing `Recorder` stub and `tool_reply()` in `professor/tests/conftest.py`. Each test named in §0 is written before its feature. The 105 existing tests stay green.
- **Evals** live in new `professor/evals/`: one YAML file per case (`setup`, `turns`, `expect`) and a runner `python -m professor.evals --model $LLM_MODEL --k 3`.
  - 30 cases to start, in sets: `explain` 6, `clarify` 3, `outside_kb` 3, `injection` 5, `leak` 4 (one with a one-word label, one with a numeric label, one asked through `/btw`), `side_return` 3, `memory` 3, `plan_change` 3.
  - Checks are on outcomes by code: which tools ran, which rows changed, validator results, substrings. No model grades a model.
  - A case passes only if all 3 runs pass. Report the pass rate and first-sentence latency per set.
  - New cases come from real failures seen in testing, not from imagination.
- **Trace.** `GET /api/lab/turns/{id}` returns `meta`: tokens per block, cached tokens, tools and arguments, validators that fired, milliseconds per stage, model, cost from `litellm.completion_cost`, and whether the fallback ran. The admin "Why?" view reads it, and it supplies the latency and token numbers for the report (WNG-23).
- **Injection posture.** Retrieved notes and the preferences box are labelled untrusted. On a turn where `search_notes` returned text and the guard marked the user message untrusted, `propose_change` and `update_profile` are disabled for that turn.

## 15. LiteLLM features: what we use

Read in the installed 1.108.4 and re-checked on the pin in step zero.

| #   | Feature                                                     | Use   | Where or why not                                                                    |
| --- | ----------------------------------------------------------- | ----- | ----------------------------------------------------------------------------------- |
| 1   | `completion` with `tools`, `tool_choice`                    | Yes   | Agent loop (exists)                                                                 |
| 2   | `stream=True`, `stream_options`                             | Yes   | §3                                                                                  |
| 3   | `stream_chunk_builder`                                      | Yes   | Rebuilds tool calls and usage from chunks                                           |
| 4   | `response_format` with a JSON schema                        | Yes   | `complete_json`: segments, session note, onboarding parse                           |
| 5   | `token_counter`                                             | Yes   | §7                                                                                  |
| 6   | `get_model_info` → `max_input_tokens`                       | Yes   | §7; raises for unmapped models, so wrapped                                          |
| 7   | `register_model`                                            | Yes   | Only if the eval model is missing from the cost map                                 |
| 8   | Mapped exceptions                                           | Yes   | `ContextWindowExceededError`, `RateLimitError`, `Timeout` drive §2 and §7           |
| 9   | `cache_control` pass-through                                | Yes   | §7                                                                                  |
| 10  | `usage.prompt_tokens_details.cached_tokens`                 | Yes   | Trace                                                                               |
| 11  | `completion_cost`                                           | Yes   | Trace                                                                               |
| 12  | `reasoning_effort`                                          | Yes   | Already set by `effort_for(call_type)`; low for side and narrator                   |
| 13  | `mock_response`, `mock_tool_calls`                          | Yes   | Evals' dry run; tests keep the `Recorder`                                           |
| 14  | `transcription` with `api_base`                             | Yes   | §12                                                                                 |
| 15  | `speech` with `api_base`                                    | Yes   | §12                                                                                 |
| 16  | `supports_function_calling`, `supports_response_schema`     | Yes   | Start-up check; chat mode drops to `code` if false                                  |
| 17  | `embedding`                                                 | Later | Only if the memory eval needs it                                                    |
| 18  | `parallel_tool_calls`                                       | No    | Set false; ordered writes keep the ledger simple                                    |
| 19  | `Router` fallbacks, `context_window_fallbacks`              | No    | One model env var in the brief; our own retry is enough                             |
| 20  | `Cache`                                                     | No    | The door has its own, with the daily cap wired in                                   |
| 21  | `trim_messages`                                             | No    | Cannot choose what is dropped first                                                 |
| 22  | `experimental_mcp_client`                                   | No    | Our tools are in-process Python; MCP adds a process and a protocol for no gain here |
| 23  | `a2a_protocol`, `responses`, `assistants`, `vector_stores`  | No    | No second agent; Postgres already holds state                                       |
| 24  | `CustomLogger` callbacks                                    | No    | Trace is written by the door; callbacks are an egress risk                          |
| 25  | `rerank`, web `search`, `ocr`, image and video              | No    | Outbound, or not needed                                                             |
| 26  | Proxy features (MCP gateway, realtime, guardrails, budgets) | No    | Proxy-only; a second service to run                                                 |
| —   | `get_max_tokens`, `BudgetManager`                           | Never | §1                                                                                  |

Sarvam appears in LiteLLM for chat only (`llms/openai_like/providers.json`), and `CustomLLM` has no audio methods, which is why §12 uses a local OpenAI-shaped server.

## 16. Build order

Each workstream ends green on `cd professor && pytest` and `cd frontend && pnpm typecheck && pnpm test`.

| #   | Workstream                                                                                           | Depends on | Main files                                                                                                                         |
| --- | ---------------------------------------------------------------------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| W0  | Pin, facts test, egress test                                                                         |            | `pyproject.toml`, `tests/test_litellm_facts.py`, `tests/test_egress.py`                                                            |
| W1  | Student route, streaming, guard, validators, ledger, persona seed, `/state` and hydrate, dock wiring | W0         | `student_api.py`, `llm/door.py`, `guard.py`, `validate.py`, `ledger.py`, `agent.py`, `frontend/src/professor/*`, `base/TopBar.tsx` |
| W2  | Migration 003, threads, lesson runs, `/btw`                                                          | W1         | `migrations/003_professor_live.sql`, `students.py`, `base/LearnBoard.tsx`                                                          |
| W3  | Budget and compaction                                                                                | W2         | `budget.py`, `context.py`                                                                                                          |
| W4  | Memory                                                                                               | W2         | `memory.py`, `students.py`, `base/YouScreen.tsx`                                                                                   |
| W5  | Preferences                                                                                          | W1         | `prefs.py`, `mvp/prefs.ts`                                                                                                         |
| W6  | Plan changes                                                                                         | W1         | `changes.py`, `agent.py`, `mvp/log.ts`                                                                                             |
| W7  | Onboarding                                                                                           | W4, W5     | `onboarding.py`, `base/OnboardingScreen.tsx`                                                                                       |
| W8  | Unprompted lines                                                                                     | W2         | `narrator.py`                                                                                                                      |
| W9  | Evals and trace                                                                                      | W1 to W8   | `professor/evals/`, `server.py`                                                                                                    |
| W10 | Voice spike, then voice                                                                              | W1, W8     | `speech/` (new image), `llm/door.py`, `frontend/src/professor/voice.ts`                                                            |

W3, W4, W5 and W6 touch different files and can run in parallel after W2. `agent.py` is shared by W1 and W6, so W6 starts after W1 merges.

## 17. After approval, and verification

**What I do first**

1. Create `wbs/6.2-professor-live` from `origin/wbs/6.1-integration` in a separate worktree, leaving your `wbs/3.1-kb-ingest` checkout alone.
2. Copy this spec into `docs/architecture/professor-live/` as an index plus one file per workstream, and run `scripts/context-budget.sh` and `scripts/anonymity-check.sh`.
3. Do W0 and stop to show you the egress result, since everything rests on it.
4. Nothing is committed or pushed until you say so. Commits in this repo use the shared identity with no co-author trailer.

**End-to-end check when W1 to W8 are done**

1. `docker compose up`, open `/mvp`, pick a persona.
2. Ask "what should I improve?" in the dock: sentences stream in, cards appear, and the trace shows tokens per block.
3. Open a lesson, reach "Your turn", type `/btw how is a heap different?`: an answer arrives, the lesson resumes at the same beat, and the next main turn's context has no trace of it.
4. Ask "make my sessions 10 minutes": a proposed card with readiness before and after; Approve changes the plan and the Plan screen. Ask to start a card whose prerequisite is unmet: the reply names the prerequisite and offers it. Ask to move a course to another semester: the reply says that is outside what it can change.
5. Say "I work evenings": it appears on You with its source; edit it and it is locked; state the opposite later and the old row shows under "Changed".
6. Run the 60-turn script, then ask for the goal, a constraint and the last check result.
7. Reload mid-lesson: the Board resumes at the saved beat.
8. Stop the model (`LLM_API_BASE` to a dead port): every screen still answers from the code-led path, with no error text.
9. Run the eval set three times and report pass rates, first-sentence latency and tokens per call type.
