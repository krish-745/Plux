# Unified backend: where things stand (30 Nov 2026)

Tech lead's status note for the branch `wbs/6.4-unified-backend` (first pushed 1 Dec).

## 1. What was there before

Seven places held data, and none of them knew about the others:

| Where | What it held | Branch |
| --- | --- | --- |
| Postgres `kb` / `kb_integ` / `kb_test` (container `funda-pg`, port 5433) | course graph, plus the Professor lab's `student_*` tables | 4.1, 6.1-integration |
| Postgres `funda` (container `funda-p1-db-1`, port 5434) | graph, plus the `p1_*` app tables | 2.4 / 2.5 prototype |
| `engine.sqlite` file | the engine's mastery, evidence log and plans (the most important student data) | every prototype |
| `llm.sqlite3` file | every model call, the cache, and the daily cap count | prototype model door |
| Alembic `funda` database (ORM) | a separate older set of `student` / `plan` / `evidence` tables | 6.1, 5.1, 7.1 |
| `p2_*` tables (port 5434) | Prototype 2 engine (tech-2) | 5.1 |
| `buddy.db`, `eval.db` (SQLite) | your backend-demo | outer folder |

Student data alone came in five shapes, evidence in four and plans in four.

## 2. What was built

**Base.** tech-3's branch `wbs/3.1-kb-ingest`, as of 30 Nov, is the most complete backend: the prototype, plus
his conversation layer (threads, memory v2, tools, compaction, proposals, nudges, copilot, speech, the qgen question
bank). On top of it, in two local commits:

**Commit 1: one database, the new seed, the model**
1. **tech-1's (4.1) newest seed:** the course graph as plain JSON in `seed_data/kg/` (6 graphs), with 25,147
   vectors at size 768 in `seed_data/vectors/`. The old size-256 `kg/seed/*.gz` files are gone. Note-part vectors keep
   tech-3's code but now use JSON as well.
2. **One Postgres database, `funda`, laid out in three parts:**
   - `public`: the graph (`kg_*`), the app's `p1_*` tables (chat, memory, threads, sessions, jobs, admin), and the
     question bank (`question_candidates`, now created on start-up)
   - `engine`: the engine's students, evidence log, skill states, plan versions and admin log, moved out of
     `engine.sqlite`
   - `llm`: the model call log, fallbacks, cache and token ratio, moved out of `llm.sqlite3`

   The engine's code and the model door's code are unchanged. A small bridge (`prototype/api/pgshim.py`) runs their
   SQLite-style queries on Postgres. Adminer now shows everything, and a reset clears everything.
3. **The model:** `openrouter/openai/gpt-5.6-terra` through LiteLLM (pinned 1.109.1). The provider is OpenRouter,
   not the OpenAI API.
4. **Docker:** the compose project is now `funda`, with db on port 5433, api on 8001 and Adminer on 8080. The old
   `funda-pg` and `funda-p1-db-1` containers are stopped and kept as a fallback; their data is not touched.

**Commit 2: your 30 Nov decisions (04i) that need no model call**

| Decision | Now |
| --- | --- |
| Context ceiling 50K, recent ~35K, fold ~10K | defaults changed (`config.py`) |
| Session closes after 2 h idle | default is 2 h (`threads.py`) |
| Background sweep about every 10 minutes | new `idle_sweep` job: it closes idle chats and queues their session notes (`context.py`, started in `main.py`) |
| Up to ~5 memory saves a turn | `MAX_SAVES_PER_TURN = 5` |
| Summary as a checked form of ~2K | the form gains "Promised" and "Confused by"; the size goes from 250 to 1,500 words; exact dates and promises are kept |
| LLM calls at once, counted in Postgres | new `modeldoor/slots.py`: Postgres advisory locks, `LLM_CONCURRENCY=8` [untested size], a short queue, then the fallback reply ("busy") |
| Open answers marked by code, never the model | new `open_marks.py`: required points (with negation), structure checks, wrong-idea phrases, closeness to 2-3 model answers, stuffing cap, exact sub-questions, one fixed formula. Its weights are [untuned]. |

## 3. Checked

- **Fresh start:** migrations ran and all 6 graphs loaded (32,380 nodes). All 25,147 vectors loaded, so nothing was
  embedded. The 63 seed students were set up, with their plans and 168k skill states, in the `engine` schema.
- **One full chat turn** (`/api/professor/turn`) ran. The reply was saved in Postgres, and the calls and fallbacks
  were logged in `llm`. No `.sqlite` file exists anywhere in the container.
- **The model route works up to OpenRouter, and then OpenRouter refuses.** The key in `professor/.env` has used its
  limit ($4.02 of $4.00, and the limit does not reset). The app fell back to its template replies as designed.
  **A new key, or a raised limit, is needed before any live model test.**
- **Tests (commit 1):** 787 passed out of 795. 3 failures caused by the store move were fixed. The floors test is
  marked as a known gap (see §4). Two tool tests also fail on tech-3's original branch, so they are not ours. The
  graph and retrieval tests: 42 passed.
- **Tests (commit 2):** 13 new tests passed: the sweep, the 2 h default, the slot limit, a busy door falling back,
  and open-answer marking (same answer, same score; stuffing capped; negation; wrong ideas; exact sub-questions).
  The full re-run is in §6.

## 4. What's left

**Needs a working OpenRouter key (blocked now):**
- A live check of `gpt-5.6-terra` with tools and `reasoning_effort` (the start-up probe, K9).
- Re-measure the retrieval floors for the 768 model (`python -m evals.retrieval_port --write`; small cost). Until
  then, off-topic checks use the word rule.
- Embed note parts at 768 once (`EMBED_PARTS_ON_START=1`, ~2.3k parts, small cost).
- The guard's small classifier call for cases the rules can't settle. The rule guard already runs before any model
  call (`professor.guard`).
- The LiteLLM test-and-tune plan (04i §8): a sweep of model, effort and token caps per call type, and the cost of
  the 50K ceiling and the 2K summary.

**Your call or the team's:**
- Engine branch A (tech-2's Prototype 2, the `p2_*` tables) vs the prototype_1_3 engine that runs now.
- The Professor lab's `student_*` tables (6.1) vs tech-3's `p1_*`. Only `p1_*` is in the unified database.
- Retire the Alembic ORM set (6.1/5.1/7.1), which nothing running uses.
- Tune the open-answer weights on ~20-30 team-marked answers per kind, then freeze them. Then wire `open_marks` into
  the mock, viva and role-play flows and into the engine as partial evidence (it can't prove a skill alone).
- Whether to drop the voice container (saves 1.85 GB).
- Two tool tests that already failed on tech-3's branch (`test_part4_rules`, `test_part4_changes`): tech-3 to look.

**Still to build (decided, not done):**
- One validator module for every LLM output, plus the ledger (a turn's writes commit together).
- "Worth remembering" check right after the reply, and a re-scan of unscanned turns after a crash (04i §3).
- Fixed code routes for "what's next / why is this here / show my plan" (partly there as intents; check against 04i).
- Extra context by question type (Learn, Plan, Readiness...), still a proposal.
- The add-course endpoint and form, the Docker fixes (web image onnxruntime, linux/arm64), and the reset clearing
  the new tables.
- 2.5-prototype-1-1's own `prototype/api` changes made after tech-3 took his copy: about 290 lines, some of which look
  like fixes. Not reviewed line by line yet.
- Frontend: not started in this run (`docker compose up web` is a heavy build).

## 5. How to run it

```
cd prototype
docker compose up -d db adminer api      # web: add `web` (slow build)
```
API on http://localhost:8001/docs, Adminer on http://localhost:8080 (server `db`, user/password/database `funda`).

## 6. Full test re-run after commit 2

The first re-run had 11 failures. 9 came from the new sizes: tests that check how folding and trimming work were
written for the old 9K / 3K / 1.5K numbers. Those tests now set the old numbers for themselves (the new defaults
are checked in `test_endterm_runtime`), and the memory-cap test moved to 5. After that, the affected files show 60
of 60 passing. The only failures left in the whole suite are the two tool tests that already fail on tech-3's branch.

## 7. The test lab (for you)

Open http://localhost:8001/lab while the stack is up. Pick a student, then chat. Click any reply to see:
- **Overview:** intent, route, whether the reply came from the model or a template, latency, tokens, cost, memory
  saved, and the context size per section.
- **Leak checks:** guard catches, failed calls, validator fallbacks, course codes or numbers in the reply that the
  model was never sent, and any email or phone number sent to the provider.
- **Thinking:** the model's own reasoning text, when the provider returns it.
- **Retrieved:** the notes found, with their text and the sources shown to the student.
- **Prompts sent:** every model call, with the full system prompt, the messages and the raw reply.
- **Tools** and **Raw JSON**.

Every live message costs real money (about $0.005-0.01 a turn on the new key). The key is in `prototype/.env` only.
It was pasted in chat, so rotate it after testing.

The lab also has a **Recent calls** button (the last 40 model calls, background ones too) and, per call, a "What went
into this call" breakdown: each part of the prompt, where it came from, and its size.

## 8. Fixes from your 1 Dec lab session

What you found, and what changed (commit `82ed311`):

| You saw | Cause | Now |
| --- | --- | --- |
| "7th sem, 5.8 CPI, how do I go about it" got "Next: Matrix addition…" | sorted as "what's next", a fixed template | the record is shown (semester 3, CGPA 6.24), the mismatch named, nothing changed, then one question |
| "448 hrs a week" saved as a memory, plan untouched | every statement about yourself went to memory | hours are a plan change, checked first: a day has 24 hours, a week 168, the planner takes 1-40; a fit shows the Change card |
| "less time for SDE, exams" offered a goal switch | the goal's short name anywhere in the message counted as "switch" | a goal counts only with switch / change / become; exams ask how many hours to keep |
| "and how is that in my plan?" answered about coordinates | the topic of "that" was lost | the earlier topic is kept |
| Only the short-term plan, never the long term | the model saw this week only, and the fact checker threw out any later course | every semester ahead is sent, and the checker accepts it ("Machine Learning, CSX21, semester 5") |
| "Retrieved: no text" | the lab listed plan topics as retrieved notes | the lab shows them as topics, apart from real notes |

The checks: `evals/behaviour` (25 cases from your session; code tier 13/13, live 66/66 over 3 runs each, long-term
cases added after). Run with `python -m evals.behaviour` or `--live --reps 3`.

**Course changes (6.5) are now in this branch**: same server (8001), same `funda` database, routes under
`/api/admin/course-changes/*`, lab page at `/api/admin/course-changes/lab`.
