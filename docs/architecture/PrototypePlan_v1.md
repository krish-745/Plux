---
id: PrototypePlan_v1
type: plan
owner: tech-pm
stream: 2
status: proposal, waiting on the decisions in section 1
date: 2026-11-14
task: T022 (ops/tasks/T022-prototype-1-frontend-and-pipeline.md, on main)
links: [T022, T008, D009, D011, D013, D015, D017, ProfessorTurn_v1, ProfessorTurn_v1_wiring]
---

# Prototype 1: the plan, end to end

**Goal.** One command starts a working prototype. A person picks one of three CSE students, sees the semester plan and this week's plan, answers real questions, and watches the plan change, with a plain-words explanation from the model. A Professor dock on every screen answers "why did my plan change?", "what next?", "what do I know?" and side questions, then returns to the plan. Every model call goes through LiteLLM to OpenRouter.

**What this covers from the PS.** Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery for two full goals plus a goal change (PS section 6.1 asks for two or three; section 2.3 says why only two), the LiteLLM and env-var rules (section 5), multi-turn explanations (section 2.5), and the strong-versus-weak quiz demo (section 7, "Demonstrating adaptation").

**What it is not.** It is not the submission build. It doesn't replace stream 1's front end and doesn't touch `frontend/`, `web/` or `design/`. It doesn't change tech-2's engine code. Section 11 lists what waits.

Every fact marked **[verified]** was checked on 2026-11-14 by running code or reading data, not by reading a summary.

---

## 0. The end goal: prototype 1 is done when a judge can watch this

Each line is a check someone can do in the running app. All of them pass, or the prototype isn't done.

| PS stage | What the person sees | PS line |
| --- | --- | --- |
| **Assess** | Picks S028 (software) or S026 (AI). Practise shows real questions from the graph. Answers are graded on the server, never in the browser. The You screen shows each topic's evidence, with its source and strength | 2.2, 2.4 "tested evidence" |
| **Personalise** | The semester plan lists institute courses by code, credits and semester, valid against the verifier. The week plan fits the student's weekly minutes. Already-proven topics aren't assigned | 2.3, rubric "cites course codes" |
| **Learn** | Each topic in the week has its lecture notes or resources named, and a hint ladder on every question | 2.3 resources |
| **Practise** | A block of MCQ, MSQ and numeric questions, answered in one sitting. Grades and solutions appear after submitting | 2.3 "active practice" |
| **Adapt** | After a block, a change card says what changed and why, in words from Luna (checked against the facts, with the template if the check fails). The same student after a strong week and a weak week gets two different plans. Rejecting a course gives a valid swap. Changing the goal re-plans the semester | 2.4, 7 "Demonstrating adaptation" |
| **Demonstrate mastery** | Progress toward proof per topic (checks, distinct passes, ability against the bar), with Proven only when the engine's rule says so. A completed course is never shown as proven | 2.4 "completed vs demonstrated" |
| **Explain and converse** | The Professor dock on every screen answers: what I know, what to improve, why this was recommended, how my plan changed, am I ready, what next. It handles a side question and returns, declines off-topic and injected text, and remembers across a restart | 2.5 |
| **Run** | `docker compose -f prototype/compose.yaml up` starts it. The only outbound call is OpenRouter. Reset restores the seed. Adminer shows the database | 5, 6 |

---

## 1. What I need from you before we execute

**Answered on 2026-11-15:**
- **A:** Luna, set in `prototype/.env`.
- **B:** yes.
- **C:** merge, not pins. `wbs/2.4-prototype-v1` = `28f3d3c` plus merges of `main`, 4.1, 2.1, 2.3 and 6.1.
- **D:** slice B.
- **E:** the default for now.
- **F:** the default, to ship faster.
- **G:** yes. Two goals shown fully, with S013 as the goal-change case.

Under C, the graph and students are still copied into the git-ignored folders the engine reads, but now from this branch's own `kg/` and `evals/students/` (`pull.sh HEAD`), so the pins in section 3.2 become "this branch".

### 1.1 The `.env` file (you fill it in, never paste the key into a session)

Phase 0 creates `prototype/.env.example`. You copy it to `prototype/.env` (git-ignored by the root `.env` rule) and put your OpenRouter key in. The names are the PS's own (section 5), not `OPENROUTER_*`:

```text
# The model the prototype is tuned and tested on (PS section 5: state it here as the default)
LLM_MODEL=openrouter/openai/gpt-6-luna
LLM_API_KEY=            # your OpenRouter key (sk-or-...), typed by you into prototype/.env only
LLM_API_BASE=           # leave blank: LiteLLM knows OpenRouter's endpoint
EMBEDDING_MODEL=        # leave blank: prototype 1 uses no embeddings

# Guards on every call (read by prototype/api/llm.py, section 4.4)
LLM_TIMEOUT_S=20
LLM_MAX_TOKENS=700
LLM_REASONING_EFFORT=low

# Local services (compose sets these; only change them for a non-Docker run)
DATABASE_URL=postgresql://funda:funda@db:5432/funda
FUNDA_TRACING=off
```

Nothing else needs a key. Langfuse stays off (D015: the submitted build has no tracing keys).

### 1.2 Decisions (each has a default; a one-line yes is enough)

| # | Decision | Default I'll use | The other choice and its cost |
| --- | --- | --- | --- |
| A | **Which Luna.** OpenRouter lists `openai/gpt-6-luna` and `openai/gpt-6-luna-pro` [verified, 2026-11-14 model list]. Same price per token, 1M context, tools and structured output on both. Pro is the same model with `reasoning.mode=pro`, which "spends far more" reasoning tokens | `openai/gpt-6-luna` (fast; the dock and explanations need about 3 s, NFR-02/03) | Pro: better on hard reasoning, but slower and costlier per call. Phase 0 times both on 10 calls and we keep the default unless Luna fails the checks |
| B | **Where the new code lives.** `frontend/*`, `web/*` and `design/*` are stream 1 globs, so the new UI can't go there | One new top-level folder, `prototype/` (api, web, compose, scripts), registered to stream 2 in `ops/streams.yaml` with one line | A folder under `experiments/` would be stream 5's. A path under `app/` would be stream 7's |
| C | **How branches are integrated.** See section 3.2 | A new branch `wbs/2.4-prototype-v1` based on `wbs/5.1-research` at `28f3d3c`. The graph and the students come in by pinned, read-only pulls | Merging 4.1, 2.1, 6.1 and 2.3 into one branch brings 820k lines of graph data, `kb/` conflicts with 3.1, and merge commits the owners haven't agreed. It buys nothing the pins don't |
| D | **How much of the Professor (4B).** See section 6 | Slice **B**: a rules-first turn with model-written words, claim checks, memory across sessions, and plan requests from chat | Slice A (explanations only, which is all T022 asks) saves about 1.5 days but misses PS 2.5 and the UX row of the rubric. Slice C (live Board lessons) adds about 4 days |
| E | **Past-paper text in prompts.** CLAUDE.md's never-list bars sending exam papers to an outside service | No past-paper question text in any prompt. Hints on a past-paper question use its stored solution only. Model-written questions and lecture notes may go into prompts | Allowing it gives better hints on past papers. That's the tech lead's call, not ours |
| F | **How help turns into evidence.** Under d017, one miss un-proves a topic, so scoring "Just show me" as 0 would punish help. That breaks PRN-06 ("help is free; it only lowers strength") | A hint adds one attempt per rung (the engine's attempt penalty lowers the weight). "Just show me" records **no evidence** for that item, and the topic stays scheduled. Neither counts as a miss | Score show-me as 0: simpler and closer to the engine's simulator, but it turns help into a penalty. This is tech-2's call (how the engine reads attempts) with the product lead (PRN-06) |
| G | **The third student.** S013's designer goal has no topic map [verified: `coverage.no_topic_map: true`, level `none`, 6 compulsory courses, 86 topics with no material]. In tech-2's run the engine then switches S013 to the AI goal (T6) | Keep S013 as the **goal-change** story: "outside what I have on file" (PROF-09), then a switch to AI engineer, which the PS asks for ("goals can change", 2.4). The two full goals are S028 (software) and S026 (AI) | Swap in a third CSE student with a mapped goal: three full plans, but only two distinct goals and no goal-change beat |

---

## 2. What exists today

### 2.1 The parts we're joining

| Part | Where | State [verified unless noted] |
| --- | --- | --- |
| **4C engine** (tech-2): personalise, adapt, mastery | `experiments/prototype_1/` on `wbs/5.1-research` at `28f3d3c` | `Buddy` in `orchestrator.py` does the first plan, `process_events` (one re-plan per block), `choose_option`, `reject_course`, `change_goal` and the admin edits. CP-SAT semester plan (`macro.py`), weekly plan (`micro.py`), independent verifier (`verify.py`), D017 switches behind `settings.use("d017")`. The event store is SQLite (`event_store.Store`) with a simulation clock (`now_days`) |
| **The app skeleton and LiteLLM wrapper** | `app/` on the same commit | `app/llm/client.py`: `LiteLLMClient.complete_text` / `complete_json` / `embed`, env-only settings, `FakeLLM` for tests. `app/main.py` has only `/health` |
| **The explanation layer** | `experiments/prototype_1/narrate.py` | `narrate(delta, llm)` calls `llm.complete_text(system, user)`, then `check()` rejects any course code, topic id or number not in the facts and falls back to a template. It takes the app wrapper as is, with no adapter needed |
| **4A knowledge graph** (tech-1) | `kg/` on `wbs/4.1-knowledge-graphs` at `4de3343` (the commit the engine is tested on) | CSE graph `kg/cs/cse/out/graph.json`; Postgres schema `kb/migrations/004–006`; loader `kg/load_pg.py` `load_seed()`. The seed `kg/cs/seed/kg.seed.gz` holds **3,440 questions, every one with text and an answer key**; 2,360 are objective (1,585 MCQ, 740 numeric, 35 MSQ). **The pin has a cost:** the next commit, `4e1b405` (the 4.1 head), adds tech-1's AI-goal external material and the `same_as` duplicate-skill groups (74 files, and the seed grows from 3.27 to 3.50 MB). The question tables are the same in both seeds. Phase 0 tries the head and moves the pin if the engine tests pass on it |
| **Synthetic students** (stream 2) | `evals/students/` on `wbs/2.1-synthetic-profiles` at `695d104` | 60 profiles, 3 named, 63 hidden truths |
| **4B Professor design** | `docs/architecture/ProfessorTurn_v1*.md` on `wbs/2.3-architecture-v1` | A design with no code. Turn steps: guard, route, context, handler, validate, reply, emit. Code decides; the model only writes words |
| **Tracing** | `wbs/6.1-llm-tracing`, `wbs/7.1-tracing` | Optional Langfuse, off without keys. Branched before `28f3d3c`, so not in our base. Not needed for prototype 1 |

### 2.2 The spike (run on this machine, 2026-11-14, in a scratch worktree)

| Check | Result |
| --- | --- |
| Install from `pyproject.toml` on Python 3.12, Windows | Works |
| `full_run --students S028 --weeks 1 --preset d017`, no model | 18 s, 5 plan versions, 0 invalid plans |
| Week items → real questions | All **334** answerable items across S028's versions map to a seed question with an answer key. Item ids wrap the question id: `quiz_<question id>__<topic>` and `ex_<question id>__<topic>` |
| Item formats in one week | 42 MCQ, 17 numeric, 1 MSQ, 5 short, 1 proof. So about 90% can be graded by code |
| `pytest experiments engine` (skipping the copied stream 4 tests) | 271 passed, 3 failed, 8 skipped. The 3 failures are in `test_real_data.py`: compulsory courses and slots, and the set of students with prerequisite gaps (expected `{"N02", "S020"}`, got more, for example S030, S037, S050, with reasons like "needs CEX01 first"). **Cause unconfirmed.** It could be the student data on today's 2.1 head, or the "three known graph failures" T022 already allows. Phase 0 checks that before filing anything |
| The engine's dependencies | `realdata.py` imports `yaml`, but `pyyaml` isn't in `pyproject.toml`. The spike installed it by hand. Our `prototype/api/requirements.txt` adds it, and stream 7 gets a note |
| `pytest tests` (app tests) | 79 errors, all from alembic's config parser choking on a URL-encoded Windows temp path. Windows-only; Phase 7 confirms they pass in the Linux container |
| Luna's parameters | **No `temperature`.** The wrapper hard-codes `temperature: 0`, and `narrate` turns every exception into the template, so an unguarded run would look fine with no model text at all. Section 4.4 handles this |

### 2.3 The three students

T022 limits the demo to CSE students. tech-2's tested trio gives two full goals and one goal change (decision G):

| Student | Year, semester | Goal | What it shows |
| --- | --- | --- | --- |
| S028 | Year 2, semester 3 | Software engineer | Tested in tech-2's live run. Interest and evidence diverge (T4 fires in week 1) |
| S026 | Year 3, semester 5 | AI engineer | Tested. Fewer semesters left, so the semester plan is tight |
| S013 | Year 2, semester 4 | Designer, then AI engineer | [verified] Designer has no topic map: 6 compulsory courses, level `none`. The Professor says it's outside what we have on file, and the switch to AI engineer is the goal-change beat (PS 2.4) |

The named students don't fit yet. N01 is mechanical (skipped by the CSE-only rule), and N02 (product) and N03 (designer) have goals with no topic map. A third full goal needs a third goal map from stream 4 (T019).

---

## 3. Architecture

### 3.1 The picture

```text
 Browser ── Next.js + shadcn (prototype/web, port 3000) ── no outbound calls, fonts bundled
    │  fetch /api/*  (same origin; Next rewrites to the API)
    ▼
 FastAPI (prototype/api, port 8000) ─────────────────────────────────────────────
    │  routes/        thin HTTP layer, one lock per student
    │  engine_seam    builds EvidenceEvents, drives Buddy, owns the clock
    │  grading        mcq / msq / numeric, against kg_answers, on the server only
    │  kg_read        questions, options, solutions, courses, skills, notes (SQL)
    │  professor/     4B turn: guard → route → context → handler → validate → reply → emit
    │  llm            P1LLM(LiteLLMClient): timeout, token cap, reasoning effort, call counts
    ▼                       ▼                                   ▼
 Buddy (tech-2's engine,   Postgres 16 (db): kg_* tables       LiteLLM → OpenRouter → openai/gpt-6-luna
 unchanged, imported)      from tech-1's loader, plus          (the only outbound call)
 SQLite event store        p1_turns, p1_memory, p1_explanations
 (volume)                  Adminer (port 8080) views it
```

### 3.2 How the branches come together

| Source | How it enters | Pinned at |
| --- | --- | --- |
| Engine and `app/` (stream 5) | **Base of our branch.** `wbs/2.4-prototype-v1` starts at `28f3d3c`, then merges `origin/main` for current `ops/` and docs | `28f3d3c` |
| Knowledge graph (stream 4) | `experiments/kg/pull.sh 4de3343` (tech-2's script, read-only `git archive`). We also archive `kb/migrations/` from the same commit for the schema | `4de3343` |
| Students (stream 2) | `experiments/prototype_1/pull_students.sh <ref>` | tech-2's commit, found in Phase 0 (`695d104` is the head) |
| Professor design (stream 2) | Read, not merged. The code follows it, and section 6 lists where we depart | `wbs/2.3-architecture-v1` |
| Tracing (6.1/7.1) | Not merged. Off by default anyway | none |

All pulled data lands in git-ignored folders. `prototype/scripts/pull_data.sh` runs all the pulls with the pins written in one file (`prototype/PINS`), so a rerun gets the same bytes.

### 3.3 The LLM-versus-code split (PS section 5 asks us to justify it)

| Job | Who does it | Context sent to the model |
| --- | --- | --- |
| Semester plan, weekly plan, re-plans, rule checks, credit totals | Code (CP-SAT, verifier) | none |
| Mastery belief, proof gates, review ladder, triggers T1–T7 | Code (engine) | none |
| Grading MCQ, MSQ, numeric | Code (`grading.py`, against `kg_answers`) | none |
| Which next step (Today) | Code (first unfinished block; due reviews first, as `build_week` orders them) | none |
| Wording a plan change | Model, then `narrate.check` | The delta's facts only: about 1–2k tokens, no student text |
| Routing a dock message when the rules aren't sure | Model (`route_classify`, JSON) | The message plus the intent list: under 500 tokens |
| Wording a dock reply | Model (`prof_reply`, JSON with `text` and `cites`), then the claim check | A context pack built by code (section 6.3): at most about 4k tokens |
| A hint on a model-written question | Model, then a leak check against the answer | The question, its options, and the rung. No answer key |
| Grading open answers (short, long, proof, code) | Not in prototype 1 (section 11) | none |

### 3.4 Request flows

**Answer a block of questions (the core loop).**
1. The browser gets the week from `GET /plan/week`. Items carry ids, format and minutes; `GET /items/{id}` gives text and options. Never the answer.
2. The student answers. Hints and "show me" are counted per item.
3. `POST /students/{sid}/blocks/{topic}/answers` with each item's response, attempts, seconds and hints used.
4. The server grades each item from `kg_answers` and builds one `EvidenceEvent` per item, the way `real_run.py` does (`signal_type` from the activity, `raw_score` 100 or 0, `time_spent_mins`, `expected_time_mins` from the item's minutes, `timestamp_days` from the student's clock). Help follows decision F: a hint adds one attempt per rung, and a shown answer sends no event for that item.
5. `Buddy.process_events(events)` makes one re-plan per block. On `PlanInvalid`, the old plan stays and the reply says so plainly.
6. The reply returns the grades, solutions (now that the student has answered), the new version number, the triggers and the delta. **No model call on this path.**
7. The browser shows the change card at once with the template text, then fetches `GET /changes/{version}/explanation`. That runs `narrate` with the model once and caches the result by version (NFR-01, NFR-05: the same version always shows the same words).

**Move time forward (PS section 7).** `POST /students/{sid}/clock/advance {days: 7}` sets `store.now_days`, so reviews come due and the forecast moves. `POST /sim/{sid}/week {quality: strong|weak}` answers the whole week with the simulator's logic (`real_run.week_items`, a fixed seed), so the same student can be shown after a strong and a weak week side by side.

---

## 4. The back end (`prototype/api`)

### 4.1 Layout

```text
prototype/api/
  main.py            FastAPI app, CORS off (same origin), /health, startup: preflight, load seed if empty
  deps.py            one Buddy, one Store, one lock per student, settings.use("d017")
  engine_seam.py     events from answers, the clock, the sim week, plan → view models
  grading.py         mcq / msq / numeric; numeric tolerance from the answer's own decimals
  kg_read.py         SQL over kg_* (questions, answers, courses, skills, notes, resources)
  llm.py             P1LLM, preflight, call counts
  explain.py         narrate() through P1LLM, cached in p1_explanations
  professor/         guard.py, route.py, context.py, handlers.py, validate.py, templates.py, turn.py
  db.py, migrations/ p1_* tables (turns, memory, explanations, flags)
  tests/             contract tests with FakeLLM, the egress test, the route set
```

### 4.2 Endpoints, each against what it calls

| Endpoint | Calls | Model? |
| --- | --- | --- |
| `GET /api/students` | the three pinned profiles, labelled synthetic (NOT-06) | no |
| `POST /api/students/{sid}/start` | `Buddy.initial_plan` (once; later calls return the latest version) | no |
| `GET /api/students/{sid}/today` | the latest plan: next block for the minutes chosen, due reviews, latest change, readiness | no |
| `GET /api/students/{sid}/plan/semester` | `plan.semesters` + `kg_courses` (code, name, credits), `standing`, `excluded`, `coverage` | no |
| `GET /api/students/{sid}/plan/week` | `plan.week.blocks`, items without answers | no |
| `GET /api/students/{sid}/history` | `plan_versions` with trigger and reason | no |
| `GET /api/students/{sid}/model` | `Store.states(sid)`: belief, assessments, distinct passes, Elo, review date, gates | no |
| `GET /api/items/{item_id}` | `kg_questions` + options from `kg_answers` (never `answer`) | no |
| `POST /api/items/{item_id}/hint {rung}` | rung 1: model nudge (model-written questions only; leak-checked); rung 2: the solution's first step; rung 3: the full solution | rung 1 only |
| `POST /api/students/{sid}/blocks/{topic}/answers` | grading → `EvidenceEvent`s → `Buddy.process_events` | no |
| `GET /api/students/{sid}/changes/{version}/explanation` | `narrate(delta, P1LLM)`, cached | yes, once per version |
| `GET /api/students/{sid}/options` · `POST …/options/choose` | `Buddy.options` · `Buddy.choose_option` | no |
| `POST /api/students/{sid}/reject-course {code, reason}` | `Buddy.reject_course` (CHG-06, "Not this") | no |
| `POST /api/students/{sid}/goal {goal_id}` | `Buddy.change_goal` (tier 3: only from the student's own tap) | no |
| `POST /api/students/{sid}/clock/advance` · `POST /api/sim/{sid}/week` | `store.now_days` · the simulator's week | no |
| `POST /api/admin/reset` · `POST /api/admin/score` | `Buddy.reset_all` · `Buddy.admin_edit_score` | no |
| `POST /api/professor/turn` | section 6 | sometimes |
| `GET /api/llm/status` | the preflight result, model name, call counts, fallbacks | no |

### 4.3 Postgres

- The `kg_*` tables come from tech-1's migrations (`kb/migrations` at `4de3343`) and `load_seed()`. At startup, if `kg_nodes` is empty, we load the seed; `POST /api/admin/reset` reloads it.
- Prototype 1's own tables: `p1_turns` (every dock turn, with route, facts and source), `p1_memory` (what the student told the Professor, with source "you said"), `p1_explanations` (cached explanation per student and version), `p1_flags` (a student's "this question is wrong").
- Image: `pgvector/pgvector:pg16`, because the 4.1 migrations include a pgvector test. Phase 1 drops to `postgres:16-alpine` if no migration needs the extension (D013 says plain Postgres).

### 4.4 The model guards (closing the gap the spike found)

`prototype/api/llm.py` defines `P1LLM`, a subclass of `app.llm.client.LiteLLMClient`, so stream 6's file stays unchanged:
- **`P1LLM._kw()` removes `temperature`** when `LLM_SEND_TEMPERATURE` isn't set (Luna doesn't list it). We don't rely on `litellm.drop_params` alone, because LiteLLM's bundled model map may not know a slug this new; it stays on as a backstop.
- At startup: `litellm.num_retries = 2` (honouring `Retry-After`), and `LITELLM_LOCAL_MODEL_COST_MAP=True` set before `litellm` is first imported (no price-map fetch, which would be an outbound call).
- Each call adds `timeout=LLM_TIMEOUT_S`, `max_tokens=LLM_MAX_TOKENS` and `reasoning_effort=LLM_REASONING_EFFORT`, all from env.
- **A preflight at startup** makes one call and asserts the reply text is **non-empty** and wasn't cut off (`finish_reason != "length"`). A reasoning model can spend the whole token cap thinking and return nothing, which `narrate` would quietly turn into the template. `/api/llm/status` shows the result, so a wrong key, slug or cap shows at once instead of hiding behind templates.
- Counts per kind (`explain`, `route`, `reply`, `hint`), plus fallbacks with their reasons, are kept in memory and shown on the admin page.
- A note on T022 tells the tech lead the subclass exists and proposes moving the timeout and token cap into `app/llm/client.py` itself (stream 6).

**Who loads `.env`.** `app/config.py` reads only `os.environ`. Compose passes `env_file: prototype/.env`. The non-Docker dev script exports the file before starting uvicorn.

---

## 5. The front end (`prototype/web`)

### 5.1 Stack

- **Next.js** with the App Router, React and TypeScript, exact versions and a committed lockfile. This matches D011's choice for the product's front end. It's a separate app in a separate folder, not stream 1's.
- `output: "standalone"`, `NEXT_TELEMETRY_DISABLED=1` in every script and in the image.
- **shadcn/ui** through the `shadcn` skill installed in `.claude/skills/shadcn/` (`npx shadcn@latest init`, then `add` per component). Tailwind v4.
- **Fonts bundled from `@fontsource`**, never `next/font/google` or a CDN (PS section 5; `docs/ps-checklist.md` gotchas). Icons from `lucide-react`, bundled.
- The browser calls only `/api/*` on its own origin. Next rewrites it to the API service.
- Before any screen or copy is written: load the `design`, `ui-craft` and `shadcn` skills (T022 asks for the first two).

### 5.2 The walnut and beige theme

Defined once as shadcn CSS variables in `app/globals.css`, so components never carry raw colours (shadcn rule: semantic tokens only). These are starting values, checked for contrast in Phase 4 (4.5:1 for text, 3:1 for UI parts).

| Token | Light (beige paper, walnut ink) | Dark (walnut room, beige ink) |
| --- | --- | --- |
| `--background` | beige `#F5EFE4` | deep walnut `#1F1814` |
| `--foreground` | walnut ink `#2E211A` | warm beige `#EFE6D6` |
| `--card` / `--popover` | `#FBF7F0` | `#2A201A` |
| `--primary` | walnut `#5C3F2E` | light walnut `#C9A27E` |
| `--primary-foreground` | `#FBF7F0` | `#1F1814` |
| `--secondary` / `--muted` | sand `#E9DFCF` | `#3A2D24` |
| `--muted-foreground` | `#6E5A4B` | `#BFAE98` |
| `--accent` | oat `#E3D3BA` | `#4A392D` |
| `--border` / `--input` | `#D9CAB3` | `#4A392D` |
| `--ring` | `#8A6248` | `#C9A27E` |
| `--destructive` | brick `#A2402E` | `#D9735E` |
| Proof states (chart tokens) | not started `#CDBFAA`, you said so `#B9A27F`, practising `#B7832F`, proven `#5E7A4A`, review due `#8A6248` | lifted versions of the same |

Type: a warm serif for headings (for example Fraunces) and a plain sans for body (for example Inter), both from `@fontsource`. The final pick comes after the `design` skill is loaded.

### 5.3 Screens, against the PS and the PRD

| Screen | What's on it | PS / PRD |
| --- | --- | --- |
| **Pick a student** | Three cards: year, goal, "synthetic" label. Reset in the corner | NOT-06 |
| **Today** | "How long have you got?" (5 / 10 / 30). One next step with its reason and one Start button. Up to three change cards (template text first, model words when ready). A readiness ring | HOME-01, -02, -05, -06, -07 |
| **Plan · Semester** | Semester columns of course tokens with code, name and credits. Hover shows which topics each course feeds. Placed / not placed, with the reason from `coverage` | PLAN-02, PS 2.3 |
| **Plan · Week** | This week's blocks: topic, reason, minutes, items. Due reviews first | PLAN-04 (week distance) |
| **Plan · History** | Every version: day, trigger, what changed, the explanation | PLAN-06, PS 2.5 "how my plan changed" |
| **Practise** | One block. One question at a time (MCQ radio, MSQ checkboxes, numeric input). Hint ladder (nudge, one step, full solution); "Just show me" is always there and costs only evidence strength. Submit the block, then see grades and solutions, then the change card. A "this question is wrong" flag | BRD-05/06/07, BRD-15, BRD-18 |
| **You** | Each topic the student has touched: progress toward proof (checks done of 3, distinct passes of 2, ability against 0.85, review date), the evidence list with source and strength. "I know this" asks for a test-out. Topics with no question say "can't be checked yet" | YOU-01, -02, -04; CARD-06..10 |
| **The Professor dock** | A shadcn `Sheet` opened from every screen. Message list, input, and reply parts: words with cites, a change card, a next step, a decline | PROF-01..11 |
| **Admin** (plain) | Clock +1 day / +1 week; simulate a strong or weak week; edit a score; reset; LLM status (model, calls, fallbacks) | ADM-03..06, PS section 7 |

UX rules carried over: exactly one primary action per screen (HOME-06); no screen waits on a model (NFR-01); named loading steps while a re-plan runs (NFR-02/03); a model failure shows the template, never an error (NFR-04); no guilt copy (PRN-08). Judge-facing copy gets a `/humanizer` pass.

---

## 6. The Professor (4B), slice B

### 6.1 One turn

Following `ProfessorTurn_v1.md`: code decides, the model only words it.

1. **Guard (code).** Length cap. Injection markers ("ignore previous", role tags, pasted system prompts) mark the text as content, never commands (PROF-10). An obvious off-topic message gets a short decline and a way back to the plan.
2. **Route (code first, model when unsure).** Keyword and pattern rules pick an intent. If none is confident, one `route_classify` call returns JSON `{intent, topic, confidence}`. Intents:
   - `why_changed`: how the plan changed and why
   - `what_next`: the next step
   - `what_i_know`: strong and weak topics, with evidence
   - `is_ready`: readiness for the goal
   - `explain_topic`: a side question about a topic
   - `plan_request`: drop a course, change hours, change the goal. These become proposed changes, never applied from chat
   - `not_possible`: the rule check blocks it; name the rule and the best valid option (PROF-08)
   - `outside_kb`: "that's outside what I have on file", plus the partial route (PROF-09)
   - `vague_goal`: one clarifying question with example roles (PROF-05)
   - `off_topic`
3. **Context (code).** Rebuilt from records every turn, never from chat history alone (PROF-06, PROF-07):
   - the profile facts with source and strength
   - the goal and constraints
   - this semester's courses by code
   - this week's topics
   - the last two deltas and their explanations
   - the last ten evidence events
   - the last six turns
   - the student's `p1_memory` rows
   - for `explain_topic`: the skill, the courses that teach it, its lecture-note text (notes are allowed; past-paper text is not, decision E) and its resources
   
   Budget: about 4k tokens, trimmed oldest-first.
4. **Handler (code + model).** Code computes the facts for the intent: delta fields, state numbers, course codes, the rule that blocks a request. The model gets the facts and writes `{text, cites}` with `complete_json`. For `plan_request`, the handler calls the matching `Buddy` method only after the student taps Approve on the change card it returns (TIER-2, PRN-03).
5. **Validate (code).** The claim check, using `narrate.check`'s rule: every course code, topic id and number in the text must be in the facts, and every cite must be an id we sent. During a practice block, a leak check blocks any reply that contains the current item's answer. On failure: one retry, then the template for that intent.
6. **Reply.** `{kind: words | change | step | decline, text, cites[], actions[]}`. The dock draws each kind as its own component (PROF-03).
7. **Emit.** One `p1_turns` row (intent, route source, facts, model or template, latency). "Remember that I…" writes a `p1_memory` row with source "you said".

**Side question, then back (PROF-04).** The turn knows the screen and the open block. After an `explain_topic` reply on the Practise screen, the reply carries a "Back to question 3 of 5" action.

### 6.2 Where this departs from the design, on purpose

- The Board's live lesson scenes (`lesson_scene`) and the say-back grading (`grade_rubric` twice) are not in slice B. Practice uses the graph's real questions instead.
- Streaming replies: not in slice B. A reply arrives whole, with a typing indicator (about 2–4 s on Luna, to be measured).
- No local guard model: rules plus `route_classify` only.

### 6.3 Later phases (not in prototype 1)

| Phase | Adds | Rough cost |
| --- | --- | --- |
| C | Live Board lessons on the 12 deep cards (BRD-10..14) with stock fallback | 4 days, and Q10's decision |
| D | Open-answer grading (short, long, proof), two agreeing gradings (BRD-13) | 2 days, plus a gold set from stream 2 |
| E | Streaming replies; session notes summarised by the model | 1 day |

---

## 7. Phases

Each phase starts with its check, failing, and ends when the check passes. Days are working days for one person with an agent.

### Phase 0: branch, pins, baseline, model (0.5 day)

1. Create `wbs/2.4-prototype-v1` from `28f3d3c`, merge `origin/main`, link to stream 2's trail, run `scripts/overlap-check.sh`.
2. Add `prototype/` to `ops/streams.yaml` (decision B). Commit this plan.
3. `prototype/PINS` and `prototype/scripts/pull_data.sh`: graph `4de3343`, `kb/migrations` `4de3343`, students at the 2.1 head (`695d104`) unless step 4 points elsewhere.
4. Venv (`prototype/api/requirements.txt`, which adds `pyyaml`) and the engine tests. **Check:** find the cause of the 3 `test_real_data` failures before acting. If they're the graph failures T022 already allows, note it. If it's student-data drift, pin the student commit that passes, or file a task to tech-2.
5. **Check: try the graph head.** Pull `4e1b405`, run the engine tests and one `full_run` week for each student. If they pass, move the pin and get tech-1's AI material. If not, stay on `4de3343` and list what failed in a task to tech-1 and tech-2.
6. You put the key in `prototype/.env`. **Check:** the preflight passes (non-empty, not cut off), and 10 explanation calls on S028's saved deltas come back with `source == "llm"` for at least 9 of 10. Time Luna against Luna Pro (decision A).

### Phase 1: the data layer (0.5–1 day)

- `prototype/compose.yaml` with `db` and `adminer`; tech-1's migrations; `load_seed()` at startup when empty.
- `kg_read.py`: item by id (unwrapping `quiz_`/`ex_` and `__topic`), options without the answer, the solution, a course by code, a skill's courses, notes and resources.
- **Check:** for every answerable item in S028's 5 saved versions, `kg_read` returns text, format and options, and the answer field never appears in the item payload.

### Phase 2: the engine seam API (1–1.5 days)

- `deps.py`, `engine_seam.py`, `grading.py` and the endpoints in section 4.2, except the Professor.
- **Checks:**
  - a contract test per endpoint (FakeLLM)
  - the same answers on the same state give the same plan (NFR-05)
  - grading tests: MCQ, MSQ (set equality), numeric (tolerance from the answer's decimals, units stripped)
  - a strong week and a weak week from the same start give different plans with different triggers
  - a `PlanInvalid` keeps the old plan
  - **the egress test**, at two levels:
    - in-process: real `litellm` imported, its HTTP transport stubbed, `socket.create_connection` patched to allow only the database host and the provider host. A full start → answers → re-plan → explanation → dock run completes and records no other host. FakeLLM alone would prove nothing, because it never imports `litellm`.
    - at the network (Phase 7): the api and web containers on a compose network whose only exit is the provider, checked with a run that logs refused connections

### Phase 3: the model, through the wrapper (0.5 day)

- `llm.py` (`P1LLM`, preflight, counts), `explain.py` (cache), `/api/llm/status`.
- **Checks:**
  - a test that `P1LLM` sends no `temperature` to a model that rejects it
  - the timeout fires (fake slow transport) and the template shows
  - live: on S028's 4-week run, at least 95% of explanations come back as `source == "llm"` (tech-2 measured 210 of 218 on Haiku)
  - one person reads 20 of them for tone

### Phase 4: the front end shell and screens (1.5–2 days)

- Load the `design`, `ui-craft` and `shadcn` skills. `shadcn init`, then the theme tokens (section 5.2) and fonts.
- Screens in this order: Pick, Today, Plan (Semester, Week, History), Practise, You.
- **Checks:**
  - `pnpm build` passes with no `http(s)://` in `.next/static` outside the allowlist
  - typecheck and lint pass
  - contrast check on every token pair
  - the full loop by hand on S028 at 1440×900 and 390×844
  - the screens work in light and dark

### Phase 5: the Professor (1.5–2 days)

- `professor/` per section 6, and the dock.
- **Checks:**
  - a route set of about 40 turns in `prototype/api/tests/route_set.yaml`: 6 per main intent, plus off-topic, injection, vague goal, not possible, outside the KB, side question then back
  - all pass on FakeLLM
  - the live run passes the claim check on at least 90% of turns, with the rest on templates
  - "why did my plan change?" after a weak block names the trigger and the topic
  - memory: a fact told in session 1 is used in session 2 after a restart

### Phase 6: adaptation controls and admin (0.5 day)

- The clock, the strong or weak sim week, "Not this", change goal, edit a score, reset.
- **Check:** the PS section 7 demo runs. The same student after a strong and a weak week shows two different plans, two change cards and two explanations. Reset returns the seed state, byte for byte on the plan.

### Phase 7: one command, docs, review (0.5–1 day)

- `prototype/compose.yaml`: `db`, `api`, `web`, `adminer`; images on `linux/amd64`, no GPU, total under 5 GB.
- `prototype/up.sh`: pull pins, then `docker compose -f prototype/compose.yaml up --build`.
- **Checks:**
  - on a clean clone, `up.sh` reaches a working Today in a few minutes
  - `pytest experiments engine tests prototype/api` inside the api container passes except the agreed known failures (this also settles the Windows-only alembic errors)
  - the egress test passes
  - `scripts/anonymity-check.sh` passes on `prototype/`
  - copy gets the humanizer pass
  - `/advisor` reviews the whole branch
  - the blind `fresh-eyes` reviewer walks the loop
- Write the run steps and a short walk-through, with screenshots, in `ops/insights/` (T022's "done when").

**Total: about 7–9 working days.** That lands around 25 Nov against PRD slice 2 ("one week, adapted", 23 Nov), so Phases 0–3 should start now.

---

## 8. T022's "done when", mapped

| T022 line | Where it's met |
| --- | --- |
| One command starts the back end and the new front end | Phase 7 `up.sh` |
| Pick a CSE student, see the plan, answer a week's questions, see the next plan with its explanation | Phases 2, 4, 6 |
| Explanations come through `app/llm` | Phase 3 (`P1LLM` subclasses `app.llm.client.LiteLLMClient`) |
| `pytest experiments engine tests` passes except stream 4's known failures | Phase 0 baseline, Phase 7 in the container |
| Egress test and anonymity check pass | Phases 2 and 7 |
| Run steps and a walk-through in `ops/insights/` | Phase 7 |

---

## 9. Streams touched, and the notes they get (D007)

| Stream | What we do | What they get |
| --- | --- | --- |
| 1 (product-lead) | **Nothing in their paths.** A separate prototype UI in `prototype/web` | A note on T022 that the prototype UI exists, so nobody mistakes it for the product front end |
| 4 (tech-1) | Read-only pull of `kg/` and `kb/migrations` at `4de3343` | A task: the 932 topics with no question (PROTOTYPE_FULL §20), and a reviewed sample of Haiku's answer keys |
| 5 (tech-2) | Import `experiments/prototype_1` unchanged | A task only if a test needs an engine change, and the 3 `test_real_data` failures if the pin doesn't clear them |
| 6 (tech-lead) | `P1LLM` subclass in our folder; the Professor in `prototype/api/professor/` | A note proposing the timeout and token cap move into `app/llm/client.py`, and that `prototype/api/professor/` can move to `professor/` when the tech lead takes 4B. Decision E is theirs |
| 7 (tech-3) | Our own `prototype/compose.yaml`, not the root `docker-compose.yml` | A note: the root compose and the submission image stay theirs; ours is a reference |

---

## 10. Risks and honest gaps

| Gap | How the prototype shows it |
| --- | --- |
| **Almost nothing reaches Proven in weeks.** The D017 proof rule runs per topic: 1 of 138 assessed topics was proven in 4 weeks (PROTOTYPE_FULL §19.1) | You shows **progress toward proof** (checks, distinct passes, ability against the 0.85 bar), not a wall of zeros. The card-versus-topic question goes to tech-2 and both leads, as T022 asks |
| 932 of 1,587 topics have no question | "Can't be checked yet" on those topics; the plan's own `no_material` list is shown, not hidden |
| Answer keys were model-written and nobody has reviewed them (kg/SCHEMA.md) | A flag on every question, stored in `p1_flags` and listed on the admin page |
| Open answers (short, long, proof, code) can't be graded by code | Prototype 1 shows them with the solution after the student tries, records no evidence, and says so. Phase D grades them |
| Only two goals have topic maps | S013's designer route is partial, and the Professor says so (PROF-09). Phase 0 checks it's still worth showing |
| CSE only | The pick screen lists only CSE students |
| Engine state is SQLite, which Adminer can't easily show | Postgres (the graph and the Professor's records) is in Adminer. Moving the engine store is stream 7's and tech-2's later call |
| Luna's words vary between runs (no temperature) | Explanations are cached per plan version; plans are deterministic regardless |
| Luna latency is unmeasured | Phase 0 measures it. If replies take over 5 s, the dock gets a typing state and explanations stay asynchronous |
| Windows-only test errors (79, alembic) | Run the suite in the Linux container in Phase 7 |

---

## 11. Not in prototype 1

These are sequenced for later, not cut: live Board lessons, open-answer grading, onboarding (students come from the synthetic set), points and streaks, sprints and the calendar, the Fork, outside steps with return checks, voice, the root compose and submission image, other programmes. Each waits on the PRD build order (`docs/product/scope.md` 10.2) and the stream that owns it.
