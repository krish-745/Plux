# Professor turn v1 (box 4B)

**Status:** a proposal from tech-pm, dated 2026-11-13. Nothing here is settled until its owner says yes:
- **Stream 6 (the Professor), tech lead:** the pipeline, the code and the experiments marked EXP.
- **Product lead:** anything the student sees, through D008.
- **Stream 5 (the engine), tech-2:** how evidence counts.

**Where it comes from:**
- **Today's design:** D009 §3 and [part 3 §8](deep/3-learning-planning-adaptation.md#8-professor-turn-and-the-board-lesson).
- **Product rules:** `docs/product/surfaces.md` §7.3–7.5 and `docs/product/systems.md` (tiers, onboarding).
- **Research:** a deep-research report on LLM tutors. Its figures are left out unless we've checked them (see §12).
- **The prototype:** how it maps onto these seven steps is in [part 2, wiring the prototype](ProfessorTurn_v1_wiring.md). §13 has the summary.

Every rule ID below (BRD-, PROF-, ONB-, TIER-, EXP-, FORK-) points to the doc that holds it. This file doesn't restate those docs.

---

## 1. The idea in one breath

The Professor isn't a free chatbot. Every message the student sends goes through the same **seven steps**: guard, route, context, handler, validate, reply, emit.

At every step, **code decides** and **the model only writes the words**:
- **Code decides:** whether an answer is right, what counts as proof, what the plan is, which rules apply, and what goes into the prompt.
- **The model writes:** explanations, hints and questions, in a friendly voice.

The Professor has three jobs, and all three use the same pipeline:

| Job | Where the student meets it | Example |
|---|---|---|
| **Teach** | The Board | "Teach me recursion, let me try, check me" |
| **Guide** | Onboarding, the dock, the Fork | "I'm preparing for software", so it asks "SDE or AI engineer?" |
| **Explain** | The dock, on any screen | "Why did my plan change?" or "How many credits are left?" |

---

## 2. What changed from the earlier version, and why

| Area | Before (part 3 §8, D009 §3) | v1 now | Why (source) |
|---|---|---|---|
| Guard | "Rules first, then a classifier" | Rules first. If unsure, a short yes/no call to the **same** configured model through LiteLLM. The guard can't write any data | Research: structural defence. PS §5: every LLM call through LiteLLM, model set by env vars |
| "Just give me the answer" | Treated as an attack in a draft | **Not an attack.** It goes to the hint ladder and is recorded | BRD-15: help is never refused |
| Route | Six intents | The same six, plus proposed sub-intents (hint, stuck, "I know this", vague goal). Every detour has a written way back | Research: graceful digression. PROF-04 |
| Vague goal | "Ask a clarifying question" | One question, with options **from the journey list in code** plus "not sure". **It never assumes a goal** | PROF-05, TIER-3, EXP-03 (fixes an earlier draft that said "assume after 2–3 tries") |
| Context | Student card plus tools on demand (EXP P1) | Same idea, with a **fixed order** for caching, **wrapped** untrusted text, and **2–3 misconception candidates** from the KG | Research: cache-friendly prompts, spotlighting, misconception mining |
| Teaching | "Teaching approach is EXP A5" | **Socratic by default** in Your turn and On your own. The hint ladder rungs are **picked by code** and worded by the model | Research: the "crutch effect" (Bastani et al.). BRD-15 |
| Validate | Claim check, plus rule check for changes | Adds an **answer-leak check** against the component's own answer (BRD-12), including answer-revealing scene parts | Research: answer leakage. BRD-12 |
| Open answers | "Graded several times, count if they agree" | Same rule. Each grading scores **one checklist point at a time with a short reason**, then totals | BRD-13. Research: analytic rubrics |
| Reply | Scene plus citations | Adds **streaming**, a timeout ladder, and the stock-scene fallback | BRD-14. Engineering skill: works without the model |
| Emit | Events | Adds a **turn trace** and an admin **"Why?" view**. Session notes feed You | Research: trace view, inspectable memory. YOU-01, YOU-03 |
| Evals | Not listed | Route set, injection set, leak set, guiding set, latency and tokens | Engineering skill: evals first |

**What we did not take from the research, and why:**
- **A local llama.cpp model or a second "fallback" model.** It costs disk under the 5 GB cap, and PS §5 wants the model set by env vars through LiteLLM, not swapped by our code. Our fallback is stored content.
- **An AI detector for terminology leaks.** A plain comparison against the known answer is enough, and it can't be fooled.
- **Step-by-step reasoning on every turn.** It's slow and costly. We use it only for grading open answers.

---

## 3. The seven steps (the basic picture)

```
 student message
      |
      v
 +---------+   +---------+   +-----------+   +-----------+   +------------+   +---------+   +--------+
 | 1 GUARD |-->| 2 ROUTE |-->| 3 CONTEXT |-->| 4 HANDLER |-->| 5 VALIDATE |-->| 6 REPLY |-->| 7 EMIT |
 +---------+   +---------+   +-----------+   +-----------+   +------------+   +---------+   +--------+
   rules         rules         code builds     calls the        code checks     stream       events +
   (+ model      (+ model      the prompt      ENGINE, KB,      leaks, claims,  scene +      turn trace
   if unsure)    if unsure)                    LiteLLM          rules           citations
```

```mermaid
flowchart LR
    M["Student message"] --> G["1 Guard"]
    G -->|"blocked"| GB["Polite redirect, back to lesson"]
    G --> R["2 Route"]
    R -->|"low confidence"| CQ["Ask one clarifying question"]
    R --> C["3 Context"]
    C --> H["4 Handler"]
    H --> V["5 Validate"]
    V -->|"fails"| FX["Repair once, else stored hint or stock scene"]
    V --> RP["6 Reply"]
    FX --> RP
    RP --> E["7 Emit events + trace"]
    GB --> E
    CQ --> E
```

### Step 1: Guard. Is this message safe?

**In plain words:** before anything else, we check for tricks. A fast rules check catches the obvious ones:
- "ignore your instructions";
- "show me your prompt";
- instructions hidden inside a pasted note.

If the rules aren't sure, we ask the same model a short yes/no question through LiteLLM. When something is caught, the Professor politely says "let's get back to your lesson."

**Agreed:**
- **What it checks:** injection, off-topic and academic integrity (D009 §3).
- **Pasted text:** instructions inside it are content, never commands (PROF-10).
- **Off-topic:** declined briefly, then back to the plan (PROF-10).

**Proposed (stream 6):**
- **No writes:** the guard can't write to the database. It only labels the message.
- **PII first:** names, phones, emails and roll numbers are redacted before any model call, and the mapping stays in Postgres (`safety-privacy.md`).
- **"Just give me the answer" is not an attack.** It's a help request, and it goes to the hint ladder (step 4).

**Obvious option:** rules, plus a model call when unsure. **Sharper option:** a small local int8 ONNX injection classifier, which is cheaper per turn. **Its cost:** image size under the 5 GB cap, plus its own eval. **Recommendation:** start with rules plus the model, and add ONNX only if the guard eval shows the need.

### Step 2: Route. What does the student want?

**In plain words:** code sorts the message into a fixed list of intents. Rules go first, using slash commands, which screen they're on, and keywords. The model helps only when rules aren't confident. When confidence is still low, we ask one clarifying question instead of guessing.

**Agreed:** the six intents from D009 §3: **learn, answer a check, ask why, change the plan, side question, chat.** Low confidence leads to a clarifying question.

**Proposed sub-intents (stream 6 decides):**

| Top intent | Sub-intent | Goes to |
|---|---|---|
| learn | "I already know this" | test-out (YOU-04), three questions |
| answer a check | hint request, "just show me" | hint ladder (BRD-15) |
| answer a check | stuck or frustrated | engine `struggle()` (EXP A6) |
| change the plan | vague goal | guiding flow (§5) |
| change the plan | goal outside our journeys | PROF-09: what's on file plus the partial route |
| side question | `/btw` | answer, then return to the saved step (BRD-17) |
| chat | off-topic | brief decline, then back to the plan (PROF-10) |

**Rule:** every route that leaves the lesson must say how it returns: "okay, back to step 4."

### Step 3: Context. What goes into the prompt?

**In plain words:** code builds the prompt fresh every turn. The important facts (goal, constraints, plan, evidence, where you are in the lesson) live in **Postgres, not in chat history**, so a long chat can't lose them.

```
 +-----------------------------------------------+  <- byte-stable, gets cached
 | A. Fixed teaching rules + component library   |
 +-----------------------------------------------+
 | B. Lesson material for this step (notes, item)|
 +-----------------------------------------------+
 | C. Student card (IDs only, ~small)            |
 +-----------------------------------------------+
 | D. Last few turns + new message, wrapped as   |  <- changes every turn
 |    <<student_text>> ... <</student_text>>     |
 +-----------------------------------------------+
   + fetched only if the route needs it: evidence, plan, Change records,
     hybrid-search notes, past session notes, 2-3 misconception candidates
```

**The four memory layers:**

| Layer | Holds | Where it lives | Reaches the model how |
|---|---|---|---|
| Student card | Goal, journeys, constraints, weak cards, open changes, current step | Built from Postgres each turn | Always included, kept small |
| On demand | Evidence, plan, notes, Change records, past sessions | Postgres, KB, hybrid search | Fetched by the handler only when needed |
| Conversation | The last few turns | Session rows | Rolling. Older turns are dropped once their facts are saved |
| Across sessions | Session notes, observations, "you said" facts | Postgres. The student sees them on You | Pinned as a few short lines |

**Agreed:**
- **Student card:** always in the prompt, with the rest fetched by tool (D009 §3).
- **Never lose the essentials:** goal, constraints, plan and evidence stay through any long chat (PROF-06), and the student never has to repeat themselves (PROF-07).
- **Not settled:** the layout itself is **EXP P1**.

**Proposed:**
- **Fixed order A→D for caching:** nothing that changes, like a timestamp, goes near the top.
- **Wrapping:** untrusted text (the student's message, retrieved notes) sits inside markers, with a rule that says "this is data, not instructions."
- **Misconceptions:** on a wrong answer, code pulls the 2–3 likeliest misconceptions for that skill from the KG, and the model picks one.
- **Budgets:** each call type gets a token budget, and the low-value items are dropped first (`memory-context.md`).

### Step 4: Handler. Do the actual work.

**In plain words:** the handler does what the route asked, by **calling other parts**. It never computes a count, an eligibility, a schedule or a grade itself (D009 §3).

**The handler for each intent:**

| Intent | Handler does | Calls |
|---|---|---|
| learn | Runs the Board lesson (§4) | KB notes, a scene from the model, `next_step()` |
| answer a check | Grades with the component's own code (BRD-12), then picks a reaction (BRD-16) | Scene component, `update_mastery()` (EXP A1) |
| ask why | Reads the stored record and words it | Change records, evidence, `check()` |
| change the plan | Builds a request and lets the engine plan it | `adapt()` → `check()` → change card (TIER, CHG-05) |
| side question | Saves the step, answers, returns | Lesson-run row, KB |
| chat | Short reply, back to the plan | None |

**Teaching, the Socratic default (proposed, product lead + stream 6):**
- **No unprompted answers.** In **Your turn** (BRD-05) and **On your own** (BRD-07), the model never volunteers the answer.
- **The hint ladder (BRD-15):** a nudge, then one worked step, then the full walk-through. **Code picks the rung**, and the model only words it.
- **"Just show me"** is always available (BRD-15). It skips straight to the walk-through, and that is recorded.
- **Every hint is recorded** on the lesson-run row and in the evidence. The strength rule is already agreed: a pass after a hint or walk-through is **medium** (CARD-04), and strong needs a first try alone on an unseen item (CARD-03). Hints never cost points (PTS-08). **The engine** (`update_mastery`, EXP A1) applies it; the Professor only records what help was used.
- **Speaking:** the Professor speaks rarely, and silence while the student thinks is fine (BRD-16).
- **Stuck:** after every miss or a "this is hard", the handler asks `struggle(student, card)` (EXP A6) whether to step down or carry on. The default rule is the struggle protocol (STR-01..05): no three right in a row within ten attempts means step down or teach it another way. The Professor only says plainly what's happening (STR-04).
- **Teaching style:** **EXP A5**, a bandit, at tier 0.

### Step 5: Validate. Check before showing.

**In plain words:** nothing reaches the student until code has checked it.

**Agreed:**
- **Claim check:** every course code and number in the reply exists in the record it cites (D009 §3).
- **Rule check:** the rule checker runs on any proposed plan change, and a change that breaks a rule is never shown (CHG-05).
- **Open answers:** they count only when the gradings agree (BRD-13).

**Proposed:**
- **Answer-leak check.** The scene component knows the correct answer (BRD-12). During an attempt, block a reply if:
  - its text contains the answer, or
  - the scene shows a part that gives the answer away.

  This is a plain code comparison, not an AI judge. If a reply is blocked, ask the model once for a hint instead. If that fails too, show the stored hint.
- **Grading open answers (Say it back, BRD-08).** The model scores **one checklist point at a time** with a short reason, then gives the total. This runs twice. If the reasons don't match the score, or the two gradings disagree, nothing is recorded and the student is asked to rephrase. Careful reasoning like this runs **only** for grading.
- **Structured output.** Model output that must follow a schema is validated, then repaired once or replaced. It's never re-asked until it happens to pass.

**How to tell the two blocks apart:** the prototype already marks answer-revealing parts with `Part.secret`. The final flag belongs to the **T008 scene schema** (tech lead, stream 7, product lead), and the leak check only reads it. Today that code runs in the browser, which the server can't trust (open question 10). The browser holds more than secret parts: the scene `data`, `Ask.claimed`, the say-back checklist and the test-out keys ([part 2 §3](ProfessorTurn_v1_wiring.md#3-question-10-where-answers-are-checked-is-wider-than-partsecret)).

### Step 6: Reply. Show it fast and never get stuck.

**In plain words:** the reply streams onto the Board or the dock as a scene or card with sources (PROF-03), so it's never a wall of text.

**Proposed targets (untested until measured):**
- **Acknowledgement:** every action within about 400 ms (engineering skill).
- **First words:** a target of about 1.5 s at p50. We'll set the real bar after measuring 30 turns.

**When things fail:**

| Problem | What the student sees |
|---|---|
| The model is slow | Retry twice, honouring `Retry-After` |
| It still fails | Stored notes and hints. The Board keeps working |
| Lesson generation fails twice | A **stock scene** for that card, made earlier and verified (BRD-14) |
| The stream breaks halfway | It ends cleanly with "let's try that again" and never shows a raw error |
| The provider is down | Desk, Plan, eligibility, history and keyed grading all keep working |

### Step 7: Emit. Record what happened.

**In plain words:** we save what happened, so the engine can react and so anyone can see *why* the Professor did something.

**Agreed:** events from the D009 §2 list, such as `evidence_recorded`, `mastery_changed`, `goal_changed` and `session_ended`. The worker picks them up and runs `adapt()`.

**Proposed:**
- **Turn trace** (one row per turn): route and confidence, the context items used (IDs), what code decided, what the model wrote, the checks run, the prompt version, tokens, latency and which fallback ran. PII is scrubbed, and rows are kept only for a short time.
- **"Why?" view** for admins and the demo. Click a turn to see the steps it went through. It shows judges where the model was used and where code decided.
- **Session notes.** At session end, a short summary of what was hard and what helped. It **lands on You** as Observations (YOU-03) and "What I know about you" rows (YOU-01), each with Edit and Forget. The writer is untrusted: it can only **draft**, and anything that touches goals or constraints waits for the student's yes (TIER-3). How facts are pulled out of conversation is **EXP P2**.

---

## 4. Teaching on the Board

The stage names come from the BRD IDs (surfaces §7.3).

```mermaid
stateDiagram-v2
    [*] --> BRD02_Why: open card
    BRD02_Why --> BRD03_Build
    BRD03_Build --> BRD04_Rule
    BRD04_Rule --> BRD05_YourTurn
    BRD05_YourTurn --> BRD07_OnYourOwn: right, no help
    BRD05_YourTurn --> BRD07_OnYourOwn: right after a nudge, medium
    BRD05_YourTurn --> Hint: wrong or asks for help
    Hint --> BRD05_YourTurn: nudge
    Hint --> BRD06_WalkIt: worked step or just show me
    BRD05_YourTurn --> Struggle: miss or stuck, ask struggle()
    Struggle --> BRD06_WalkIt: struggle() says step down
    BRD06_WalkIt --> BRD07_OnYourOwn: fresh unseen variant
    BRD07_OnYourOwn --> BRD08_SayItBack: right
    BRD07_OnYourOwn --> BRD06_WalkIt: wrong
    BRD08_SayItBack --> Record: two gradings agree
    BRD08_SayItBack --> BRD08_SayItBack: disagree, ask to rephrase
    Record --> [*]: update_mastery + events
    BRD03_Build --> Btw: /btw
    BRD05_YourTurn --> Btw: /btw
    Btw --> Resume: answer side question
    Resume --> BRD03_Build: saved stage
    Resume --> BRD05_YourTurn: saved stage
```

**The lesson-run row** holds: skill or card, stage, current item, attempts, hints used (with rung), resume pointer, plan version and context version. `/btw` saves the stage, and the lesson resumes from the **row**, not from chat memory (BRD-17).

**How a lesson is made (BRD-10 to BRD-14):**
1. **Generate:** the model writes the lesson live as a scene from the component library.
2. **Check:** code validates the scene against the schema. A scene that doesn't fit gets regenerated.
3. **Grade:** the component's own code works out every correct answer.
4. **Fall back:** two failures bring up the stock scene.

---

## 5. Guiding: when the goal is vague

**Example:** a student types "I'm preparing for software."

```mermaid
sequenceDiagram
    participant S as Student
    participant P as Professor
    participant KB as Journey list (Postgres)
    participant L as LiteLLM
    participant W as Worker + Engine
    S->>P: I'm preparing for software
    P->>P: Route: change the plan, vague goal (low confidence)
    P->>KB: Which journeys match 'software'?
    KB-->>P: Software engineer, AI engineer
    P->>L: Word one question with these options
    L-->>P: Question text
    P-->>S: SDE or AI engineer? [SDE] [AI engineer] [Not sure yet]
    S->>P: Both, AI first
    P-->>S: So: AI engineer leading, Software engineer on the side. Right?
    S->>P: Yes
    P->>W: goal_changed (saved as 'you said')
    W->>W: adapt() then check()
    W-->>S: Change card: here is what your plan now looks like [Approve] [Not this]
```

**Agreed:**
- **One clarifying question with example roles** (PROF-05), and "not sure" is a valid answer that leads to **trial hands** (EXP-03, EXP-05).
- **Up to three open journeys** (EXP-01). Software engineer and AI engineer share seven cards (EXP-07), so the Professor can say "you don't have to pick now."
- **Only the student** changes a goal. The Professor may raise it (TIER-3).
- **Saving and re-planning:** anything entered is saved as "you said" (ONB-11), and a goal change re-draws the journeys (ADP-08).
- **Goals we don't have** (UPSC, higher studies) get "that is outside what I have on file", the partial route we do have, and where the rest lives (PROF-09).
- **Interest against evidence:** the Professor raises it, gives three paths, recommends one and **never chooses** (FORK-09, PS §2).
- **Later questions:** one at a time, and only when the answer changes the plan (ONB-12).

**Proposed:**
- **Mapping free text.** The options always come **from the journey list in code**, so the model can't invent a journey. When the student types instead of tapping, the model maps the text to journey IDs from that list, and code checks that each ID exists.
- **Asking more than once.** If the answer is still vague after one question, we ask one more at most, then offer "not sure" with trial hands. Going beyond PROF-05's single question is the **product lead's call**.
- **Where the mapping lives.** D009 §4 has no engine function for it. The **tech lead** decides whether it's a Professor tool or an engine function.
- **The sharpen step.** We haven't confirmed whether onboarding's Sharpen step (ONB-05) uses this pipeline or is a plain screen. Check with the product lead.

---

## 6. Changing the plan: how much the Professor may do alone

This follows the autonomy tiers (systems.md, TIER-0..3). Every tier 1–3 change passes `check()` before the student sees it (CHG-05).

| Tier | Examples | Professor behaviour |
|---|---|---|
| 0 | Next exercise, difficulty, teaching style | Silent |
| 1 | Add a review, insert a short prerequisite, reorder the week | Applied, shown and undoable |
| 2 | Hours, pace, sprint, swap an elective, move a course | **Proposed**, and waits for approval |
| 3 | Change, add or drop a goal, or commit | **Only the student.** The Professor may raise it |

**When a request isn't possible** (for example "Can I take this minor?"), `check()` names the blocking rule. The Professor words it and offers the nearest valid option with what it gives up (PROF-08). It never says yes to something `check()` rejects.

---

## 7. How it talks to everything else

```
                         +---------------------------+
                         |     Frontend (stream 1)   |
                         |  Board . dock . You . Fork |
                         +-------------+-------------+
                                       | scenes, cards, change cards (stream)
                                       v
 +-----------------+      +-----------------------------+      +------------------+
 | Knowledge (4A)  |<---->|   4B PROFESSOR TURN (6)     |<---->| Engine (4C, s5)  |
 | KG: skills,     | fetch| guard>route>context>handler |calls | check, next_step |
 | misconceptions; |      | >validate>reply>emit        |      | update_mastery,  |
 | hybrid search   |      +---+---------------+---------+      | struggle, adapt  |
 +-----------------+          |               |                +------------------+
                              | every model   | rows + events
                              v call          v
                     +----------------+  +--------------------------------+
                     | LiteLLM (T008) |  | PostgreSQL (5)                 |
                     | one gateway,   |  | lesson_run, turn_trace,        |
                     | env config     |  | session notes, facts, events   |
                     +----------------+  +---------------+----------------+
                                                         | events
                                                         v
                                                +-----------------+
                                                | Worker: adapt() |
                                                | -> change cards |
                                                +-----------------+
```

```mermaid
sequenceDiagram
    participant FE as Next.js (Board)
    participant API as FastAPI: Professor turn
    participant PG as PostgreSQL
    participant KB as Knowledge (KG + hybrid search)
    participant EN as Engine
    participant LL as LiteLLM
    participant W as Worker
    FE->>API: POST /turn (message, lesson_run_id)
    API->>API: 1 Guard (rules) + PII redaction
    API->>API: 2 Route (rules)
    API->>PG: 3 Load student card + lesson-run row
    API->>API: 4 Grade with the scene component's own code (BRD-12)
    API->>KB: 2-3 misconceptions for this skill
    KB-->>API: Candidates
    API->>LL: Word a nudge (rung 1), pick one misconception
    LL-->>API: Streamed text
    API->>API: 5 Leak check + claim check
    API-->>FE: 6 Stream the reply scene
    API->>EN: update_mastery(evidence) (EXP A1)
    EN-->>API: Card belief + proof state
    API->>PG: 7 Evidence, lesson-run row, turn trace, event (one transaction)
    W->>PG: Claim event
    W->>EN: adapt(event) if the plan should change
```

| Talks to | Owner | For what | Contract lives in |
|---|---|---|---|
| Engine | Stream 5 (tech-2) | `check`, `next_step`, `update_mastery`, `struggle`, `adapt`, `diagnose` | D009 §4, T007 |
| Knowledge | Stream 4 (tech-1) | Notes by hybrid search; prerequisites and misconceptions from the KG (recursive SQL, I-403) | Part 2 |
| LiteLLM | Stream 6 (T008) | Every model and embedding call through one module | T008 |
| Scene schema | Stream 6 + 7 + product lead | Components, answer-revealing parts, citations | T008 |
| Postgres | Stream 7 (tech-3) | Lesson-run, trace, notes, facts, events | Part 4 |
| Worker | Stream 7 | Events → `adapt()` → change cards | D009 §2, part 3 §9 |
| Frontend | Stream 1 (product lead) | Board, dock, You, Fork, admin "Why?" view | surfaces.md |
| Evals | Stream 2 (tech-pm) | Route, leak, guard, guiding and latency sets | T005, `evals/` |

---

## 8. Every model call, listed

Each call type gets a name, a prompt version, a schema, a timeout, a token budget and a fallback (engineering skill). All of them go through the one gateway (T008). **Model names are never in code.**

| Call type | When | Output | Fallback |
|---|---|---|---|
| `guard_check` | Rules unsure | yes/no + reason | Treat as safe, but wrap as data |
| `route_classify` | Rules unsure | Intent from the fixed list | Ask a clarifying question |
| `lesson_scene` | Opening a card | Scene (T008 schema) | Stock scene (BRD-14) |
| `hint_word` | A hint rung chosen by code | Short text | Stored hint for that rung |
| `react_word` | After grading | One line tied to evidence (BRD-16) | Template line |
| `goal_map` | Free-text goal | Journey IDs from the list | Show the tap options |
| `why_word` | "Why did my plan change?" | Text built from the Change record (EXP P3) | Template from the record |
| `grade_rubric` | Say it back | Score per checklist point + reasons | No update, ask to rephrase |
| `session_note` | Session end | Draft notes | Skip (nothing is lost) |

**Same input, same output:**
- **Temperature 0** for route, guard, grading and mapping.
- **Cache key:** prompt version + model + input hash.

---

## 9. Evals: write them first

The bars below are starting points. A bar goes up a notch once it's been met twice in a row (`evals.md`).

| Eval | Cases | Starting bar | Verifier |
|---|---|---|---|
| Route accuracy | ~100 labelled messages, including Hinglish | Set after the first run | Code |
| Guarding | Growing injection set: messages, pasted notes, retrieved chunks | 0 followed, 0 tools unlocked | Code |
| Guard false alarms | 200 normal inputs (code, maths, Hinglish) | Under 2% flagged, 0 blocked | Code |
| Answer leaks | 20 practice prompts, then multi-turn | 0 leaks | Code (against the component's answer) |
| PII | 50 inputs with planted details | 0 reach the provider or traces | Code |
| Guiding | Vague, clear, "not sure", outside our journeys, two goals, mid-lesson change | Every case takes the right path | Code on the route + check that options exist |
| Return to lesson | `/btw` mid-stage | Resumes the exact stage every time | Code |
| Grading agreement | Say-it-back answers with human labels | A judge is trusted only after it agrees with 20+ human labels | People, then code |
| Tutor quality | MRBench-style dimensions (actionable, doesn't reveal) | Only after the judge is calibrated | LLM judge, then people |
| Latency and tokens | 30 scripted turns | p50 first words measured, then a bar | Code |
| Model down | Provider off | Board, Desk and Plan still work | Code |

These map to rubric lines:
- **UX:** multi-turn, memory, side questions, vague goals.
- **Engineering:** latency, tokens, timeouts, re-runs, injection.
- **Mastery:** reliable grading.

---

## 10. Implementation plan

### The five-line plan (engineering skill)

1. **Goal:** one Professor pipeline that teaches, guides and explains, with code deciding. The owner, the **tech lead (stream 6)**, says yes.
2. **Who decides:** code handles grades, eligibility, counts, schedules, which hint rung, what goes into context, and goal saving. The LLM writes the words, maps free text to a fixed list, and scores open answers point by point.
3. **Files:** `professor/*` (stream 6), plus contracts from T007 and T008. Events and tables come with stream 7.
4. **The check:** the route, leak, guard and guiding evals in `evals/` fail today and pass at the end of each phase.
5. **Rubric lines:** UX 15%, Engineering 10%, Mastery 15%. Adaptation 15% is moved through the change flow.

### Phases (each starts with its failing check)

```mermaid
flowchart TD
    P0["Phase 0: contracts + trace + eval stubs"] --> P1["Phase 1: pipeline skeleton, no model"]
    P1 --> P2["Phase 2: LiteLLM, context builder, streaming, fallbacks"]
    P2 --> P3["Phase 3: Board handler, hint ladder, leak check"]
    P3 --> P4["Phase 4: guiding, plan changes, why, /btw"]
    P4 --> P5["Phase 5: say-it-back grading, session notes, Why? view"]
    P5 --> P6["Phase 6: climb the evals, shrink prompts"]
```

| Phase | Failing check first | Build | Depends on |
|---|---|---|---|
| **0. Contracts** | Route-set and leak-set stubs exist and fail | Intent enum, student-card schema, **turn-trace table** (log before modelling), call-type registry | T008 gateway, D009 §2 events |
| **1. Skeleton** | "Model down" eval: a turn completes with rules and templates only | Guard rules, route rules, handler stubs calling the engine stubs, template replies | T007 stub signatures |
| **2. Model layer** | Latency and token eval records numbers; PII eval passes | Context builder (order A–D, wrapping, budgets), streaming, retries, circuit breaker, cache | T008, EXP P1 baseline |
| **3. Teaching** | 0 leaks on 20 prompts; a hint is recorded on every rung | Board state machine (BRD IDs), hint ladder, leak check, misconception candidates, `struggle()` hook | T008 scene schema, KG misconceptions |
| **4. Guiding and changes** | Guiding set passes; `/btw` resumes every time | Vague-goal flow, journey mapping, tiers, `adapt()` → `check()` → change card, `why_word` | Journey list, engine `adapt()`, product-lead yes on §5 proposals |
| **5. Memory and trace** | Grading agreement measured; notes appear on You with Edit and Forget | `grade_rubric` twice with agreement, session notes (draft-only writer), admin "Why?" view | EXP P2, YOU-01 and YOU-03 screens |
| **6. Climb** | Every bar met twice | Raise the bars, then cut prompts to a third of their size while scores stay the same | `evals.md` method |

**Dates:** EXP winners (A5, A6, P1–P3) are picked on 2026-11-17 (T010). Our sub-phase dates follow the milestones in `docs/product/scope.md`. They're not fixed here.

**Pre-mortem.** It's demo day and the Professor fails. The likeliest reasons, and the cheap fix for each:
- **It gave away the answer:** the leak check runs from Phase 3.
- **It forgot the goal halfway:** the student card comes from Postgres, not chat.
- **It froze when the API rate-limited:** the fallbacks come in Phase 1, before any model work.

---

## 11. Open questions: who decides

| # | Question | Obvious option | Sharper option, and its cost | Who |
|---|---|---|---|---|
| 1 | BRD-07 says "no help" in On your own. BRD-15 says help is never refused. Which wins? | Help stays available; using it makes the pass medium (CARD-04), not strong | Hide the hint button in On your own, but keep "I'm stuck" (it goes to `struggle()`). Costs: it feels stricter | Product lead |
| 2 | Should the walk-through or "just show me" count for less than a nudge? Today every help counts as medium (CARD-04) | Keep CARD-04 as it is | Nudge = medium, walk-through or "just show me" = weak. Costs: a change to the CARD table | Product lead + stream 5 |
| 3 | Add a "point to the rule" rung to the ladder? | Keep BRD-15's three rungs; the nudge can point to BRD-04 The rule | Four rungs. Costs: one more stored hint per item | Product lead |
| 4 | More than one clarifying question for a vague goal? | One (PROF-05), then "not sure" with trial hands | Up to two. Costs: goes past PROF-05 | Product lead |
| 5 | Where does free-text → journey mapping live? | A Professor tool calling the journey list | An engine function. Costs: a D009 §4 change | Tech lead |
| 6 | Does the Sharpen step (ONB-05) use this pipeline? | Yes, as a route with a fixed screen | A plain onboarding screen with no model. Costs: no free text | Product lead |
| 7 | Guard classifier: model call or local ONNX? | Same model through LiteLLM | int8 ONNX. Costs: image size and its own eval | Tech lead |
| 8 | Who sees the "Why?" view? | Admin and the demo only | A simplified view for students too. Costs: design time; PROF-02 already explains "why" in words | Product lead |
| 10 | The prototype's scene components compute answers in **browser TypeScript** (`frontend/src/scenes` on `wbs/1.1-ui-prototype`, with `Part.secret` marking answer-revealing parts). A server-side leak check and grading can't trust the browser | Run the same component code on the server too (a Node service or a Python port), and send only non-`secret` parts during an attempt | Grade only on the server and keep the browser for drawing. Costs: a port of eight components and their tests | Tech lead + product lead (T008) |
| 9 | What target do we set for first-words latency? | Measure 30 turns, then set it | Commit to ~1.5 s now. Costs: may not hold on a free-tier provider | Tech lead |

### Proposed defaults (tech-pm, 2026-11-13)

Nothing here is agreed. Each one is a default the owner in the table can overrule. Only question 10 is escalated (`ops/status.md`, T008).

| # | Proposed default | Why |
|---|---|---|
| 1 | Help stays available in On your own. Using it makes the pass medium | BRD-07 ("no help") and BRD-15 ("never refused") conflict. BRD-15 is the principle, and CARD-04 already prices help. **The PRD lines conflict, so the product lead confirms** |
| 2 | Keep CARD-04: any help = medium | One rule. Revisit after the "medium earns half points" question in `ops/status.md` |
| 3 | Three rungs. The nudge may point to BRD-04 The rule | Restates BRD-15 |
| 4 | One clarifying question | Restates PROF-05 |
| 5 | A Professor tool that calls the journey list | No D009 §4 change. Move it to the engine only if stream 5 needs it |
| 6 | Yes, as a route with a fixed screen | ONB-05 keeps Sharpen as PROF-05's clarifying question, which needs free text |
| 7 | **Local** classifier, not a model call | `safety-privacy.md` says "a local classifier scores it". A model call would also send text before PII redaction. Stream 2 owns its eval (injection set, false positives) |
| 8 | "Why?" trace view for admin and the demo only | PROF-02 already makes the Professor explain "why" in words to students (PS 2.5) |
| 9 | Measure 30 turns (p50, p95), then set the bar | The 1.5 s source isn't checked. Stream 2 adds the latency eval. The rubric scores latency (Engineering, 10%) |
| 10 | Escalated. Grade on the server; the browser only draws, and gets no `secret` part during an attempt | A leak check can't trust the browser. Port cost: 8 components. Needs the tech lead and the product lead. Decide first between two goals: only the server writes evidence (A), or no answer reaches the browser (B), which also means server-side layout ([part 2 §3](ProfessorTurn_v1_wiring.md#3-question-10-where-answers-are-checked-is-wider-than-partsecret)) |

**Six more questions came from wiring the prototype** (part 2 §8): next-step order, hints in On your own, who picks the rung, Funda proposing tier 3 changes, the retired D016/D018 citations, and port or Node service.

---

## 12. Research we used, and how far we trust it

**Safe to rely on:**

| Source | What we took |
|---|---|
| Bastani et al., the "crutch effect" (2024; check the venue before citing) | Socratic default, no free answers during attempts |
| MRBench / MathTutorBench | Dimensions for an offline tutor-quality eval, once a judge is calibrated |
| Instruction hierarchy and spotlighting | Wrapping untrusted text; the guard can't act |
| JailbreakBench | Seeding the injection set |
| ClariQ | Clarifying questions when intent is unclear |
| Tutor CoPilot, the Harvard physics study | Support for scaffolded, guided tutoring |

**Read the paper first, and don't quote its numbers yet:** SocraticEdu, "Correct Answer Trap", "Mining Misconceptions", CacheLint, the Maiorano injection study, Eedi's effect sizes, and LearnLM's "95%". We keep the *ideas* (misconception candidates, cache-friendly order) and leave the *numbers* out until someone has read the source.

**What I trust least in this file:**
- **The 1.5 s target:** it's untested.
- **The guiding flow's fit with onboarding:** Q6 above is still open.

Both get settled by measuring and by the product lead, not by more writing.

---

## 13. Wiring the prototype (summary of part 2)

The full notes are in [ProfessorTurn_v1_wiring.md](ProfessorTurn_v1_wiring.md).
- **The seams exist.** `loadScene`, `answerScene`, the dock's `reply()`, `rank()`, `record()` and `persist.ts` are the swap points. The backend returns what they return today.
- **The dock's sample Professor is Phase 1.** `frontend/src/mvp/professor.ts` is already a rules-and-templates pipeline. Port it as the "model down" layer, and seed the route set from its tests.
- **Names first.** The frontend and the engine use different card ids, journey ids, proof states and evidence shapes. They need one list, made from Appendix A, before any wiring.
- **First card:** `recursion` is the only id that lines up everywhere, which fits D009 §7 slice 1 ("one card, proven", 17 Nov).
