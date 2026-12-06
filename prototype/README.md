# Prototype 1.1

A study plan that re-plans on what a student has shown, and says why. It joins three parts that were built apart:

| Part | What it does here | Where it lives |
| --- | --- | --- |
| The graph (4A) | Courses, topics, questions with answer keys, worked solutions | `kg/` seed, loaded into Postgres |
| The engine (4C) | Belief per topic, proof rule, semester and week plans, one re-plan per block | `experiments/prototype_1_3`, used unchanged |
| The Professor (4B) | Answers questions about the plan, words each change, proposes changes for the student to approve | `prototype/api/professor.py`, `explain.py` |

The model only words things. Plans, grades and proof come from code, and every number the model writes is checked against the plan before it shows. Without a model the app still runs, with template wording.

The plan is `docs/architecture/PrototypePlan_v1.md`.

## Run it

You need Docker and a model key. Copy `prototype/.env.example` to `prototype/.env` and put your key in `LLM_API_KEY`. Every model and embedding call goes through LiteLLM; the example file points it at OpenRouter.

**Four settings decide which models run** (PS section 5). Each one overrides whatever the example file says, and nothing in the code hard-codes a model, a key or an endpoint:

| Setting | In `.env.example` | What it does |
| --- | --- | --- |
| `LLM_MODEL` | `openrouter/openai/gpt-5.6-terra` | The chat model. Empty: the app runs with template wording and no model calls |
| `LLM_API_KEY` | empty | The provider key. Never committed |
| `LLM_API_BASE` | empty | A different endpoint, such as a local server. Empty: LiteLLM uses the provider's own |
| `EMBEDDING_MODEL` | `openrouter/openai/text-embedding-3-large` | The embedder. Empty: word match only |

`EMBEDDING_DIMENSIONS=768` cuts the vectors to the size we shipped. The graph's vectors at that size are in `seed_data/vectors/`, so a first start embeds nothing new. The search floors in `prototype/api/retrieval_floors.json` were measured on that model; another model works, but measure the floors again (`python -m evals.retrieval_port --write`). `LLM_FAKE=1` fakes every model call offline. `prototype/.env.example` lists the other settings.

```sh
cd prototype
docker compose up           # the single command: builds and starts everything (docker-compose.yml)
docker compose down         # stop, keep data
docker compose down -v      # reset: stop and wipe; the next `docker compose up` re-seeds from seed_data/
```

The first start builds the images, loads the graph and makes the first plans, so allow a few minutes. Then open:

- the app: http://localhost:3000
- the API docs: http://localhost:8001/docs
- the database viewer: http://localhost:8080 (server `db`, user and password `funda`)

**The data.** The database starts with the graph, all 169 synthetic students from `data/student_profiles.json`, their plans, and a set of demo memories and session notes. It lives in the `db` container's volume, so it survives `down` and a restart. Two ways to start over: `docker compose down -v` wipes the whole volume and the next start re-seeds. The Reset button on Admin → System keeps the containers and empties the prototype's own tables (students' plans, chats, memories, notes, onboarding, the clock), then restores the 169 students, the first plans, catalogue edits and the demo memories. The graph stays.

**Admin.** `/admin` has pages for students, onboarding, situations, time (move the simulated clock), data, coverage, checks, cost, twins and system (models, tracing, speech downloads).

For development without Docker for the app: `docker compose -f prototype/compose.yaml up -d db`, then
`uvicorn prototype.api.main:app --port 8000` from the repo root, and `npm run dev` in `prototype/web`.

Tests: `pytest prototype/api/tests` (needs the `db` service up). They include an egress test: a full run connects to nothing but the database and the model provider.

Dev tracing (D015, never in the submission): put `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_HOST` in `prototype/.env`, then `docker compose -f compose.yaml -f compose.tracing.yaml up --build` from `prototype/`. Each API request becomes one trace with its model calls nested inside, with sizes and token counts but no prompt text. `/api/admin/status` says whether tracing is on and why. Tests always run with tracing off.

## GATE CS draft session API

For local development or evals, regenerate the three draft forms outside the
checkout and run the API against that directory. Use a local Postgres database.

```sh
scratch=$(mktemp -d)
python -m scripts.draft_gate_digital_logic.regenerate --out "$scratch/forms"
GATE_DRAFT_FORMS_DIR="$scratch/forms" LLM_MODEL= EMBEDDING_MODEL= \
  uvicorn prototype.api.main:app --port 8000
```

The API returns 404 by default. Results are for the draft session and stay
separate from mastery and release readiness.

Use `/api/students/{sid}/mock/gate` as the base path. Forms have IDs `1`, `2`
and `3`.

| Request | Behavior |
| --- | --- |
| `GET` the base path | List forms with duration, sections and maximum marks. |
| `GET /{form_id}` | Read the current attempt or see that the form is ready. |
| `POST /{form_id}` | Start or resume the same 180-minute attempt. |
| `PUT /{form_id}/answers/{position}` | Save a response at a one-based question position. Send `attempt_id` and `response`. Use a zero-based integer for MCQ, an array of distinct zero-based integers for MSQ, a numeric string for NAT, or `null` to clear a response. |
| `POST /{form_id}/submit` | Finalize using `attempt_id`. Repeated submissions return the saved result. At the deadline the server grades saved responses and rejects further edits. |

Final marks use integer numerators and denominators to preserve exact thirds.
The active session shows prompts, choices and the student's saved responses.

## New in prototype 1.1: onboarding, the check, and evals

**Onboarding.** On the home page, press "I'm new". Eight short steps: consent, a first name, your semester (earlier core courses come pre-ticked; untick any you haven't passed), your goal, what you've already learned, a short adaptive check, your time, and the Professor's tone. Then the reveal shows what your answers showed, what you said that isn't checked yet, and your first plan. A refresh resumes where you were.

- The check asks up to 8 questions over at most 4 subjects, 2 or 3 each, each picked from the answers so far. "Don't know" is always there. Answers are written as `diagnostic_quiz` evidence, so they move belief but never prove a topic on their own.
- New students are saved in Postgres and survive a restart. `docker compose down -v` removes them and restores the 169 seed students.
- Grades and limits come later, from a card on the Plan tab. A grade below a pass puts the course back into the plan.

**Evals.** One command, no model calls, its own database (`funda_eval`), so the demo data is untouched:

```sh
docker compose -f prototype/compose.yaml up -d db
python -m evals.onboarding              # E1 and E2 on all 63 synthetic students
python -m evals.onboarding --tests      # also E3, the API contract tests
python -m evals.onboarding --upload     # also send the run to Langfuse (dev only)
```

It prints a pass or fail line per bar and writes `evals/out/onboarding_results.json`, which is the record. E1 asks whether the check moves belief toward each student's hidden truth on the topics it asked. E2 asks whether every onboarded student gets a sound first plan.

**Seeing runs in Langfuse.** With the `LANGFUSE_*` keys in `prototype/.env`, `--upload` creates the dataset `onboarding-diagnostic` (one item per synthetic student, ids and numbers only) and records the run under it, named by commit and time. Open your `LANGFUSE_HOST`, project `funda-dev`, then Datasets, `onboarding-diagnostic`, Runs. Each run has a score per student and run-level scores for every bar, so runs can be compared side by side. Without keys, `--upload` says so and sends nothing.

## A 3-minute walk-through

1. **Pick S028** (software engineer). Today shows one next step sized to the time you pick, the latest plan changes, and how much of the goal is proven.
2. **Start** the step. Answer, ask for a hint (the first one comes from the model and is checked so it doesn't give the answer away), or press "Just show me" (shown answers don't count as evidence). Submit. The server grades, the engine re-plans once, and you see what changed and why, or that the plan held.
3. **What you know** shows each topic's progress toward proof, part by part: checks taken, different questions right, and the ability estimate against the bar.
4. **Ask the Professor** "Why did my plan change?" or "I want to switch my goal to AI engineer". It proposes; only your tap on Approve changes the plan.
5. **Admin**: simulate a strong week, reset, simulate a weak week. The plans come out different, with the triggers that caused it.
6. **Pick S013** (designer). That goal has no topic map yet, and the app tells the student so.

## Speech

Turn speech on from the You page. Everything runs on the student's own device by default. What the student says is
turned into text in the browser by Whisper-tiny Hinglish, which hears Hindi, English and a mix of the two and writes
them in Roman script, and only the text is sent. The Professor answers aloud with Kokoro-82M, also in the browser. The
browser can fetch only lines the server stored, by reference, so no page script can make the voice say anything else.
Every model file is fetched when the web image is built and checked by SHA-256 (`prototype/web/speech-models.lock`),
and the running app downloads nothing: the voice worker rewrites Kokoro's one hard-coded download address to our own
copy, and the page's Content-Security-Policy blocks any other host. The first use downloads about 157 MB to the device; Admin → System can fetch it ahead of time.

Kokoro speaks English only. Hinglish replies are written in Roman script and spoken with English sounds, and a line in
Devanagari stays a caption. For an Indian voice that speaks Hindi, switch to Indus Pocket TTS on the server: set
`SPEECH_TTS=indus` and `COMPOSE_PROFILES=indus` in `prototype/.env`, then `docker compose up -d --build voice api`.
Without the profile the `voice` container is never built, so a plain `docker compose up` builds no PyTorch image.
`SPEECH_STT=whisper_swift` switches speech in to Oriserve's Whisper-Hindi2Hinglish-Swift, a larger model (107 MB)
trained on noisy Indian-accented speech. `SPEECH_STT=whisper_small_en` uses OpenAI's Whisper small.en (252 MB, English
only, so it garbles Hinglish), and `SPEECH_STT=moonshine` uses Moonshine base (English only). `prototype/.env.example` lists every
setting.

By voice a student can hear what is waiting, approve or decline a plan change, undo, and put a change back. Code reads
each decision back and applies it only after a spoken "confirm" or a tap; a goal change stays tap-only. Clips that are
too short, silent, or one of the phrases Whisper makes up on silence never reach the command grammar. Hands-free is
off by default; when it is on, talking over the Professor stops it. If the voice can't load, the app shows captions.

The Professor's voice is generated by a model.

### Speech licences

| Part | Licence | Note |
| --- | --- | --- |
| Kokoro-82M weights (hexgrad), `kokoro-js` | Apache-2.0 | The default voice |
| `phonemizer` | Apache-2.0 | Contains eSpeak NG compiled to WebAssembly, which is GPL-3.0. Its source is at https://github.com/espeak-ng/espeak-ng |
| Whisper-tiny Hinglish (Abhishek Gautam), ONNX conversion by MaybeSomeone19 | MIT | Trained partly on MUCS 2021 (CC BY-SA 4.0), Common Voice (CC0) and HiACC (CC BY 4.0) |
| Whisper-Hindi2Hinglish-Swift (Oriserve), ONNX conversion by Hirecentive-D3l | Apache-2.0 | Only with `SPEECH_STT=whisper_swift` |
| Whisper small.en (OpenAI), ONNX conversion by onnx-community | Apache-2.0 | Only with `SPEECH_STT=whisper_small_en` |
| Moonshine base (Useful Sensors) | MIT | Only with `SPEECH_STT=moonshine` |
| Indus Pocket TTS (Indus Labs), from Kyutai Pocket TTS | CC-BY-4.0 weights, MIT code, Kyutai's prohibited-use terms | Only with the `indus` profile |
| Silero VAD through `@ricky0123/vad-web` | MIT, ISC | Hands-free mode |

## How much context each model call gets

Code decides what goes into each call. The model never fetches its own context, except through the four read-only tools in the tool loop. Plans, credit rules, course facts, grading and routing rules are computed in code and reach the model only as facts to put into words. Section caps and the over-budget steps are in [contextMgmtStrategy.md](../docs/architecture/professor-conversation/contextMgmtStrategy.md); every call records its sections and token counts.

| Call type | When | What it receives | Size |
| --- | --- | --- | --- |
| `reply` | A Professor turn that code couldn't answer from a template alone | Rules, tone, student card, memory index, summary, recent turns, then this turn: live plan, page, facts or note passages, up to 3 memory bodies, the message | Target `min(CHAT_CONTEXT_TARGET` 50,000, model window − reply cap − 512); usually 1,900 to 3,000 |
| `turn` | The same turn when the model supports tools | As `reply`, plus tool results (`search_notes`, `look_up`, `recall`, `check_change`) | At most 3 calls and 4 tools; each result cut to 1,500 tokens |
| `side_question` | A side question (/btw, a practice board, "what is X") | The thread's context, up to 5 note passages, the last 5 side questions | Passages capped by `CHAT_PASSAGE_TOKENS` 2,000; about 2,900 |
| `route` | Rules didn't match the message | The student's message only | Under 200 |
| `explain` | A plan changed | The change as facts from code: no student text | Under 500 |
| `hint` | First hint on a generated question | The question text and options, never the answer key | Under 400 |
| `onboard_fill` | The student answers an onboarding step in words | The step name and that answer | Under 400 |
| `memory_extract` | "Remember that …" | That sentence and the names of existing memories | Under 600 |
| `chat_summarize` | After a reply, when old turns pile up (never while the student waits) | The summary so far and the turns being folded, 1,500 characters each | About 1,500 |
| `admin_digest` | The admin console's summary of one student | Facts from code and the allowed next steps | Under 1,500 |
| `rerank` | Only with `RERANK=llm` (off: on 38 gold rows it got 27 right against 30 without it) | The question and up to 10 passage snippets of 300 characters | About 1,000 in, 50 out |
| embeddings | Once per turn; memory rows in background jobs | The student's message, used by both memory and note search | One call, at most `EMBED_TIMEOUT_MS` 2,500 ms, then word match only |

Note passages come from tech-1's search (`kb/src/kb/retrieve.py`: word match, note vectors and note-part vectors fused by RRF within the skills the question names) through `prototype/api/retrieval_port.py`. On 86 gold questions the right note or link is in the top 3 for 69, and 1 of 60 off-topic questions gets a passage (a live Bitcoin price question, answered with the blockchain notes). The gold set and its bars are in `evals/retrieval_port/README.md`. The port drops passages below a cosine floor and puts the open question's own notes first. Each floor belongs to one embedding model and is kept in `prototype/api/retrieval_floors.json`, measured by `python -m evals.retrieval_port --write`. An embedding model with no measured floors uses a word-match off-topic rule instead.

## Known gaps (each one is stated in the app)

- Proof is slow to reach on purpose: it needs several checks, two different questions right and a high ability estimate.
- Many topics have no questions yet; the week says how many and leaves them out.
- Answer keys aren't all reviewed. Any question can be reported from the practice screen; reports show on Admin.
- Written and multi-part answers aren't graded, so they record no evidence.
- CSE only; two goals (software engineer, AI engineer) have topic maps.

## Notes for other streams (T022)

Nothing here changes your paths. These are things the prototype ran into that your stream may want to fix at the source.

- **Stream 1 (frontend):** `prototype/web` is a separate app and reads nothing from `frontend/`. Its API types are in `prototype/web/lib/api.ts` if you want to reuse the endpoints.
- **Stream 4 (graph):** an exercise and a quiz often wrap the same question (`ex_<qid>__…`, `quiz_<qid>__…`); the app shows it once. Multi-part numeric keys (with `;` or `×`) can't be graded by code. Students can report a question; reports land in `p1_flags` and on Admin.
- **Stream 5 (engine):** the simulator answers both wrappers of one question, so a simulated student can get "two different questions right" from one question, which a real student in the app can't. `Store` drops its tables when built; the app subclasses it to keep them. The engine trigger names are `T1_FAST_FORWARD_SKIP` and `T2_MICRO_STRUGGLE` (a test now checks every trigger has plain words).
- **Stream 6 (LLM):** the tested model doesn't accept `temperature`, and `LiteLLMClient` always sends it; the app's subclass drops it. A change explanation is rejected if the model writes a number that isn't in the facts (it once summed minutes); prompt `explain-v2` asks it not to.
- **Stream 7:** `experiments/prototype_1_3/realdata.py` imports `yaml`, which isn't in `pyproject.toml`.
