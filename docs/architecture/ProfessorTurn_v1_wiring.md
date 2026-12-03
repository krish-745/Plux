# Professor turn v1 (4B), part 2: wiring the prototype

**Status:** a proposal from tech-pm, dated 2026-11-13. It's the companion to [ProfessorTurn_v1.md](ProfessorTurn_v1.md), split out to keep that file under the 40 KB budget. The owners are the ones named there. Nothing here is settled.

**How this was made.** From reading source, not from clicking the page:
- **Frontend:** `frontend/` on `wbs/1.1-ui-prototype` at 2019b01.
- **The proposal:** [ProfessorTurn_v1.md](ProfessorTurn_v1.md), the Professor turn (4B).
- **The engine:** `engine/` and `app/` on `wbs/5.1-research`.
- **The graph:** `kg/` on `wbs/4.1-skill-graph`.

**Which route matters.** `/#landing` is the frozen prototype (`/`). Everything that touches 4B lives on **`/mvp`**: the dock, the help buttons, evidence, change cards, Fork and Admin. Wire `/mvp`, and leave `/` alone (frontend `CLAUDE.md`).

Each line is marked **[seen]** (it's in the code today) or **[proposal]** (my suggestion, nobody has agreed it). Where two sources disagree, I flag the drift and don't pick a side.

---

## 1. The good news: the frontend already has the right seams

The prototype was built so that a backend slots in behind a handful of pure functions. Each one is a swap point.

| Frontend seam [seen] | What it does today | 4B step it becomes | Proposed endpoint (deep/4 §contracts) |
|---|---|---|---|
| `loadScene(card, student, generate?)`, `src/scenes/source.ts` | Validates, retries once, then falls back to the stock scene. `generate` is never passed, so every lesson is stock | 4 Handler (`lesson_scene`), 5 Validate, 6 Reply fallback (BRD-14) | `POST /api/v1/lessons/start` |
| `answerScene(pick)`, `LearnBoard.tsx` ~l.418 | Grades in the browser with `c.answer()` | 4 Handler (answer a check) + engine `update_mastery` | `POST /api/v1/lessons/{id}/answer` |
| `reply(text)`, `src/mvp/professor.ts`, called **synchronously** from `TopBar.tsx` (the dock) | A regex router: guard, decline, rule check, change, cards, why, next, lesson | **All seven steps.** It's 4B Phase 1 already, in TypeScript | `POST /api/v1/professor/turn` (streamed) |
| `DockReply.tsx` + the `Reply` union | Draws `words`, `cards`, `change`, `step`, `lesson` and `decline`, each with `cites`. It appears all at once, with no streaming | 6 Reply. **The de facto dock reply schema** | Part of the T008 schema |
| `rank()` / `candidates()`, `src/mvp/next.ts` | Picks the next step from 5 rules in code | Engine `next_step(student, minutes)` | `GET /api/v1/today?minutes=` |
| `record()` / `meetsBar()` / `proofOf()`, `src/mvp/evidence.ts` | Evidence, the proof bar and points | Engine `record_evidence`, `update_mastery` | Server-side only |
| `add()` / `approve()` / `decline()`, `src/mvp/log.ts` | Change cards with tier, why, source, state and alt | The Change record, `adapt()` → `check()` | `GET /changes`, `POST /changes/{id}/decision` |
| `persist.ts` (localStorage `funda-mvp-v1`) | Saves log, prefs, evidence and journey | **The list of what Postgres must own** (Fact, Evidence, Change, student) | `GET/PATCH /api/v1/me/memory` and others |
| `log.today` + Admin time machine | Moves "today" forward | The engine has no clock (`engine/types.py` header), so `today` must be an input | `POST /api/v1/admin/...` |
| `Stream.tsx` | Word-by-word reveal of a **finished** string, used on Home, Landing and Onboarding (not the dock). It restarts from word 0 whenever `text` changes | 6 Reply streaming needs a new append-only component, so this one can't take tokens as they arrive | `fetch` POST read (EventSource is GET only) |

**[proposal] What this means:** don't redesign the UI to fit the backend. Write the backend so it returns what these functions already return, then swap the bodies for `fetch` calls. `professor.test.ts`, `next.test.ts` and `evidence.test.ts` then become the backend's first contract tests.

---

## 2. The vocabulary doesn't match yet (fix this before any wiring)

The frontend and the engine on `wbs/5.1-research` were built apart, so the same idea has different names. One shared list is needed, or every call needs a translation layer.

| Thing | Frontend [seen] | Engine `engine/types.py` [seen] |
|---|---|---|
| Proof state | `new`, `claimed`, `practising`, `proven`, `fading` | `not_started`, `you_said_so`, `practising`, `proven`, `review_due` |
| Card ids (paired by card name, `t` against `name`) | `bst`, `sched`, `sql`, `net`, `git`, `project`, `timed`, `mock`, `problem`, `interviews`, `segments` | `search_trees`, `scheduling`, `databases`, `networks`, `code_review`, `deployed_project`, `timed_sets`, `mock_rounds`, `framing_a_problem`, `customer_interviews`, `picking_a_segment` |
| Same on both sides | `arrays`, `recursion`, `graphs`, `balancing`, `metrics` | (same) |
| Journey ids | `sde`, `pm` (plus `ai` and `design`, which have no plan) | `sde`, `founder` |
| Evidence | Per **card**: `right`, `strength`, `item` (`turn` / `variant` / `sayback`), `unseenAlone` | Per **leaf skill**: `passed`, `strength`, `item_id`, `unseen`, `alone`, `kind` |
| Next-step reason | `sprint`, `review`, `unblocks`, `shared`, `next` | `StepKind`: `review`, `unblock`, `learn`, `test_out`, `practise`, `outside`, `none` |
| Journeys covered | SDE and Founder in `journey.ts`. Stock scenes also exist for three cards outside those two journeys (`evalmodel`, `linalg`, `contrast`) | SDE and Founder only (23 cards in `cards.sample.json`) |

**A clash inside the frontend [seen]:** `design` is both a journey id (Designer, in `prefs.ts`) and a card id (System design, in `journey.ts`).

**Drift to flag, not to settle here:**
- **Next-step order.**
  - `next.ts` follows the PRD line, HOME-09 (`docs/product/surfaces.md`), word for word: sprint > review > unblocks > shared > next.
  - D009 §4 says something else: review due > struggling prerequisite > lead journey's next core card. It doesn't cite HOME-09.
  - The engine's `next_step.py` follows D009's shape.
  - **Owners:** stream 5 and the product lead.
- **Stock coverage.**
  - There are 10 stock scenes: `bst`, `metrics`, `recursion`, `sched`, `sql`, `priority`, `unit`, `evalmodel`, `linalg` and `contrast`.
  - The engine has 23 cards.
  - `problem` and `hierarchy` need components that don't exist yet (`NOT_YET` in `stock.ts`).
  - So for most cards, "fall back to the stock scene" lands on nothing.
- **Decision numbers that were retired.**
  - `evidence.ts` cites **D016** and **D018**. Those were draft numbers, renumbered to OQ-1–14 (`ops/handoffs/2026-11-12-tech-pm-architecture-v1.md`), so the citations point nowhere.
  - `engine/types.py` cites **D010**, which exists only on `wbs/5.1-research`.

**[proposal]** Make one id list from the card names in Appendix A (`docs/product/journeys.md`). Appendix A has names but no ids.
- **The ids:** the engine's snake_case of each name is the mechanical choice, and the frontend's short ids are the other candidate. Which spelling wins is for stream 5 and the product lead.
- **The work:** whichever side changes, its file (`journey.ts` for stream 1, `cards.sample.json` for stream 5) goes in as a task to its owner, not an edit.

---

## 3. Question 10 (where answers are checked) is wider than `Part.secret`

4B Q10 and the T008 note frame the risk as "secret parts reach the browser". The code shows more than that.

**[seen] What the browser holds today:**
- **The scene itself:** `data` and `variant.data`, from which any copy of the component code can compute the answer.
- **The model's claim:** `Ask.claimed`, the answer the model says is right.
- **The say-back key:** `sayBack.checklist[].any`, the words that pass "Say it back".
- **Test-out answers:** `src/mvp/checks.ts` questions carry `right`, the index of the correct option.
- **All 10 stock scenes:** they are bundled in `stock.ts`.

**The consequence:** the stream 2 eval planned in the T008 note ("fails if a built bundle holds a Board answer") **will fail by construction** on the stock scenes. That's useful, because it makes the decision concrete.

There are really two separate questions:
1. **Who writes the evidence?** If the browser grades, a student can post any result. **This is the integrity problem.**
2. **Can the model's reply leak the answer?** That's 4B's leak check, step 5. It runs on the server against the answer, and it doesn't care what the browser holds.

**Language mismatch [seen]:** `scenes/types.ts` says "the backend can import this file to validate what it generates", but the backend is Python (`app/` is FastAPI). It can't import TypeScript.

**[proposal] Two goals, which are easy to blur:**
- **Goal A: the server is the only writer of evidence.** This is what matters for proof and points.
- **Goal B: the answer never reaches the browser.** This is what the bundle eval tests.

**Goal B costs more than it looks.** If the browser lays out the drawing from `data`, it can compute the answer, so B means the server sends ready-made parts: coordinates, and no secret items until the student has answered. Then the browser can't give instant right/wrong feedback, and every tap waits for a round trip.

**The options, for the tech lead and product lead under T008:**
- **Obvious: a Python port** of each component's `check`, `options`, `answer`, `why`, `walk` and secret labels.
  - It meets **A**.
  - It meets **B** only if `parts()` layout is ported too. Without that, the browser keeps its own copy and still receives `data`.
  - **Parity check:** a fixture file that the TypeScript tests generate (scene → options, answer, why, walk). Python must match it byte for byte.
- **Sharper: a small Node service** that runs `validate.ts` and `components.ts` unchanged, layout included.
  - It meets **A and B**, with no port and no drift between two copies.
  - **Its cost:** one more service in compose and a process boundary inside the turn. Next's standalone build (`server.js`) already puts Node in the image, so it isn't a second runtime.
- **Under both options:**
  - `claimed` and the say-back checklist stay on the server.
  - Stock scenes are served by the server, not bundled.

---

## 4. Teaching on the Board: how the code compares with 4B §4

| 4B says | Code today [seen] | Gap |
|---|---|---|
| Code picks the hint rung; the model words it | The **student** clicks "A nudge" → "One step" → "Walk me through" → "Just show me", one at a time. The text is code-made: rung 1 is the `rule`, rung 2 is `walk()[0]`, rung 3 is the whole `walk()` | **The rungs are already stored hints.** That's exactly 4B's fallback when `hint_word` fails. Who picks the rung is open: the student, as in the code, or code, as in 4B |
| Q1: hints in On your own? BRD-07 says "an unseen variant with no help". BRD-15 says help "is never refused" | Rungs are **hidden** in the variant. Only "Just show me" stays, recorded as weak | **The prototype has already taken Q1's sharper option.** There's no "I'm stuck" → `struggle()` path. The product lead should confirm this, not let it happen by default |
| Q2: does a walk-through count less? | After a wrong answer, the walk-through and then a right answer give **medium**. "Just show me" gives **weak** (`keepEv` in `showMe`; `strengthOf` in `arc.ts` isn't called by the Board) | Today a walk-through counts the same as a nudge, the obvious option in Q2 |
| Strength is the engine's call | The browser sets `strength` in `keepEv()` | It moves server-side together with Q10 |
| Say it back: two model gradings must agree | `gradeSayBack()` is a keyword match, always **medium**, and pays 15 points if every checklist item is hit | This is the cheap first pass. `grade_rubric` ×2 replaces it on the server |
| A misconception chosen on a wrong answer | `c.why(data, ask, pick)` explains from the data | **This is better than a model for keyed items.** Use the KG misconception candidates only where `why` has nothing to say |
| `/btw` resumes from the lesson-run row | Canned answer, and the board pauses in memory (`S.btw`) | A lesson-run row is needed. The `S` store fields are its columns: stage, `sVar`, `sTries`, `hint`, `sWalk` and `beatAt` |
| Struggle protocol (STR-01..05) | Nowhere in `src/`, apart from a comment | This is the engine's `struggle()` hook, still to be added |

**[proposal]** The lesson-run row and the T008 scene schema should be written from `Scene` in `types.ts` and the `S` fields in `createBoard()`. Both have already been played through a real UI.

---

## 5. The dock: `professor.ts` is Phase 1, already written

4B Phase 1 is a pipeline with no model: rules, templates and the engine. `reply()` is that pipeline in TypeScript, in this order:

1. **Injection** (PROF-10)
2. **Off-topic decline**
3. **Rule refusals** (PROF-08): R-01 / R-03 / R-07, which are sample rules
4. **A plan change** from chat, created as tier 2 and `proposed`
5. **Weak cards**
6. **Proven cards**
7. **History**
8. **Readiness**
9. **"Explain X"**, which opens a lesson
10. **Why**
11. **Next**
12. **Outside the KB** (PROF-09)

**Gaps against 4B [seen]:**
- **Intents.** D009's six are: learn, answer a check, ask why, change the plan, side question, chat. The dock covers ask why, change the plan, chat and learn (as "open a lesson"). "Answer a check" and "side question" live on the Board.
- **No vague-goal flow (4B §5).** The guiding flow happens only in onboarding.
- **Sharpen (ONB-05) is a fixed screen** with tap examples and no free text (`OnboardingScreen.tsx` step `sharpen`). ONB-05 calls it "the clarifying question for vague goals". The screen matches Q6's "plain screen" option, while 4B's default says "a route". **Drift: the product lead decides.**
- **The journey list (`JOURNEYS` in `prefs.ts`) is the `goal_map` option list.** Two of its four entries (`ai`, `design`) have no plan.
- **`add()` writes a change straight to the log.** 4B and D009 want `adapt()` → `check()` → change card. The reply even says "credits and prerequisites get checked once the planner is connected".
- **Tiers drift.** The seed has Funda proposing **tier 3** changes ("Start an OS sprint", "Five interviews by Friday"). But TIER-2 (`docs/product/systems.md`) lists "open or stash a sprint", and TIER-3 is "only the student". There's no tier 0 in the `Tier` type. **Owner:** the product lead.

**[proposal]**
- Port `reply()` to the Python turn as the rules-only guard, route and template layer.
- Keep its strings as the template fallbacks for the "model down" eval.
- The `Reply` union and `cites` become the dock half of the T008 schema.
- `professor.test.ts` becomes the seed of the stream 2 route set.

---

## 6. What exists on the backend today [seen]

- **`wbs/5.1-research`:**
  - `app/main.py` has only `GET /health`.
  - `app/llm/client.py` is a LiteLLM wrapper that counts calls.
  - `engine/` has pure `next_step`, `check`, `diagnose` and `cards` with contract tests.
- **No `professor/` path exists on any remote branch,** and T008 is still open.
- **`kg/` is on `wbs/4.1-skill-graph`.** Its skill ids are snake_case leaves (`a_star_search`, ...). Cards group them through `topics` in `cards.sample.json`.
- **Nothing in `frontend/src` calls `fetch`.** Every dock reply is labelled "Sample reply", which keeps the PS §5 egress rule easy to hold.

---

## 7. Suggested order, tied to 4B's phases [proposal]

Each step starts with its failing check, as in the engineering skill.

**Aim it at D009 §7 slice 1: "one card, proven", due 17 Nov.**
- **`recursion` is the natural first card.** It's the only id that already matches on both sides and has everything else too:
  - a stock scene (`stack`);
  - an engine card;
  - test-out questions in `checks.ts`;
  - a "fading" state in the sample student.
- **So:** wire steps 3 to 6 for `recursion` alone first, then widen.

| # | Step | Failing check first | Owner (stream) | 4B phase |
|---|---|---|---|---|
| 1 | **One id and vocabulary list:** cards, journeys, proof states, evidence fields, made from Appendix A. The owners pick the spelling (§2) | A test that every card id in `stock.ts` and `journey.ts` exists in the card map | 5 + 1 | 0 |
| 2 | **Settle Q10** (Python port or Node sidecar) and write the parity fixtures from the TypeScript tests | Fixture parity test; stream 2's bundle-leak eval, which fails today | 6 + 1 (+7 if sidecar) | 0 |
| 3 | **T008 schema** = `Scene` + `Reply` union + lesson-run row (from `S`), then generate TypeScript types from FastAPI's OpenAPI | The schema validates all 10 stock scenes and every `Reply` in `professor.test.ts` | 6 + 7 + 1 | 0 |
| 4 | **`POST /professor/turn`, rules only:** a port of `reply()` calling the engine stubs | "Model down" eval: a turn completes with no model; route set seeded from `professor.test.ts` | 6 | 1 |
| 5 | **`POST /lessons/start` and `/answer`:** server grades and writes evidence; stock scenes served from the server | Same answer → same grade; no `claimed` or checklist in a payload (plus no `secret` parts, if Goal B is chosen) | 6 + 5 | 1 |
| 6 | **Swap the frontend bodies:** `generate` in `loadScene`, `reply` → fetch, `persist.ts` → API, `log.today` → server | The existing frontend tests pass against a mock server | 1 | 1 |
| 7 | **Turn on the model:** `lesson_scene` behind `validateScene`, `hint_word` behind the stored rungs, streaming into `Stream.tsx` | Latency eval records numbers; leak set at 0 | 6 | 2–3 |

**[proposal] Cheapest first win:** steps 1 and 3 are a day of agreement plus a few tests, and they unblock everyone. Step 2 is the only real fork in the road, and it's already escalated in `ops/status.md`.

---

## 8. Open questions this adds (owners)

| # | Question | Owner |
|---|---|---|
| a | Next-step order: HOME-09 (and `next.ts`), or D009 §4 (and `next_step.py`)? | Stream 5 + product lead |
| b | In On your own, keep hints hidden (as the code does) or show them (4B Q1 default)? | Product lead |
| c | Who picks the hint rung, the student (code today) or code (4B)? | Product lead + tech lead |
| d | Should Funda be able to propose tier 3 changes, as the seed data shows? | Product lead |
| e | `evidence.ts` cites retired draft numbers D016 and D018. Which OQ, or which PRD line, do they mean? | Product lead |
| f | Goal A only, or A and B? Then: Python port or Node service (Q10's follow-up)? | Tech lead + product lead (+ stream 7 for compose) |
