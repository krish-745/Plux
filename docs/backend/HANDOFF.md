# Backend handoff (6.4 unified backend), 1 Dec 2026

For the next Claude session (any account) picking up the backend. **Since 1 Dec night the backend is frozen in
[DECISIONS.md](DECISIONS.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [PLAN.md](PLAN.md): read those first; they win
over anything below.** Then `status.md` and `audit-2026-12-01.md` in this folder. Written by the tech lead's session; teammates by handle only.

## Where it is

- Branch `wbs/6.4-unified-backend`, worktree `funda-interiit/backend-wt`. `origin` has it up to `247c83c`. Three
  local commits are **not pushed**: `cbc3cf1` (audit leak fixes), `73f43fa` (note parts, floors), `d830b04` (journey).
  Push only after the tech lead says yes for that push.
- The whole student journey runs end to end on the real routes for three goals (`evals/journey`, all pass), and the
  Adobe evaluation cases run from `/lab/plan`.

## Rules that bit this session

- **No `Co-Authored-By` lines** in commits (main's CLAUDE.md, `docs/anonymity.md`). Commit messages end with `(tech lead)`
  or your handle.
- **Never push without an explicit yes** from the tech lead, each time.
- Handles, not names, anywhere in this repo.
- **Voice is deferred.** Don't start, fix, size or plan around the voice container or speech models until the tech
  lead brings it back.
- Reading and lookups go to Haiku subagents; judgement and edits stay in the main session.
- **More than one session has worked in this worktree at once.** Run `git status` and `git log -3` before you edit or
  commit, and commit only your own files.

## Run it

```
cd prototype
docker compose up -d db adminer api          # not voice, not web (heavy build)
```
- API on 8001; Adminer on 8080 (server `db`, user, password and database `funda`).
- A fresh database is healthy in about 58 s. The vectors load about 45 s later in the background: the seed has 25,455
  node vectors and 2,301 note-part vectors at 768, with no embedding cost. Until then search is word match, and the
  status page shows `degraded: retrieval: no_vectors`.
- `prototype/.env` (gitignored) holds `LLM_API_KEY` for OpenRouter. The model is `openrouter/openai/gpt-5.6-terra` and
  embeddings `openrouter/openai/text-embedding-3-large` at 768.
- After any code change: `docker compose build api && docker compose up -d api`.

**Pages**
- `/lab`: chat as any student. For each reply it shows the prompts sent, what went in each part, the thinking, the
  retrieved notes, tools and leak checks. It also lists recent calls and has a Plan button with version diffs.
- `/lab/plan`: the full plan by semester, plus a semester mover and a panel that runs Adobe's 8 evaluation cases on a
  student and shows what moved.
- `/api/admin/status`: model status, the `degraded` counts (silent fallbacks) and failed jobs.

## Check it

On Windows Git Bash, prefix `docker run` with `MSYS_NO_PATHCONV=1`. Tests run in the api image with the worktree
mounted:
```
docker run --rm --network funda_default -v "<worktree>:/src" -w /src -e DATABASE_URL=postgresql://funda:funda@db:5432/funda \
  -e LLM_FAKE=1 -e LLM_API_KEY= -e PYTHONPATH=/src:/src/kb/src -e P1_DATA_DIR=/tmp/p1data funda-api \
  sh -c "mkdir -p /tmp/p1data; pip install -q pytest==8.3.4 httpx; python -m pytest prototype/api/tests -q"
```
- Known failures: 2 tool tests (`test_part4_rules::test_the_door_sends_tools_one_at_a_time_and_parses_calls`,
  `test_part4_changes::test_with_tools_unsupported_the_reply_is_todays`). They also fail on tech-3's original branch;
  not diagnosed yet.
- Evals (each uses its own database, `funda_conv`):
  - `python -m evals.journey`: the full loop, twins weak and strong; report in `evals/out/journey.md`.
    `--live` uses the real model; `--goals GOAL_SDE,...` picks goals.
  - `python -m evals.behaviour`: 1 Dec lab-session cases (vague openers, impossible hours, goal named in passing,
    record clash, follow-ups, typed approval). `--live --reps 3` for the router.
  - `python -m evals.routing`: tech-3's routing set.
  - `python -m evals.retrieval_port`: cosine floors. Run it with `EMBED_TIMEOUT_MS=10000`, or slow embeddings fall back
    to words and skew the floors.

## How it fits (only what isn't obvious from the code)

- One Postgres `funda`:
  - `public`: the graph `kg_*` and the app's `p1_*` tables.
  - `engine`: students, evidence, plan versions.
  - `llm`: the call log, fallbacks and cache.
  - `prototype/api/pgshim.py` runs the engine's and the model door's SQLite-style SQL on Postgres.
- Every model and embedding call goes through `modeldoor/door.py`, including kb's question embeddings since `cbc3cf1`.
  Personal details are stripped on the way in (`modeldoor/redact.py`). Silent fallbacks are counted (`degraded.py`).
- **Retrieval:**
  - Embedding model key `text-embedding-3-large@768`: same name in kb and memory, no provider prefix.
  - Floors in `prototype/api/retrieval_floors.json`: note 0.43, link 0.49 (hits@3 72/86, 1 known leak: the resource
    "World cup01").
  - Wait limit `EMBED_TIMEOUT_MS=2500`.
  - A startup warm-up search runs once the vectors are in.
- Plan changes:
  - Only code applies them: `proposals.approve` → `world.apply` → a new plan version.
  - The model can only propose, through tools.
  - A typed "go ahead" / "no" answers the newest open change card (`professor.answer_change`).
  - A request with no valid plan is refused in words and the profile is put back (`engine.infeasible_words`).

## What's left, in order

1. **Push** the three local commits (tech lead's yes), then decide when 6.4 merges into main.
2. **README**: name the tuned model (gpt-5.6-terra, text-embedding-3-large@768) to match `.env.example` (a PS hard
   requirement). Do one clean-machine `docker compose up` (no voice): time it, check images total under 5 GB, and build
   the web image (it had an onnxruntime build problem).
3. **Content gap (R1, the biggest quality limit)**: notes cover 10 of 364 CS courses; design and founder have none. Many
   Mechanical questions have no machine-readable key, so they give no evidence. This is content work for tech-3 and
   tech-1.
4. **LiteLLM**:
   - a start-up probe that the model takes tools, reasoning effort and JSON schema (PRD K9 / MDL-01);
   - run the tune plan per call type;
   - diagnose the 2 failing tool tests;
   - silence the "unknown cost" count for embeddings (OpenRouter gives no price for them).
5. **Planner gaps the rubric names**:
   - a best valid option for every impossible request (today only course drops get one);
   - schedule milestones (projects, internships, exam timelines), which coverage lists as "not scheduled";
   - wire `open_marks.py` into mock, viva and role-play after tuning its weights on team-marked answers.
6. **30 Nov decisions not yet built**:
   - one validator for every LLM output, plus the turn ledger;
   - the "worth remembering" check and the re-scan after a crash;
   - the guard's classifier step.
7. **Small**:
   - check that reset restores course changes and the `engine` / `llm` schemas;
   - fix the "World cup01" resource (no summary);
   - plan and why-answers could cite notes, not only "explain" (R7).

## Decided by the tech lead, 1 Dec (evening)

- Demo goals: as PRD v2 says (`docs/prd_v2/02` §2.3, `03g`); not a backend question.
- Missing notes: being written by teammates in their own sessions; leave them to that.
- Engine: keep the current deterministic engine (prototype_1_3), not Prototype 2 (`p2_*`).
- Chat tables: `p1_*`, as `docs/architecture/professor-conversation/01-gaps-and-foundations.md` already said ("do not
  port A's `student_*` tables"). Drift to flag, not fix: D009 names Alembic as the one migration chain, and nothing
  running uses it. Don't delete the Alembic set; the team settles D009.
- Memory search: decide by the switch-on test, run offline with local embedding models (no provider key):
  `evals/memory_switch`.
- Milestone scheduling: later.

## Decisions still waiting on the tech lead or the team
- What "best valid option" offers for impossible hours, credits or goals.
- The model budget for the tune plan.
- A login on admin routes, and binding Postgres and Adminer to localhost.
