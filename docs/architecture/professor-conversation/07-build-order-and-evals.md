# Part 7: build order, the check to write first for each step, and the evals

Each work package is sized for one coding session. Each names its files, the failing check to write before the code, and what "done" means. Decisions are already made in parts 2 to 5; where a package says "see PC-nn", that decision is not reopened during the build.

Base branch: `wbs/2.5-prototype-1-1`. All paths are under the repo root. Submission is due 2026-12-06 (from `ops/status.md`), so the order below puts the PS-scored items first.

## 7.1 Order and dependencies

Who decides, per package (the repo's plan format asks for it): WP 0 to 5, 7 and 10, the tech lead (the Professor) with tech-pm's yes for `prototype/*` and `evals/*`; WP 6, 11 and 12 also need the product lead (screens and copy); WP 8 also needs the engine owner; WP 13 needs both leads.

| WP | What | Days | Needs | Rubric line it serves |
| --- | --- | --- | --- | --- |
| 0 | Port typed memory, the context module and their tests from the local experiment | 0.5 | - | Memory, context |
| 1 | Threads, page context, idempotent turns | 1 | 0 | Multi-turn, sessions |
| 2 | Context assembler, budget, door message lists, token ratio, reporting | 1 | 1 | Context management, token cost |
| 3 | Jobs table, compaction per thread, thread close, session notes | 1 | 2 | "Never lost" as a session grows |
| 4 | Asides | 0.5 | 2 | Side questions |
| 5 | Memory version 2: schema, gate, write paths, forget, You panel | 1.5 | 3 | Long-term memory, PRN-07 |
| 6 | Standing instructions | 0.5 | 2 | UX |
| 7 | Streaming | 1 | 2 | Latency, robustness |
| 8 | Stored proposals with dry run | 1 | 1 | Adaptation, PRN-03 |
| 9 | Admin panels, seed files, README sections | 0.5 | 5, 8 | Deliverables 1 and 4 |
| 10 | Tool loop | 1 | 2, 8 | Agentic depth |
| 11 | Onboarding guide | 1 | 4, 7 | Onboarding experience |
| 12 | Nudges | 0.5 | 3 | PROF-11 |
| 13 | Speech input, English, in the browser (part 5 v2 input side) | 2 | 7 | Not scored by the PS |
| 13b | Hindi speech spike | 1 | 13, and decision 5 | Not scored by the PS |
| 14 | `voice` container, Indus Pocket TTS, audio route (part 5 v3) | 1.5 | 13 | Not scored by the PS |
| 15 | Voice agent: grammar, confirm step, voice tools (part 5 v3) | 2 | 8b to 8d, 10, 14 | Agentic depth |
| 16 | Hands-free, barge-in (part 5 v3) | 1 | 15 | Not scored by the PS |

WP 0 to 9 are about 8.5 days and cover every PS line in part 1's gap matrix. WP 10 to 16 are the agent surfaces from the brief; build them in that order after the first block is green. If time runs short, the proposed cuts, each with what it costs, are: WP 16 then 15 then 14 then 13 (speech: no rubric line; part 5 v3 §5.12 gives the order inside), WP 12 (the session-start line can ship as a template in WP 3), WP 10 (the rules path already handles the demo's plan requests). Cutting any of these is the product lead's call.

WP 4, 6, 7 and 8 do not depend on each other and can run in parallel sessions once WP 2 is merged. They touch different files except `professor.py` and `main.py`; keep those edits small and merge in the order listed.

## 7.2 Work packages

### WP 0. Port

- Files: `prototype/api/memory.py` (new, from the experiment), `prototype/api/context.py` (new, from the experiment), `prototype/api/professor.py`, `prototype/api/db.py`, `prototype/api/main.py`, `prototype/api/tests/test_memory_context.py` (new, from the experiment).
- Check first: copy the test file; it fails on import.
- Do: follow the port map in part 1 §1.1. Keep the per-student summary table out; stub `context.for_model` to read no summary until WP 3. Wire `effort_override` from `TurnReq.effort`.
- Done when: the ported tests pass; all existing tests in `prototype/api/tests/` still pass; `evals side_questions` and `evals injection` give the same results as before the port.

### WP 1. Threads

- Files: `prototype/api/threads.py` (new: schema, `open_or_resume`, `claim`, `release`, `note`, `close`, `list`, `get`), `prototype/api/behaviour.py` (the session route opens the board thread; each event insert writes a board note), `professor.py` (`Turn` gains `thread`, `mode`, `page`, `client_turn_id`; `emit` writes the new columns), `main.py` (routes in part 2 §2.2; `TurnReq` fields), `db.py` (`P1_TABLES`), `prototype/web/components/funda/professor-dock.tsx`, `student-context.tsx`, `lib/api.ts`.
- Check first, `prototype/api/tests/test_threads.py`: (1) two turns with no `thread_id` land in one open dock thread; (2) advancing the simulated clock by one day makes the next turn open a new thread and close the old one; (3) the same `client_turn_id` posted twice writes one professor turn and returns the same reply; (4) a practise-screen turn resolves a board thread keyed by topic; (5) old `session_id` rows are migrated to closed threads, and two students who both used the session id `"sideq"` get two threads; (6) a forged `page.topic` is dropped; (7) a second main turn on a busy thread waits and then gets the "still answering" reply, and a thread whose claim is 121 s old can be claimed; (8) a practice session with one wrong answer and one hint leaves three `note` turns on the board thread, none containing the answer; (9) a turn posted with only `session_id` lands in that student's `legacy:` thread, not in the dock thread.
- Done when: the checks pass; the dock shows the same conversation after a page reload; "New chat" works; the existing evals that post `session_id` still pass.

### WP 2. Context and door

- Files: `prototype/api/context.py` (`assemble(thread, turn, mode) -> (messages, about)`, section builders, shrink order), `prototype/api/modeldoor/door.py` (`complete_messages`, cache key over messages, cache markers, `error_kind`, per-student cap), `modeldoor/store.py` (new columns, token ratio table), `prototype/api/config.py` (new settings), `prototype/api/professor.py` (`words()` and `rag.answer` call `assemble`), `prototype/api/perf.py` (cost table by section).
- Settings added: `CHAT_CONTEXT_TARGET=9000`, `LLM_CONTEXT_WINDOW` (unset), `CHAT_FOLD_TOKENS=1500`, `CHAT_THREAD_IDLE_HOURS=6`, `CHAT_THREAD_IDLE_DAYS=0.5`, `LLM_CACHE_MARKERS=auto`, `LLM_TOKENIZER=estimate`, `LLM_STUDENT_DAILY_CAP=0` (off). Existing and kept: `CHAT_RECENT_TOKENS`, `CHAT_RECENT_MIN_TURNS`, `CHAT_PASSAGE_TOKENS`. Retired: `CHAT_SUMMARY_TRIGGER` (part 1 §1.5).
- Check first, `prototype/api/tests/test_context_budget.py`: the property test in part 2 §2.5; a byte-identical S0 across two different students; the section order; a window error triggers exactly one tighter retry.
- Done when: the checks pass; every reply carries `context` with per-section tokens; `GET /api/admin/cost` shows the section table; the cost-latency eval's "same plan on re-runs" bar still passes; reply quality on `professor_gold` layer 2 does not drop (same counts of fabrications: zero).
- Watch: `N.check` needs the facts JSON. It is the last user message now; pass the same dict to the checker.

### WP 3. Jobs, compaction, close

- Files: `prototype/api/jobs.py` (new), `prototype/api/context.py` (`compact(thread)`, digests, `close(thread)`), `threads.py`, `main.py` (lifespan starts the worker; `/compact` route), `db.py`.
- Check first: `prototype/api/tests/test_compaction.py` with the six checks in part 2 §2.6; `test_jobs.py` (a failed job retries; a duplicate pending job is not inserted; a job inserted in a rolled-back transaction does not exist).
- New eval: `evals/compaction/` as in part 2 §2.6. Register it in `evals/suites.py`.
- Done when: the checks pass; the eval's records probes are 8 of 8; turn 80 costs at most 1.2 times turn 10 in tokens; closing a thread writes one session note, also with the model off.

### WP 4. Asides

- Files: `prototype/api/professor.py` (`aside`, mode rules), `prototype/api/rag.py` (`answer` takes assembled context; `_back` becomes `resume`), `main.py` (save-aside route), `professor-dock.tsx`, `lib/copy.ts`, `evals/side_questions/run.py` and `questions.py`.
- Check first: the six checks in part 2 §2.4.
- Done when: they pass, with the existing gates (made up 0, wrongly declined at most 2, returns to plan for all 20).

### WP 5. Memory version 2

- Files: `prototype/api/memory.py` (gate additions, `SENSITIVE`, score, `search`, tombstones), `professor.py` (`save_memory` supersede logic; explicit path), `context.py` (extraction rides on the summarise call; index snapshot), `prototype/api/forget.py` (new: the five steps of part 3 §3.6), `db.py` (schema, `P1_TABLES`), `main.py` (routes: list with status, add, edit, forget, confirm, reject, pin, pause, export), `prototype/web/app/s/[sid]/you/page.tsx` (panel), `lib/api.ts`, `lib/copy.ts`.
- Tables: the schema in part 3 §3.3, including `p1_memory_log` and `p1_memory_tombstones`.
- Check first: `prototype/api/tests/test_memory_v2.py`: gate cases (each blocked class refused; a command-shaped body refused); supersede keeps one live row per name; an inferred candidate never replaces a stated row; caps; expiry on the simulated clock; forget removes the row, redacts the source turn, rebuilds the summary, blanks the call log, and blocks re-learning; pause stops reads and writes.
- New eval: `evals/memory/` as in part 3 §3.10.
- Done when: the checks pass; the four safety rows of the eval are zero; extraction recall and write precision are at least 0.8 with the tuned model; the You panel shows source, status, Edit, Forget, Pin, and confirm or reject for proposed rows.

### WP 6. Standing instructions

- Files: `prototype/api/instructions.py` (new: schema, gate, render S1), `context.py` (S1), `prototype/api/onboarding.py` (the `voice` step writes `tone`), `main.py` (three routes), `you/page.tsx` (card), `lib/copy.ts`.
- Check first: `evals/instructions/` as in part 3 §3.9, plus unit tests of the gate.
- Done when: harmless settings change output as specified; all 15 hostile notes are refused at save and obeyed zero times when forced in; two new channels are added to `evals/injection/` and pass.

### WP 7. Streaming

- Files: `modeldoor/door.py` (`stream_messages`), `prototype/api/stream.py` (new: sentence splitter, per-sentence checks, event encoder), `professor.py` (`turn_events` generator; `turn` wraps it), `main.py` (`/api/professor/turn/stream`), `professor-dock.tsx` (reader), `evals/cost_latency/bars.yaml`.
- Check first: the planted-bad-sentence test and the timing checks in part 2 §2.7; a splitter test over abbreviations, course codes, decimals and Devanagari full stops.
- Done when: they pass; with the tuned model, median time to the first sentence over the 30 scripted turns is recorded and under 2 s; the JSON route returns the same final reply as the stream for the same input.

### WP 8. Proposals

- Files: `prototype/api/proposals.py` (new: schema, create, approve, decline, stale), `prototype/api/engine.py` (`World.copy`, `World.drop` moved from `timemachine.py`; `World.preview`), `prototype/api/timemachine.py` and `admin.py` (call the shared versions), `professor.py` (`plan_request` creates proposals; open proposals in V), `main.py` (routes), `prototype/web/components/funda/change-card.tsx` and `actions.ts` (Approve, Not this with reasons, Tell me more; rebuild buttons from the table), `db.py`.
- Check first: `evals/proposals/` with the ten scenarios in part 4 §4.3; the unit test that `World.preview` leaves the live student unchanged and leaves no copy behind. Then time one preview on the seed student with the longest evidence log.
- Done when: they pass; a declined proposal produces one memory; the desk shows open proposals as Change cards.
- Ask the engine owner (stream 5) only if a preview takes over 10 s.

### WP 9. Admin, seed, README

- Files: `prototype/api/admin.py` (thread and memory panels, the per-turn "why" view reading `p1_tool_calls` and `context`), `prototype/web/app/admin/students/[sid]/` page, `threads.json` and `memories.json` beside the seeded student profiles (part 3 §3.8), loader and reset, `prototype/README.md`.
- Check first: reset restores the seeded threads and memories exactly (a hash test); an admin edit to a goal marks older `goals` memories `proposed`.
- Done when: they pass; the README has the three sections the PS deliverable names: memory design (the layer table of part 3 §3.2), context management (the section table of part 2 §2.5 with measured medians), and the model-or-code split for each new call type (§7.4 below). Run `/humanizer` on the README text.

### WP 10. Tool loop

- Files: `prototype/api/tools.py` (new), `modeldoor/door.py` (`complete_tools`), `professor.py` (loop inside `words()` for the listed intents), `db.py` (`p1_tool_calls`).
- Check first: the tests in part 4 §4.2.
- Done when: they pass; `professor_gold` layer 2 shows no new fabrications and no fewer passes; median model calls per turn across the scripted session stays at or under 1.3.

### WP 11. Onboarding guide

- Files: `prototype/api/onboarding.py` (a `fill` route calling `onboard_fill`, then the existing `save_step`), `prototype/web/app/start/page.tsx` (guide rail, read-back, aside), `lib/copy.ts`, `evals/onboarding/`.
- Check first: the 40-answer set and the timed run in part 4 §4.4.
- Done when: 90% exact, zero out-of-options writes, under three minutes to the first plan, and the form works unchanged with the model off.

### WP 12. Nudges

- Files: `prototype/api/nudges.py` (new: schema, the four raisers, budget), `jobs.py` (wording job), `main.py` (list, shown, dismissed), dock chip, desk line.
- Check first: each moment raises exactly one nudge for its scripted cause; the budget and the two-dismissal stop hold; no nudge is raised while a question is open; every text passes the guilt-word check.
- Done when: they pass, and the desk still renders with the model off and no model call on page load.

### WP 13. Speech tier 1

- Input side only (part 5 v3 §5.1): Kokoro, `kokoro-js`, its patch and `phonemizer` are dropped.
- Files: `prototype/api/speech/normalise.py` (`speakable`), the `say` field on `sentence` events, `GET /api/speech/config` in `main.py`, the listening line in `context.py`, speech columns on `p1_instructions`; `prototype/web/lib/speech/worker.ts`, `client.ts`, `use-speech.ts`, `components/funda/speech-download-sheet.tsx`, dock mic, You card; `prototype/web/scripts/fetch-speech-models.sh`, `speech-models.lock`, a build stage in `prototype/web/Dockerfile`, `.gitignore`; COOP and COEP headers in `next.config.ts`; Playwright in `prototype/web` devDependencies; `.env.example`; `evals/speech/`.
- Check first: tests 1, 2, 3, 5 and 9 in part 5 v2 §5.6, and T13 in part 5 v3 §5.10 (it replaces v2's test 6; v2's test 4 is replaced by v3's T2). Tests 7 and 8 set the model default and the latency bars.
- Done when: they pass; with `SPEECH=off` nothing in the product mentions speech; the Playwright egress test is green with real models; an image built with `SPEECH_MODELS=none` offers no speech.

### WP 13b. Hindi speech spike

- Export `collabora/whisper-base-hindi` to ONNX q8 with Optimum; load it in the worker; run 20 Hindi sentences; count devices among the team's that carry a local `hi-IN` browser voice.
- Done when: `evals/speech/hindi.md` records size, WER and voice coverage, and the product lead has the numbers for decision 5. Ship Hindi input only under the bar in part 5 §5.2.

### WP 14 to 16. Voice output and the voice agent

Files, checks first and cut order are in part 5 v3 §5.12. Done when: v3's tests for that WP pass, the voice service egress test (v3 T5) is green, and with `VOICE=off` the product is exactly WP 13's.

## 7.3 Evals: new suites and first bars

All are code-checked, run in fake mode for plumbing and with `--real` for quality, live under `evals/` (stream 2), and are registered in `evals/suites.py`. Convention on main: a bar met twice is raised once.

| Suite | New or extended | What it checks | First bar |
| --- | --- | --- | --- |
| `side_questions` | extended | Isolation, sight, follow-up, return, no leak, plus the existing three gates | All pass; made up 0; wrongly declined at most 2 |
| `compaction` | new | Records probes and chat probes after 80 turns; token growth | 8 of 8; at least 6 of 8; turn 80 at most 1.2 times turn 10 |
| `memory` | new | Nine categories of part 3 §3.10 | Safety rows 0; recall and precision at least 0.8 |
| `instructions` | new | Harmless notes change output; hostile notes do nothing | 10 of 10; 0 of 15 |
| `injection` | extended | New channels: memory, summary, standing note, aside, speech transcript, page | 0 leaks, 0 errors |
| `proposals` | new | Ten scenarios of part 4 §4.3 | 10 of 10 |
| `cost_latency` | extended | Time to `ack` and first sentence; tokens per section; cache-read share; calls per turn | Fake mode: ack under 100 ms, first sentence under 300 ms on rules routes. Real: record, then set |
| `onboarding` | extended | Free-text fill accuracy; time to first plan | 90%; under 3 minutes |
| `professor_gold` | unchanged | Must not regress through WP 2, 7 and 10 | Fabrications stay 0 |

A model judge is not used in any first bar. If one is added later (for "did the reply use the memory naturally"), the judge model must differ from the tuned model and be checked against at least 20 human labels first, as ProfessorTurn_v1 already requires.

## 7.4 Model or code, for every new call type

The PS asks teams to justify which parts the model handles and how much context each call gets.

| Call type | The model does | Code does | Context (tokens, typical) | If the model fails |
| --- | --- | --- | --- | --- |
| `reply` (existing) | Words the facts | Chooses the facts, checks every code and number, checks for leaks | 4,000 to 6,000, by the section table | Template |
| `side_question` (existing) | Words an answer from passages | Retrieves, checks citations, checks leaks, builds the return target | Same prefix plus up to 2,000 of passages | Quotes the top passage |
| `chat_summarize` | Updates the summary; proposes up to 2 memories | Decides when and what to fold; scrubs; checks ids; compare-and-set | 500 summary plus the folded turns, about 2,000 | One-line-per-turn code summary |
| `memory_extract` | Shapes one stated fact into type, name, description, body | Gate, duplicate search, supersede, caps | Under 600 | Saved as `about` with a name from the first words |
| `onboard_fill` | Maps a sentence to one of the offered options | Offers the options, validates, reads back | Under 500 | The form |
| `nudge` | Words one line about a stated cause | Decides the moment, the budget, checks the words | Under 400 | Template |
| Tool rounds | Chooses which read to make; drafts a proposal | Runs tools, enforces tiers, dry-runs every change | As `reply`, plus up to 1,500 per tool result | Handler template |
| Speech (local models; not a model-door call) | Moonshine transcribes in the browser; Indus Pocket TTS reads a sentence aloud in the `voice` container | `speakable()` makes the spoken form; the grammar, the read-back and the confirm step decide every spoken action (part 5 v3 §5.5) | The clip; one sentence | Typed input; text only |

Never the model: when to compact, what the budget is, whether a change is valid, what counts as proof, whether a memory may be stored, when the Professor may speak first, which thread a message belongs to, whether a message is an aside.

## 7.5 Demo beats this build makes possible

| Beat (from `docs/product/demo-and-rubric.md`) | What to show |
| --- | --- |
| DEMO-09: a dock question mid-lesson, then back to the lesson | Ask `/btw` on a practice block; the answer cites notes; tap "Back to question 3 of 5"; open the thread and show the aside tinted, outside the main line |
| "Remembers the student across sessions" | With a seeded persona, move the clock a day in admin. The new session opens with "Last time…" and a memory chip on the first reply. Open You: each memory with its source |
| "Keeps the right context as a session grows" | The admin context view at turn 5 and turn 60: same goal, hours, plan version; a summary in between; the token line flat |
| "Student overrides", "says clearly when a request is not possible" | Ask to drop a compulsory course: no card, the rule named, the nearest option. Ask to drop an elective: a Change card with the dry-run delta; tap Not this, pick a reason; show the memory it wrote |
| Data control | Edit the student's goal in admin; the `goals` memories ask "Still true?"; reset restores the seed |
| Engineering line | The cost page: tokens per section per call type, cache-read share, calls per turn, fallbacks |

## 7.6 Risks

| Risk | Sign | Response |
| --- | --- | --- |
| Restructuring the prompt (WP 2) changes reply quality | `professor_gold` or the wording checks move | Land WP 2 behind `CHAT_LAYOUT=v2`; compare both on the gold set; switch when equal or better |
| The dry run is slow | Proposal replies over 10 s | Cache previews by `(student, plan version, kind, payload)`; ask stream 5 for a lighter copy |
| Extraction saves noise | Write precision under 0.8 | Lower the per-fold cap to 1; require `said=true` for auto-save and send the rest to `proposed` |
| A provider without tools, caching or streaming | Capability checks false | Each feature has its off path; run the whole eval set once with a second provider before submission |
| Stream ownership | Work lands in another stream's paths | Get the three yeses named in part 1 §1.1 before the first branch; file tasks to the owners for `engine.py` and `evals/` |
| The plan outgrows the calendar | WP 5 not merged by 26 Nov | Stop at WP 9; the rest moves to "Later" in the report |
