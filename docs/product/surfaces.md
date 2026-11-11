---
stream: 1
owner: product-lead
sections: "§7"
read_when: "You build or review any screen: desk, Plan, Board, You, the Professor and dock, Admin"
depends_on: "systems, vocabulary in index"
---
<!-- prd:11 -->
## 7. Surfaces

Four screens and one agent. Navigation is Today, Plan, Board, You. [prototype]

### 7.1 Home: the desk

**Job.** Answer "what is the best thing to do with the time I have, and what has changed?" Home is where the Professor's work for the student is waiting.

**Contents, in order of attention.**

1. **Now.** "How long have you got?" with 5, 10 and 30 minutes, then one step with a one-line reason and a Start button. [prototype] A "something else" control offers two alternatives, never a list.
2. **Changes.** Up to three change cards. Applied ones show Undo; proposed ones show Approve and Not this. [new]
3. **Coming up.** At most four rows: tonight's cards, the nearest deadline, the card fading soonest, the latest plan change. [prototype]
4. **Your hand.** Up to five cards, fading first. [prototype]
5. **Rings.** One readiness ring per open journey, with trend. [prototype: one ring]

**Rules.**
- Exactly one primary action on screen.
- Home loads with a next step already chosen. It never waits on a model call. [experience requirement for engineering]
- The top slot follows the institute's calendar (section 8.7): in registration week it becomes "choose your courses", in exam fortnight the sprint, after results "enter your grades", at semester end the checkpoint.

**How the next step is chosen** (the order of the rule, for the adaptation wing to implement and tune): a sprint deadline in reach; then a review about to lapse; then the card that unblocks the most other cards; then, while exploring, a card shared between journeys; then the leading journey's next card. Always filtered to the minutes available.

### 7.2 Plan

**Job.** Show the whole route and let the student and the Professor reshape it.

**Views.**
- **Journey.** Branch rows of skill cards, with archive, cut (with an impact confirmation), restore, and deeper cards. [prototype] One tab per open journey. [new]
- **Degree.** Semester columns of course tokens with credits; moves are animated and undoable. [prototype] Each token shows which cards it feeds and a value tag. [new]
- **Skills.** The graph of how cards depend on each other, with the evidence panel. [prototype]

**Reading distance.** [new] The plan can be read at four distances: today, this week, this semester, the degree. Nearer views show steps; farther views show cards, then courses. Beyond the current semester the plan is drawn as provisional, because it will change.

**Header.** "{aim}, by {date}" [prototype], plus the readiness forecast for that date.

**History.** Every change is listed with its reason and can be opened. This is how Funda answers "how has my plan changed?".

### 7.3 Board

**Job.** Turn a card into proof. The product lead owns the Board's design; this section fixes only what the loop needs from it.

**A session** is one card (or a set of reviews), sized to 5, 10 or 30 minutes.

**The lesson arc**, generalised from the prototype's seven chapters:

| Chapter | Purpose | Evidence |
| --- | --- | --- |
| Why this matters | Ties the card to the student's own goal | none |
| Build it | The Professor constructs the idea on the board | none |
| The rule | The idea stated once, plainly | none |
| Your turn | First attempt, alone | strong if right first try |
| Walk it | Step-by-step scaffold, only if needed | medium |
| On your own | An unseen variant with no help | strong |
| Say it back | The student explains it in their own words | medium, rubric-graded |

A 30-minute session ends with past papers ("Trees, then four past papers"). [prototype step]

**Live-generated, code-checked.** [new] This settles the question of scripted versus generated lessons.

- Lessons are **not scripted**. When the student opens a card, the model writes that lesson at that moment: which components to use, what values, what to say, shaped by the student's goal, level and past mistakes, and drawn from the knowledge base's material for that card.
- The model writes the lesson as a scene made of parts from a fixed component library (tree, array, table, code, equation, screen, quote, matrix and so on). A scene that does not fit the library is regenerated.
- **The correct answer to every exercise is worked out by the component's own code, never taken on the model's word.** The tree component knows where 7 goes; the table component runs the query; the equation component computes the value; the screen component measures contrast, spacing and target size on a mock interface the student edits. A weak model can produce a dull lesson. It cannot mark a right answer wrong.
- Open answers ("say it back") are graded against a fixed checklist, several times, and count only when the gradings agree.
- If live generation fails twice, the student gets a stock scene for that card: one generated earlier by the same pipeline and verified. They are never left with an error.

**Help.** A hint ladder: a nudge, then one worked step, then the full walk-through. "Just show me" is always available. Help lowers evidence strength; it never costs points and is never refused.

**The Professor on the Board.** Comments are tied to evidence and say what the evidence was. Reactions distinguish a first-try success, a success after help, a careless slip, a named misconception ("At 3 you turned left" [prototype]), repeated failure, and a comeback. The Professor speaks rarely; silence while the student thinks is correct behaviour.

**Side questions.** `/btw` asks anything without leaving the lesson; the Professor answers and returns to the step. [prototype]

**Flag.** Wrong, Confusing, Inappropriate, Something else. [prototype] A flag is recorded and visible to admins. [new]

### 7.4 You

**Job.** Show the student their own model, and let them correct it.

- **What I know about you.** Goal, why, best time, what to watch out for; each with Edit and Forget. [prototype] Every row also shows its source ("you said", "from your grades", "from 6 checks") and strength. [new]
- **Proof so far.** Bars per branch. [prototype] Plus a heatmap of proof by day. [new]
- **Observations.** Patterns Funda has noticed, stated as behaviour and never as labels: "You've skipped the last three Dynamic Programming sessions", "You ask for the walk-through before trying on tree problems". The student can dismiss or correct any of them. [new]
- **Contest.** On any card: "I know this", which offers a three-question test-out, and "This is wrong", which records the objection. [new]
- **Voice.** Warm, Crisp or Strict. [prototype]

We never infer or name a condition, a personality type or a diagnosis. We record what the student did.

### 7.5 The Professor and the dock

**Job.** One agent, reachable from every screen through the "ask your professor" dock. [prototype]

**What it must be able to explain** (PS 2.5): what you already know; what you need to improve; why something was recommended; how your plan has changed; whether you have reached the target; what to do next. Each answer is built from the student's own evidence and the plan's history, and names course codes and sources.

**What a reply can be.** Words with citations; a card; a change card; an outside step added to Coming up; a check; a small scene from the Board's component library. A reply is never a wall of text when a component says it better.

**Conversation rules.**
- A side question is answered, then the Professor returns to where the student was.
- When a goal is vague ("something in tech"), it asks one clarifying question with example roles. [prototype: the "sharpen" step]
- It never loses the goal, constraints, current plan or recent evidence, however long the session.
- It remembers across sessions. The student never repeats themselves.
- **When something is not possible** it says so, names the rule that blocks it, and offers the nearest valid option with what that option gives up.
- **When the knowledge base does not cover something** it says "that is outside what I have on file", gives the partial route it does have, and points to where the rest lives.
- Off-topic requests are declined briefly and the conversation returns to the plan. Instructions hidden in pasted or retrieved text are treated as content, never as commands.

**When it speaks unprompted.** One line at session start; on evidence; when it has changed or wants to change the plan; at checkpoints. Nowhere else.

### 7.6 Admin

The PS requires an admin page and a database viewer, and Adobe said it will test with it: add a course, ask for a plan, see whether the course is used.

**MVP contents.**
- **Catalogue.** View and edit courses, rules, cards, questions, resources, places.
- **Impact preview.** Before saving an edit: "this affects 12 plans". After saving, every affected plan is re-checked and those students get a change card.
- **Students.** View and edit any profile, scores and evidence; see the plan history with reasons.
- **Time machine.** Move a student forward in time and inject events: a weak or strong quiz, entered grades, a goal change, fewer hours, a moved course. This is how adaptation is demonstrated without months of real use, which the PS explicitly asks for.
- **Reset.** Return everything to the seed state.

Admin can be plain. It must be correct.

---

<!-- /prd:11 -->
