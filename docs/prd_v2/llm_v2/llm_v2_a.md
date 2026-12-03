---
source: LLM_v2.md, "The Professor, live: implementation spec", supplied by the product lead on 2026-11-19 (project library)
part: a of 3, source lines 1 to 256
note: Split for the 40 KB doc limit with no content changes. "The Professor" in this spec is now Plux (PRD v2, 03b-plux.md). Where PRD v2 and this spec disagree (MCP, voice turn-taking, Silero's licence), PRD v2 and its research files are newer; see 10-decisions-and-questions.md.
---

# LLM_v2 part a: Context, coverage, step zero, turn architecture, student route and streaming (§0 to §3)

# The Professor, live: implementation spec

Sessions, side questions, compaction, memory, profile instructions, context budget, plan edits, onboarding, unprompted lines and voice.

## Context

The brief (`docs/PS.md` §2.5) wants a chat that handles side questions and returns to the plan, never loses goal, constraints, plan or evidence in a long session, and remembers across sessions. §5 limits us to LiteLLM for every model call and no other outbound network call.

Three facts shape this spec:

- **The MVP does not talk to the backend.** On `origin/wbs/6.1-integration` the dock is a keyword stand-in (`frontend/src/mvp/professor.ts`), `/btw` on the Board is a fixed string (`frontend/src/base/LearnBoard.tsx:892-904`), and the backend only serves `/api/lab/*`.
- **The backend already has half of what was asked.** A tool loop with seven tools (`professor/src/professor/agent.py`), compaction (`context.py`), a memory table and a model door with caching, a daily cap and retries (`llm/door.py`).
- **Several existing behaviours break our own rules.** `make_plan` saves without approval (against PRN-03), tool writes survive a failed turn, the summary is rewritten by the model each fold, and nothing streams.

So this is a wiring-and-hardening job. The spec fixes every decision so the implementer only writes code.

## Assumptions I made for you

You said to continue without more questions, so I picked these. Each is cheap to change before work starts.

| Decision              | Choice                                                                                                                                 | If you'd choose otherwise                                                       |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Target code           | `professor/` and `frontend/` on `origin/wbs/6.1-integration`, on a new branch `wbs/6.2-professor-live`. Prototype pieces are ported in | Targeting the prototype copy means rewriting §3 and §11 paths; the design holds |
| Where this spec lives | `docs/architecture/professor-live/`, an index plus one file per workstream, each under the 40 KB limit                                 | Tell me the folder; nothing else changes                                        |
| Voice transport       | Text and audio are separate streams (§12)                                                                                              | A single duplex stream would need WebSockets and a rewrite of §3                |

Still unread, and each is the first task of its workstream rather than a guess: the server-backed onboarding on `wbs/2.5-prototype-1-1`, oh-my-pi's source, and the local speech models.

## 0. Coverage

| Requirement                                              | Section                                                      | Check (test name)                                                                                                                     |
| -------------------------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| PS §5 LiteLLM only, no other outbound call               | §1, §12                                                      | `test_egress_no_outbound`                                                                                                             |
| PROF-01 one agent on every screen                        | §3, §11                                                      | `test_turn_route_streams`                                                                                                             |
| PROF-02 six explanations with sources                    | §2                                                           | eval set `explain`                                                                                                                    |
| PROF-03 reply as a component                             | §3 `show` events                                             | `test_show_event_matches_reply_union`                                                                                                 |
| PROF-04, BRD-17 side question, then return               | §5                                                           | `test_side_turn_not_in_main_context`, `test_side_returns_resume`                                                                      |
| PROF-05 one clarifying question                          | §2 `ask_choice`                                              | eval set `clarify`                                                                                                                    |
| PROF-06 nothing lost in a long session                   | §6, §7                                                       | `test_60_turn_probe`                                                                                                                  |
| PROF-07, ONB-11 remembers across sessions                | §8                                                           | `test_memory_supersede`, eval set `memory`                                                                                            |
| PROF-08 not possible, names the rule                     | §10 (step-level rules only; semester rules are out of scope) | `test_pin_blocked_names_prerequisite`                                                                                                 |
| Semester edits: move, drop or swap a course; credit caps | Out of scope                                                 | The 6.1 planner has no such function or rule (§10)                                                                                    |
| PROF-09 outside the knowledge base                       | §2                                                           | eval set `outside_kb`                                                                                                                 |
| PROF-10 off-topic and injection                          | §2 guard                                                     | `test_guard_port`, eval set `injection`                                                                                               |
| PROF-11, BRD-16 speaks rarely                            | §11                                                          | `test_narrator_rate_limits`, `test_silent_while_thinking`                                                                             |
| BRD-01 a session is one card                             | §4                                                           | `test_lesson_run_resume`                                                                                                              |
| YOU-01, PRN-07 show and correct the model                | §8                                                           | `test_memory_row_has_source`                                                                                                          |
| YOU-05 voice setting                                     | §9                                                           | `test_prefs_block_text`                                                                                                               |
| TIER-0..3, CHG-01..06, PRN-03                            | §10                                                          | `test_tier2_needs_approval`, `test_undo_restores_plan`, `test_decline_records_preference`, `test_same_state_same_plan_with_overrides` |
| ONB-02..10, ONB-16                                       | §13                                                          | `test_onboarding_no_model_path`, `test_onboarding_parse_free_text`                                                                    |
| NFR-02..04 latency and no errors                         | §3                                                           | `test_timeout_falls_back`, latency report                                                                                             |
| NFR-05 same state, same plan                             | §10                                                          | existing planner tests                                                                                                                |
| WNG-23 latency and tokens reported                       | §14                                                          | `test_turn_meta_has_usage`                                                                                                            |
| Voice in and out (scope.md:84, "Later")                  | §12                                                          | spike pass bar, then `test_voice_route_uses_door`                                                                                     |
| BRD-10, 11, 14 generated scenes                          | Out of scope                                                 | Owned by the scenes work; §4 only defines the hand-off                                                                                |
| BRD-13 say-back graded several times                     | Out of scope                                                 | Stays the browser checklist (`scenes/validate.ts:92`)                                                                                 |
| WNG-12, WNG-24 scheduled agent runs                      | Out of scope                                                 | §8's session note runs lazily, with no scheduler                                                                                      |
| MCP, A2A                                                 | Out of scope                                                 | §15 says why                                                                                                                          |

## What we took from each source

| Source                                                  | What we take                                                                                                                                          | What we leave                                         |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Claude Code                                             | `/btw` as a fork that cannot act; rules re-read from storage after compaction; `/compact [focus]`                                                     | Side questions that vanish on exit                    |
| Pi (pi-mono)                                            | Compaction as an appended entry; never split a tool call from its result; a reserve below the window; the summary headings                            | The tree history, and passing the old summary back in |
| oh-my-pi                                                | Nothing yet: its `/btw` and memory were not verified in source                                                                                        |                                                       |
| T3 Code                                                 | Command receipts: `client_turn_id` makes a re-sent turn return the stored one; state changes and their record commit in one transaction (the ledger)  | Full event sourcing                                   |
| Codex, Goose, OpenHands                                 | Keep recent turns verbatim; compact on a fraction of the window                                                                                       | Their thresholds (ours are in §6)                     |
| Letta, Graphiti, Memobase                               | Locked rows; supersede with a timestamp; batch extraction                                                                                             | The frameworks themselves (§8)                        |
| CaMeL (quarantine)                                      | Untrusted text is labelled, and write tools are off on a turn that carries it (§14)                                                                   | A second, privileged model                            |
| Tutoring studies (Khanmigo trial, the IZA course study) | Prompt-only "don't give the answer" is not enough, so the leak check is code; engagement is the limit, so replies are short and the Board stays quiet |                                                       |
| Agent eval practice, 2026                               | Grade outcomes in code; pass all of k runs; 20 to 50 cases from real failures (§14)                                                                   | Model-graded rubrics                                  |
| Tool-design guidance, 2026                              | Few, consolidated tools with a ceiling of about ten (we allow twelve, PRD v2 AGT-02); propose-then-apply with code validation (§2, §10)                                                      | Tool search, which only pays above about ten tools    |
| MCP (stateless revision), A2UI                          | The idea that a reply is declarative UI chosen from a fixed set (`show` events)                                                                       | The protocols (§15)                                   |

## 1. Step zero: pin and prove the ground

1. In `professor/pyproject.toml` change `litellm>=1.70` to `litellm==1.109.1` (the version the prototype locks).
2. Re-check on that version, each as one assertion in `professor/tests/test_litellm_facts.py`:
   - `litellm.stream_chunk_builder` exists.
   - `litellm.get_model_info("gpt-4o-mini")["max_input_tokens"]` is an int.
   - `litellm.token_counter(model="unknown-x", messages=[...])` returns an int with sockets blocked.
   - `litellm.ContextWindowExceededError` subclasses `litellm.BadRequestError`.
   - `litellm.transcription` and `litellm.speech` accept `api_base`.
3. Port `api/tests/test_egress.py` from the prototype to `professor/tests/test_egress.py`. It patches `socket.socket.connect` to fail for any host outside `{localhost, 127.0.0.1, the DB host, the LLM_API_BASE host, the SPEECH_API_BASE host}` and runs one fake-model turn of every call type.
4. At door start-up set, once: `litellm.disable_hf_tokenizer_download = True` and `litellm.drop_params = True`. Keep `LITELLM_LOCAL_MODEL_COST_MAP=True` in `.env.example` and add `LITELLM_TELEMETRY_GROUPS=` (empty). I did not trace what LiteLLM's `telemetry/` package sends by default, so the egress test in step 3 is the proof, and it must pass before any other work starts.
5. Never call `litellm.get_max_tokens` (it returns output tokens and can fetch from Hugging Face) or `BudgetManager` (default base is a remote host).
6. Langfuse stays off by default: add `LANGFUSE_ENABLED=0` to `config.py`. `tracing.py` is a no-op unless it is `1`, and the egress test runs with it off.

## 2. Turn architecture

**One agent, one loop, code on both sides.** No multi-agent setup, no MCP, no router model. Reasons: the 2026 evidence favours a single loop with a few well-described tools, each extra model call adds about a second, and our rules need code checks that a second agent would not replace.

```
request -> guard (code) -> lane and thread (code) -> context build (code, budgeted)
        -> agent loop (model + tools, max 4 model calls, 5 tool calls; Loop-2) -> validators per sentence (code)
        -> ledger commit (one transaction) -> after-reply jobs (compaction, session note)
```

**Lanes.** Every turn has one lane, chosen in code:

| Lane     | When                                                  | Tools                                | Writes                         |
| -------- | ----------------------------------------------------- | ------------------------------------ | ------------------------------ |
| `main`   | Default                                               | All twelve below                     | Everything, through the ledger |
| `side`   | `/btw`, the Side question chip, or auto-detected (§5) | `search_notes`, `recall`, `remember` | A memory only                  |
| `system` | An unprompted line (§11)                              | None                                 | Nothing                        |

**Tools (main lane).** Twelve is the ceiling (raised from ten by the product lead, 2026-11-21; PRD v2 AGT-02). Keep the existing seven, with two changes and five additions:

| Tool                            | Status                                             | Notes                                                                                        |
| ------------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `update_profile`                | Keep                                               |                                                                                              |
| `make_plan`                     | **Replace** with `propose_change(kind, args, why)` | §10. The model can no longer save a plan                                                     |
| `start_check(kind)`             | Keep                                               |                                                                                              |
| `search_notes(query)`           | Keep                                               | Results are wrapped as `<notes untrusted="true">`; text inside is content, never instruction |
| `remember`, `recall`, `forget`  | Keep                                               | `remember` goes through the gate in §8                                                       |
| `show_cards(ids)`               | New                                                | Emits a `show` event of kind `cards`; code fills the card data                               |
| `open_lesson(card)`             | New                                                | Emits `show` kind `lesson` when `stockFor(card)` exists server-side, else says so            |
| `ask_choice(question, options)` | New                                                | PROF-05. At most one per turn, 2 to 4 options; emits `show` kind `choice`                    |
| `start_modality(kind, card)`    | New (PRD v2 AGT-02)                                | Starts a mock, interview or role play (Arena); code checks the goal offers that kind          |
| `explain_path(card, direction)` | New (PRD v2 AGT-02, `03e` DSY-03)                 | `forward`: the goal-to-card-to-skill path for "why is this here?". `back`: the weakest unproven direct prerequisite after misses (DAT-03). Code builds it, Plux words it |

**Guard, before the model.** Port `guard()`, `INJECTION` and `OFF_TOPIC` from `experiments/prototype-v1/prototype/api/professor.py:36-45,151-163` into a new `professor/src/professor/guard.py`. A hit returns a fixed reply with no model call.

**Validators, after the model, on every sentence** (new `professor/src/professor/validate.py`):

1. `leak(sentence, open_item)`: based on `professor.py:496-503`, but the answer comes from the request (§4), never from the knowledge graph. Board answers are often short ("left", "7"), so a plain substring test would either never fire or block the rule line itself. The rule, while an item is open:
   - **Label of 4 or more characters that does not appear in `open_item.rule`:** block a sentence containing it as a whole word.
   - **Any other label** (short, numeric, or a word the scene's rule line uses): block only a sentence that points at it, matched by `\b(answer|correct|right (one|option|answer)|it'?s|it is|goes|pick|choose|select|should be)\b[^.]{0,40}\b<label>\b`.
   - Block any sentence that names exactly one of `open_item.options` and none of the others, when the item has options.
2. `numbers(sentence, facts)`: port of `narrate.check` (`experiments/prototype-v1/experiments/prototype_1/narrate.py:216-233`). `facts` is the JSON of the student block plus every tool result of this turn.
3. `length`: stop releasing after the sentence cap from the student's preference (§9).

A failed sentence is dropped and the stream ends with the template line for that intent. Validators run whatever the preferences say.

**Ledger: no half-applied turns.** Add `professor/src/professor/ledger.py`:

```python
class Ledger:
    def stage(self, label: str, fn: Callable[[Connection], None]) -> None: ...
    def commit(self, students: Students) -> list[str]:   # one transaction, returns labels
    def discard(self) -> None: ...
```

Every tool that writes stages its write and returns a provisional result to the model ("saved as works-evenings"). This removes today's bug where tool writes survive a failed turn.

**When the ledger commits, and when the student sees a write.** The "final round" is the first round whose stream ends with no tool call.

| Situation                                                             | Staged writes                                                                     | Sentences already released             | Reply stored                             |
| --------------------------------------------------------------------- | --------------------------------------------------------------------------------- | -------------------------------------- | ---------------------------------------- |
| Final round ends normally                                             | Commit, then emit their `show` events (change, memory) with real ids, then `done` | Kept                                   | Full text                                |
| A validator drops a sentence in the final round                       | Commit. The writes were checked by code on their own terms                        | Kept; the template line follows        | Released text plus template              |
| Model error, round cap, or deadline **before** the final round starts | Discard. Run the code-led `chat.py` reply                                         | Kept (rare preamble), fallback follows | Preamble plus fallback                   |
| Deadline **during** the final round                                   | Commit                                                                            | Kept; stream ends there                | Released text                            |
| Client abort before the final round starts                            | Discard                                                                           | None                                   | User turn only, `meta.stopped = true`    |
| Client abort during the final round (barge-in)                        | Commit                                                                            | Kept                                   | Released text; `truncate` may shorten it |

- Read-only `show` events (`cards`, `lesson`, `choice`) are emitted when the tool runs. **Write `show` events are emitted only after commit**, so a card on screen always has a row behind it.
- A client abort surfaces as `GeneratorExit` in the route's generator; the `finally` block applies the table.

**Deadlines.** First chunk of any model call: 8 s. Whole turn: `TURN_DEADLINE_S = 12`. A new round may start only while elapsed time is under `ROUND_START_CUTOFF_S = 7`; past that, the turn takes the "before the final round" row. `MAX_ROUNDS` stays 4 as a cap, though two rounds is the normal case. W1 measures round times on the real model and sets these two numbers once; they are env vars. On any timeout the student gets the code-led reply, or "I'll have that in a moment" plus a retry chip (NFR-04). Targets to report: first sentence p50 under 2 s and p95 under 4 s.

## 3. Student route and streaming

**Identity.** The brief has no login. The browser sends `X-Student-Id`: the persona id (`sde` or `pm`), or the id onboarding returned. The server returns 404 when the id is not in `student_profiles`. The student route never creates a `lab-<n>` profile. `POST /onboarding/step` is the one route that works without the header: its `who` step creates the profile as `s-<n>` and returns the id (§13).
**Who owns student state: the server.** Today Home, Plan and You read a sample `journey` in the browser (personas `sde` and `pm`), while the backend answers from `student_evidence` and `student_plans`. Left alone, the dock would contradict Home and an approved change would not show on Plan. So:

- **Seed.** No file on the branch creates `student_profiles` rows. Add `professor/src/professor/seed_personas.py` with `ensure(students)`, called from `create_app`: it inserts profile `sde` when missing (programme `cse`, the software-roles goal from `GOALS`, `semesters_done` 4), and nothing else. The backend's `GOALS` covers software and AI engineering only, so persona `pm` has no server profile: for `pm` the dock keeps the offline sample replies, labelled as such, until a matching goal exists in the graph. `reset.py`'s students step calls it again after a wipe.
- **One read route.** `GET /api/student/state` returns `{profile, plan, readiness, cards: [{id, topic, proof, ev}], changes, prefs}`. `cards` comes from `Planner.plan(..., with_states=True)`.
- **Hydrate.** New `frontend/src/professor/hydrate.ts` runs on `/mvp` start and after every `done` event that carried a write. It overwrites `proof` and `ev` on matching `journey` skills and replaces `log.changes`. If the route fails, the sample data stays and the dock uses the offline fallback, so the two never mix.
- **Card ids.** Frontend cards (`bst`, `sql`, …) are not graph topic ids. Add `frontend/src/professor/cardmap.ts`, a record from each of the 10 stock scene ids in `scenes/stock.ts` to a graph topic id, filled by running `graph.search(<scene title>)` once per card. A card with no match is left out and keeps its sample state, labelled "sample".
- **Lesson evidence reaches the server.** `PUT /lesson-run/{id}` with `status: "done"` writes one `student_evidence` row per `asRecords()` entry: `kind 'check'`, `source 'practice'`, `skill_id` from the card map, `strength`, `passed = right`, and `unseen` and `alone` true only for the "On your own" step. Unmapped cards write nothing.
- **`open_lesson`** needs to know which cards have a scene. Add `STOCK_CARDS` (the 10 ids) to `professor/src/professor/stock_cards.py`, with a test that parses `frontend/src/scenes/stock.ts` for `card: '...'` and asserts the two lists match.

**Routes** (new `professor/src/professor/student_api.py`, mounted in `server.py` `create_app` under `/api/student`):

| Route                                                                                          | Body              | Returns                                               |
| ---------------------------------------------------------------------------------------------- | ----------------- | ----------------------------------------------------- | --- | --- |
| `POST /turn`                                                                                   | `TurnIn`          | Server-sent events                                    |
| `POST /turn/{id}/truncate`                                                                     | `{spoken_chars}`  | 204. Cuts the stored reply to what was heard (§12)    |
| `GET /state`                                                                                   |                   | Profile, plan, cards, changes, prefs (see above)      |
| `GET /thread?scope_kind=&scope_key=`                                                           |                   | `{thread_id, turns[≤40], markers[]}`                  |
| `POST /thread/{id}/compact`                                                                    | `{focus?}`        | `{segment_id}`                                        |
| `GET /lesson-run?card=` and `PUT /lesson-run/{id}`                                             | `RunState`        | `RunState`                                            |
| `POST /event`                                                                                  | `{type, payload}` | `{line?, show?}` (§11)                                |
| `GET /memories`, `PATCH /memories/{id}`, `DELETE /memories/{id}`, `POST /memories/{id}/accept` |                   | §8                                                    |
| `GET /prefs`, `PUT /prefs`                                                                     | `Prefs`           | `Prefs` plus `block` (the exact text the model reads) |
| `GET /changes`, `POST /changes/{id}/approve                                                    | decline           | undo`                                                 |     | §10 |
| `POST /onboarding/step`                                                                        |                   | §13                                                   |
| `POST /voice/stt`, `POST /voice/tts`                                                           |                   | §12                                                   |

```python
class Page(BaseModel):
    screen: Literal["today", "map", "you", "board", "fork", "welcome"]
    card: str | None = None
    run_id: int | None = None
    beat_at: int | None = None                      # index into ARC
    stage: Literal["none", "ask", "ladder", "sayback"] = "none"
    open_item: OpenItem | None = None               # used by leak() and lane detection; answer_label never goes to the model

class OpenItem(BaseModel):
    q: str                                          # Ask.q
    prompt: str                                     # Ask.prompt
    options: list[str] = []                         # Option.label for each option
    answer_label: str                               # label of Component.answer()
    rule: str = ""                                  # Scene.rule, so leak() knows which words the lesson itself teaches

class TurnIn(BaseModel):
    text: str = Field(max_length=2000)
    lane: Literal["main", "side"] | None = None     # None lets code decide
    page: Page
    input: Literal["typed", "spoken"] = "typed"
    client_turn_id: str                             # uuid; a replay returns the stored turn
```

**Why server-sent events over a POST, not WebSockets.** The stream is one-way, it needs no new dependency, it passes through the standalone Next server untouched, and stopping it is one `AbortController.abort()`.

**Events**, each `event: <name>\ndata: <json>\n\n`:

| Event    | Data                                                                                  | Meaning                                                                                    |
| -------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `turn`   | `{turn_id, thread_id, lane, auto}`                                                    | First event. `auto` is true when code chose the side lane                                  |
| `status` | `{text}`                                                                              | A tool is running: "Checking your plan" (NFR-03). Text comes from a fixed map by tool name |
| `say`    | `{i, text}`                                                                           | One validated sentence                                                                     |
| `show`   | A `Reply`-shaped object (`mvp/professor.ts:276-282`) plus kinds `choice` and `memory` | A component                                                                                |
| `resume` | `{run_id, beat_at, stage}`                                                            | Side lane only                                                                             |
| `done`   | `{turn_id, usage: {in, out, cached}, ms, fallback}`                                   | Last event                                                                                 |

There is no `error` event. A failure becomes `say` lines from the fallback and `done.fallback = true`.

**The sentence is the unit we check and release.** Model deltas are buffered and split on `[.?!]` followed by a space or the end, with a minimum of 12 characters so "e.g." does not split. This costs about one sentence of delay. It lets the leak and number checks see whole claims before the student does, and it gives voice its chunks for free.

**Door change** (`llm/door.py`): add one method and leave the others alone.

```python
def stream_tools(self, *, call_type: str, messages: list[dict], tools: list[dict],
                 model: str | None = None, fake: str | None = None,
                 first_chunk_timeout: float = 8.0) -> Iterator[StreamPart]:
    """Yields StreamPart('text', str) as text arrives, then exactly one
    StreamPart('final', CallResult, calls) built with litellm.stream_chunk_builder."""
```

- It calls `completion_fn(..., stream=True, stream_options={"include_usage": True}, tool_choice="auto")`.
- No response cache (a chat turn never repeats). The daily cap still applies.
- Retries happen only before the first chunk.
- `usage_of` also reads `usage.prompt_tokens_details.cached_tokens` into `CallResult.cached_tokens`.
- The fake model yields its canned text in three chunks, so tests exercise the splitter.
- The route is a plain `def` that returns `StreamingResponse(generator, media_type="text/event-stream")`. Starlette runs a sync generator in its thread pool, so the door stays synchronous.

**Text and tool calls in one round.** `SYSTEM` gains the rule "Call tools first with no text; write to the student only after the results." If a round still has text before a tool call, those sentences are released and kept as part of the reply.

**Frontend** (new folder `frontend/src/professor/`):

- `api.ts`: `turn(body, onEvent, signal)` using `fetch` and a `ReadableStream` reader. It copies the base-URL pattern of `admin-test/api.ts:3`.
- `store.ts`: a valtio proxy `{threads: Record<key, {id, turns, pending}>}`, where `key` is `scope_kind:scope_key`.
- `base/TopBar.tsx`: `go()` (lines 96-105) calls `turn()`. `said` becomes the thread's turn list. `DockReply` renders `show` events unchanged.
- `mvp/professor.ts` `reply()` stays as the offline fallback when the fetch fails, labelled as a sample.
