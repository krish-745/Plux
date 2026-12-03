---
part: 04b
title: The Board's tool calls, and Plux's proactive to-dos
owner: tech-lead (how), product-lead (what)
read_when: "You build the generated Board, the pointer, retrieval, or anything Plux suggests outside the product"
depends_on: "03-experience.md §3.6, §3.13; 04-system.md; research/04_voice_tech_genui.md §5 and §6; research/02_knowledge_graph.md §7"
---

# 4b. The Board's tool calls, and Plux's proactive to-dos

Two systems the updated brief asks for by name. Both follow the same rule as everything else: **Plux proposes, code checks, the student decides** (PRN-03).

---

## Part A. The Board as a set of tool calls

### A.1 What the brief asks, and how it fits what exists

The brief: the HeyClicky-style pointer should come from a GenUI tool call that generates code with **focus tags**, which make the pointer animate. The Board itself should be driven by many tool calls, such as `board_clear()`, `board_write()` and `board_zoom()`.

What exists [built, `origin/wbs/1.3-holo-card` and `6.1-integration`]:

- A scene is JSON (`frontend/src/scenes/types.ts`): `v`, `card`, `kind`, `title`, `data`, `beats` (3 to 12, each with `say` and optional `draw`, `mark`, `ask`), `rule`, `variant`, `sayBack`.
- 8 components (`scenes/components.ts`): tree, funnel, stack, table, equation, contrast, schedule, matrix. Each lays itself out in a 640 × 380 frame and **computes its own answers**.
- `scenes/validate.ts` checks the schema, exactly one ask, the ask last, a claimed answer equal to the computed one, and a variant on new data.
- 10 stock scenes. **No generator exists**: `LearnBoard.tsx` calls `loadScene` without one, so every lesson is stock.
- A pencil cursor that the stock scenes already move.

**Decision BRD-30 [new]:** the Board becomes a **command runtime**. A lesson is an ordered list of Board tool calls. The model writes the list (or, in conversation, single calls); code validates every call, computes every answer, and the browser only draws. Today's scene JSON compiles into the same commands, so the 10 stock scenes keep working unchanged.

Why commands and not one big JSON scene: they stream (beat 1 draws while beat 4 is still being written), they can be used live in conversation ("let me draw that"), each call is small enough to validate and repair on its own, and the pointer becomes a first-class command instead of a side effect.

### A.2 The command set

Every command is a function the model can call through LiteLLM tool calling, and also a row in a compiled lesson script. Arguments are typed (zod in the frontend, Pydantic on the server, one source of truth generated from the TypeScript types so they never drift).

| ID | Command | Arguments | What code does | Notes |
| --- | --- | --- | --- | --- |
| BT-01 | `board_layout` | `template`: `single`, `split`, `stack`, `grid2x2` | Sets named slots (`main`, `left`, `right`, `top`, `bottom`, `a` to `d`) | No pixel positions, ever |
| BT-02 | `board_clear` | `region`: slot name or `all`; `keep`: element ids | Removes elements with a short fade | Clearing the element an open ask depends on is rejected |
| BT-03 | `board_write` | `id`, `slot` or `near: id`, `kind`: `text`, `math` (KaTeX), `code`, `list`, `callout`, `quote`; `content` with focus tags; `style`: `plain`, `rule`, `muted` | Lays out text, renders math and code locally | `rule` style holds the one-line rule of the lesson (BRD-04), 9 words at most, key terms in `*stars*` (as today) |
| BT-04 | `board_draw` | `id`, `slot`, `component` from the catalogue (A.3), `data` | Builds the component, lays it out, and computes its derived facts (heights, results, equilibria, contrast ratios) | Answers live in this computed state, never in the model's text |
| BT-05 | `board_step` | `component_id`, `op`, `args` (for example `insert 7`, `run query`, `traverse bfs from A`) | Animates one operation and updates the computed state | The model chooses the operation; code works out the result |
| BT-06 | `board_mark` | `target` (an element id or a part, such as `bst.node:7`), `style`: `circle`, `underline`, `highlight`, `arrow`; `from` for arrows | Draws the mark with the pencil | Marks never reveal a hidden answer part (lint L6) |
| BT-07 | `board_point` | `target`, `hold_ms` (default 900) | Moves the pointer on an eased path to the target and holds | The HeyClicky behaviour. Usually triggered by focus tags (A.4), rarely called directly |
| BT-08 | `board_zoom` | `target` or `slot`, `scale` (1 to 3), `ms` | Zooms the camera on the target, keeps it centred | `board_zoom(reset)` returns to the whole board |
| BT-09 | `board_say` | `text` with focus tags; `beat` name from the arc (BRD-02 to BRD-08) | Releases the sentence to the dock, the narration and (when voice is on) TTS | Sentences pass the same validators as chat (leak, numbers, length; LLM_v2 §2) |
| BT-10 | `board_ask` | `component_id`, `ask`: `tap`, `order`, `fill`, `choose`, `type`, `code`; `prompt`; `options` for choose | Opens a graded turn. **The key comes from the component's computed state on the server**; the browser gets the prompt and the options, never the key | Exactly one open ask at a time; ends the beat |
| BT-11 | `board_variant` | `component_id`, `seed` | Re-draws the component on fresh data for the "On your own" step (BRD-07) | Code checks the new data differs and the answer differs |
| BT-12 | `board_cite` | `citation_id` (a note page or a video segment id) | Shows a citation chip; the link is built by code | The model never writes a URL (`research/04` §6) |
| BT-13 | `board_checkpoint` | `name` | Saves the beat index for resume (LLM_v2 §4) | Free; one per beat |

Not commands: grading, points, evidence writes. Those happen in the engine after `board_ask` returns, exactly as today.

### A.3 The component catalogue

Two tiers (`research/04` §5.3):

**Checked kinds**: the component's code computes every answer, so they can carry a graded ask.

| Family | Today [built] | Add for v2 [new; order set by the readiness audit] |
| --- | --- | --- |
| CS | tree, stack, table (SQL), schedule, matrix | graph traversal, array and sorting trace, hash table, truth table, recursion call stack |
| Maths and AI | equation, matrix | probability tree, number line, plot with computed points, confusion matrix (evaluating a model) |
| Economics and finance | funnel | supply and demand (equilibrium computed), compound interest table |
| Design | contrast | spacing grid (consistency computed), target size (Fitts), reading order |
| Civil services | none | timeline ordering (dates in data), map region select (only with an open-licence base map in the image) |

**Explain primitives**: for any subject, never graded: text, math, plot, diagram (nodes and edges, auto layout), table, timeline, flow, two-column compare, callout, code block with highlighted lines.

A new checked kind is added when two course families need it, and only with a unit test that pins its answers.

### A.4 Focus tags: how the pointer knows where to go

The brief asks for "focus type code tags" that animate the pointer. The tag lives inside the text of `board_say` and `board_write`:

```text
Smaller goes <f ref="bst.node:3">left</f>, bigger goes <f ref="bst.node:9">right</f>.
```

Rules:

1. `ref` must name an element or element part on the board at that moment (lint L2).
2. **Timing.** We have no word-level timestamps from Indus or LiteLLM (`research/04` §5.4). So the runtime estimates each tag's time as its character offset ÷ sentence length × the audio clip's duration, and starts the pointer 150 ms early so it **arrives before the word**. With voice off, the same estimate uses the word-reveal timer (52 ms a word today).
3. **At most one focus tag per clause and two per sentence** (lint L4). Pointing is useful when specific and rare; a video-lecture study found no gain from a cursor that moves all the time (`research/04` §5.4).
4. A tag can carry an action: `<f ref="x" do="circle">`, `do="zoom"` or `do="underline"`. The default is `point`.
5. Tags are stripped before text reaches TTS and the transcript; they survive in the stored command list for replay.

**Point to ask** [new]: the student can tap any element and ask "what is this?". The side lane receives the element id and the scene state, so the answer is about exactly that element (LLM_v2 §5).

### A.5 How a lesson is generated

1. **Code picks** the candidate checked kinds from the card's skill tags and course family; the model chooses among at most three (`research/04` §5.5).
2. **Code builds the prompt** in five layers: the command catalogue (generated from the types, one tiny example per command), teaching rules (one idea per lesson, signalling, segmenting, the student's turn last), the course family's idioms, the student block (goal, level, past mistakes, language), and the card's notes with citation ids.
3. **The model writes the command list** with structured output (`response_format` JSON schema, strict) as `{beats: [{name, commands: [...]}]}`. Data-bearing commands (`board_draw`) come first so code can compute answers before any narration.
4. **Code validates** every command with the lints below, computes all answers, and checks the variant.
5. **Repair once.** On failure, one call with the list of errors; on a second failure, the verified stock lesson (BRD-14).
6. **Cache** the validated list by `(card, level, language, scene_version, seed)`. Pre-generate the next two cards when a plan is made. Replays are exact.
7. **Live use in conversation**: in the dock or a side question, Plux may call `board_write`, `board_draw`, `board_mark`, `board_point` and `board_zoom` one at a time (no `board_ask`, no evidence). Each call is linted on arrival.

The `scene` call's model, caps, timeout and fallback are in `04g` §1.

**Lints** (`scenes/lint.ts`, run on server and client):

| ID | Lint |
| --- | --- |
| L1 | Every command matches its schema; ids are unique |
| L2 | Every `target`, `ref` and `component_id` exists when the command runs |
| L3 | At most 12 elements visible; text fits its slot at the minimum font size |
| L4 | At most two focus tags per sentence; at most one pointer move per clause |
| L5 | Exactly one `board_ask` per graded beat, and it is the last command of the beat |
| L6 | No command reveals the answer part of an open ask (no mark, point or write on it) |
| L7 | A variant uses data that differs, and its computed answer differs |
| L8 | Every number in `board_say` appears in the component's computed state or the student facts (the numbers validator) |
| L9 | Estimated lesson time fits the student's chosen session length |
| L10 | Every `board_cite` id exists in the retrieved notes for this card |

### A.6 What the student sees

A lesson opens within 3 seconds with named loading steps (v0.2 NFR-02). The pointer moves like a teacher's chalk: eased, a little ahead of the words, then still. Zoom is used for one thing at a time and always returns. When the student answers, the component shows the consequence of their answer ("you put 7 at the root, so 3 has nowhere to go"), computed by code. Reduced motion turns pointer travel and zoom into instant highlights.

### A.7 Evals for the Board

Per course family, 20 cards [untested count]:

| Measure | Bar [untested] |
| --- | --- |
| First-pass validity (no repair) | 80% or more |
| Fallback to stock | 5% or less |
| Time to first beat | under 3 s p50 with cache cold; under 300 ms cached |
| Pointer precision: a focus tag's target is the thing the sentence talks about | 95% on a hand-labelled set of 50 sentences |
| Answers in the frontend bundle | zero (a bundle grep in CI) |
| Taste | the blind fresh-eyes reviewer, two rounds in a row above the stock scenes |

---

## Part B. Plux's proactive to-dos

### B.1 What the brief asks

The brief: Plux should **make plans or proactively suggest to-dos that sit outside the product**, relevant from the graphs, with a strong retrieval design. Today v0.2 has outside steps (OUT-01 to OUT-06): a plan step done away from the product, named exactly, with a return check. They come from the plan only. v2 makes Plux **find** them.

Interviews say why it matters: 23 of 30 students described real work no course or app records (P8), professors were found by luck (P14), exams stack up with no plan (P13), and goals come from what seniors and friends say (P4).

### B.2 Kinds of to-do

| Kind | Example | Grounded in |
| --- | --- | --- |
| Learn | "Watch lecture 7, 12:30 to 24:10, on AVL rotations" | A resource or a video segment tied to a skill |
| Practise | "Do 3 medium graph problems on a practice site, then come back for a 2-minute check" | A skill, a practice platform record |
| Build | "Add a search feature to your project; it proves Search trees" | A milestone card (CARD-14) |
| Meet | "Ask the professor who works on robotics perception about a summer project" | A faculty record (public page, research areas) |
| Join | "The ML club's paper reading is on Thursday" | A club or place record |
| Apply | "Research-internship applications close on 15 Jan" | An opportunity record with dates |
| Prepare | "Book the GRE by {date} to get scores before the {deadline_month} deadline" | An exam record with dates, plus the student's target |
| Register | "Pick this open elective in registration week" | The catalogue and rules (always valid by code) |
| Reflect | "Write two lines on what you learnt at the hackathon" | An outside step just done |

### B.3 The data it needs [new seed data]

Everything is seeded at build time and loaded at start. **No live fetch** (PS §5).

| Table | Fields | Source |
| --- | --- | --- |
| `places` | id, kind (lab, club, cell, library, centre), name, what happens there, skills tags, how to reach, source_url, last_checked | Public institute pages; anonymised in judge-facing copy |
| `people` | id, role (faculty, staff), research areas (free text and skill tags), courses taught, how to contact (public only), source_url, last_checked | Public faculty pages only. **No personal data beyond what the page lists** |
| `opportunities` | id, kind (hackathon, internship window, research internship, competition, scholarship, exam registration), title, eligibility (year, programme, CGPA), skills tags, opens, closes, source_url, last_checked | Public announcements; historical dates labelled "usually" when the current year isn't published |
| `exams` | id, name (GRE, TOEFL, GATE, CAT, UPSC prelims and mains), sections, typical windows, lead time, source_url | Official exam pages |
| `calendar` | term dates, exam weeks, registration week, fest and holidays | Institute calendar (`seed/calendar.csv` is sample data today) |
| `platforms` | practice sites and what they're good for, by skill | Our curation |

Every row carries `valid_from`, `valid_to` and `last_checked`. A row past `valid_to`, or not checked for a term, is **never suggested**.

### B.4 The pipeline

```
trigger (session start, weekly reckoning, new evidence, a date entering its window, the student asks)
  -> candidates by code (graph walk + rules)
  -> retrieval to ground each candidate (hybrid search)
  -> scoring and filtering by code
  -> Plux writes the card (one short model call, Luna low)
  -> validators
  -> shown as a proposed to-do
```

**1. Candidates by code.** For each open journey: the highest-weight cards not yet at the goal's level; the next milestone; gates within their lead time (an exam, an application). For each, query the seed tables by skill tags, goal, programme, year and dates. This produces typed candidates with entity ids. Nothing is invented at this stage.

**2. Retrieval to ground them.** Graph first (`03e` DSY-01): resolve to skill ids, pull material through edges, then hybrid search ranks inside that set. Hybrid search over resources, notes, video segments and the seed tables: Postgres full-text and pgvector fused by reciprocal rank (k = 30, as built in T030 and measured in I-405), through `ground()` over `kb/src/kb/retrieve.py` (`04d` §2 and §6). Keyword-only when `EMBEDDING_MODEL` is unset. Queries are built by code from the candidate (skill names, aliases, course codes), not from free text, so retrieval is repeatable. Each window carries a short contextual header written once at build time (`research/04` §6).

**3. Score and filter (code):**

```
value = goal_weight(card) × gap(card)            # how far from the goal's level
      × urgency(dates)                            # 1 when inside lead time, decays outside
      × feasibility(minutes, hours_left_this_week)
      × fit(preferences, past declines)
      × novelty(not suggested in the last 14 days)
```

Filters: eligibility (year, programme, CGPA), stale rows, clashes with exam weeks (campus weather, OUT-12), and the cap.

**4. Plux writes the card** (one call, Luna at low effort, structured output): title (8 words at most), why (one sentence naming the goal and card), the exact action, where (an entity id, never a URL), when, minutes, and how we'll check it on return.

**5. Validators (code):** every card names at least one entity id that exists; every date and number comes from a record; the link is built by code; the why names a real card in the student's plan; length limits; tone rules (`research/05b`). A failing card is dropped, never repaired by hand-waving.

### B.5 How students see and use them

- **TODO-01** At most **3 open proactive to-dos** at once, on Today's "Coming up" and as quests in the Daily Deck (DLY-05).
- **TODO-02** **Proposed, never forced.** Accept puts it on the plan as an outside step (v0.2 OUT-01 to OUT-06). "Skip this" asks for one tap of reason and stores it as a preference (v0.2 CHG-06).
- **TODO-03** **Return check.** Every accepted to-do that touches a skill comes back as a 2-minute in-app check (OUT-04) or a viva (OUT-10). In-app checks can count toward proof. A confirmed outside-work viva can raise only the displayed level (STU-04).
- **TODO-04** **Why this?** Every card answers "why" from the plan's own path (goal → card → skill → this step), with the source (YAP-03).
- **TODO-05** **From conversation.** "I have a hackathon this weekend" becomes a constraint and, if relevant, a reflect to-do afterwards (v0.2 OUT-06).
- **TODO-06** In Just talk, Plux may propose to-dos that test a goal ("spend one evening on a PM case, then tell me how it felt"), the taster tasks of `research/01` §5.

### B.6 Evals

| Measure | How | Bar [untested] |
| --- | --- | --- |
| Grounded | Share of to-dos whose entity, date and source check out | 100% (a code check on every card) |
| Relevant | Blind rating of 50 to-dos for 10 synthetic students against their plans | 4 of 5 average |
| Eligible | Share suggested to a student who meets the eligibility | 100% |
| Stale | Share past `valid_to` or unchecked for a term | 0% |
| Accepted and returned | Accept rate, return-check pass rate | Reported, then targeted after real use |
| Repeatable | Same state, same candidates and order | 100% (the model only words the card) |
