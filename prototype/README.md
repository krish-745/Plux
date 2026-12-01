# Prototype 1.1

A study plan that re-plans on what a student has shown, and says why. It joins three parts that were built apart:

| Part | What it does here | Where it lives |
| --- | --- | --- |
| The graph (4A) | Courses, topics, questions with answer keys, worked solutions | `kg/` seed, loaded into Postgres |
| The engine (4C) | Belief per topic, proof rule, semester and week plans, one re-plan per block | `experiments/prototype_1`, used unchanged |
| The Professor (4B) | Answers questions about the plan, words each change, proposes changes for the student to approve | `prototype/api/professor.py`, `explain.py` |

The model only words things. Plans, grades and proof come from code, and every number the model writes is checked against the plan before it shows. Without a model the app still runs, with template wording.

The plan is `docs/architecture/PrototypePlan_v1.md`.

## Run it

You need Docker, and `prototype/.env` with `LLM_MODEL` and `LLM_API_KEY` (the block is in the plan, section 1). Tested with `LLM_MODEL=openrouter/openai/gpt-6-luna`; any LiteLLM model works (the door drops parameters a model rejects). `EMBEDDING_MODEL=openrouter/openai/text-embedding-3-large` with `EMBEDDING_DIMENSIONS=768` (optional, for vector search) works with the same key: the vectors for that model ship as plain JSON in `seed_data/vectors/text-embedding-3-large@768/` and load on first start (`openai/text-embedding-3-large` finds them too), so only rows added or renamed since then are embedded. Without it, search runs on word match alone. Model calls can be faked offline with `LLM_FAKE=1`.

```sh
docker compose up --build   # at the repo root: the PS's single command (it includes prototype/compose.yaml)
sh prototype/up.sh          # the same, and waits until the API answers
sh prototype/up.sh down     # stop, keep data
sh prototype/up.sh reset    # stop and wipe; the next start re-seeds
```

Then open:

- the app: http://localhost:3000
- the API docs: http://localhost:8000/docs
- the database viewer: http://localhost:8080 (server `db`, user and password `funda`)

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
- New students are saved in Postgres and survive a restart. `up.sh reset` removes them and restores the 63 seed students.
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
- **Stream 7:** `experiments/prototype_1/realdata.py` imports `yaml`, which isn't in `pyproject.toml`.
