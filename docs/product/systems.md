---
stream: 1
owner: product-lead
sections: "§8"
read_when: "You touch cards and proof, points, pace, outside steps, plan changes (8.5), onboarding or the calendar"
depends_on: "loop"
---
<!-- prd:12 -->
## 8. Systems

### 8.1 Cards and proof

**Card front.** Name, art, proof state, weight (core, support, stretch), the journeys it counts for, and a fade indicator when a review is near. [prototype, plus "counts for"]

**Card back.** The bar; the evidence so far, newest first, each with its strength; the courses that teach it, by code; the resources for it; the next check. [prototype evidence text; new layout]

**Evidence strength.** [new, following PS 2.2]

| Strength | Examples |
| --- | --- |
| **Strong** | A check passed here alone, first try, on an unseen item; a timed set passed; a milestone passed on its rubric; a good institute grade in a mapped course |
| **Medium** | A check passed after a hint or walk-through; a say-back passed on the rubric; a verified certificate; a middling grade |
| **Weak** | "I know this"; an outside step ticked without a return check; a course completed with no grade entered |

**Proof states and what moves them.**

| State | Value in readiness [prototype] | Reached when |
| --- | --- | --- |
| Not started | 0 | Default |
| You said so | 0.1 | Weak evidence only |
| Practising | 0.4 | Some assessed evidence, below the bar. A good grade alone lands here, with a test-out offered |
| Proven | 1 | The bar is met. Default bar: two strong passes on different items, one an unseen variant done alone. A card may state its own bar |
| Review due | 0.7 | A proven card's review date has arrived and it has not been reviewed |

A review passed returns the card to Proven and pushes the next review further out. Two failed reviews return it to Practising. No card becomes Proven on weak evidence, ever.

**Test-out.** At first contact with a card, or on "I know this", three questions of rising difficulty can prove it in one sitting. This is how a strong student skips content, which the PS requires ("must not assign content the student has already mastered").

**Readiness** = weighted share of proof across a journey's cards; core counts 3, support 2, stretch is excluded. [prototype]

**Milestone cards.** The last branch of every journey is "where the rest gets tested for real" [prototype]: timed sets, a build, mock rounds. A build is proven by a rubric on the submission plus a short viva on the student's own work. A mock round is a structured interview scored on a rubric; text-based in the MVP.

### 8.2 Points and streaks

Points exist to make proof feel good. They never gate anything the goal needs.

**Earning.** [prototype formula, extended]
- A passed check earns 10 × weight (core 3, support 2, stretch 1) × streak multiplier.
- [new] Medium evidence earns half. A shown answer earns nothing.
- Say-back passed: 15. Milestone passed: 50. [15 is prototype; 50 is new]
- Each item pays once.
- Nothing is earned for time spent, logging in, ticking, or claiming.

**Spending.** Deeper cards [prototype prices 80 to 200], and later, cosmetic things for the Professor. Points cannot buy proof and never unlock a core or support card. [prototype rule, confirmed]

**Hints do not cost points.** We discussed charging for hints. The better mechanism is already in the design: a hint lowers evidence strength, which halves the points earned. The incentive is identical and help is never behind a price.

**Streak.**
- A day counts when the student passes at least one check or holds one review. Five minutes is enough.
- Multipliers: 3 days ×1.2, 7 days ×1.3, 14 days ×1.5. [prototype]
- [new] The streak freezes by itself on institute exam days and holidays, because Funda knows the calendar. The student also gets one rest day a week.
- A broken streak is stated once, without drama. The heatmap and the longest run remain.

**The real scoreboard** is the readiness ring. Points and streaks sit on top of it.

**Paying.** The only thing a student spends in Funda is time. Nothing is sold. (This settles the open question of "how much the user can pay".)

### 8.3 Pace and support

We discussed many modes: learn, practice, revision, pressure, guided, free. They reduce to two dials and one derived state. There is no mode selector.

| Dial | Applies to | Values | Meaning |
| --- | --- | --- | --- |
| **Pace** | A branch or sprint | Steady, Sprint | Sprint is deadline-driven: core cards only, "why" chapters trimmed, more past papers, ends in a cheat sheet (later). Steps skipped in a sprint are remembered and return in steady pace |
| **Support** | A step | Guided, Free | Guided: the Board teaches, then checks. Free: Funda names the source, the student learns elsewhere and returns to prove it |

**Session intent is derived from the card:** a new card is learning, a practising card is practice, a card with a review due is revision.

Funda sets the default for both dials (guided when the student is below level or struggling; sprint when the calendar says so) and the student can flip either at any time.

### 8.4 Outside steps

An outside step is a plan step done away from Funda: a section of an online course, a past paper on paper, a lab visit, a club meeting, a conversation with a faculty member, the incubation cell.

- It names exactly what to do and where, from the knowledge base. Links open in the student's browser; Funda itself fetches nothing.
- It appears in Coming up with a due date.
- Ticking it records weak evidence ("You said so").
- On return, Funda offers a two-minute check. Passing it turns the tick into proof.
- For steps with no checkable content (a meeting, a visit), the Professor asks one question, "what did you learn?", and records the answer as a memory.

This is also our to-do list. A student does not maintain a separate one; the plan's outside steps are the to-dos, and the Professor adds them from conversation ("I have a meeting at ten" becomes a constraint on today's plan).

### 8.5 Plan changes

**The change card.**

| Part | Content |
| --- | --- |
| What changed | "I moved Databases up" [prototype] |
| Why | The evidence or event behind it, linked: "You said backend, so it's first" [prototype] |
| What it costs or buys | Readiness by the target date before and after; credits; hours a week |
| Actions | Approve, Not this, Tell me more (or Undo, if already applied) |

**Autonomy tiers.** [new] How much the Professor may do alone.

| Tier | What | Behaviour |
| --- | --- | --- |
| 0 | Next exercise, difficulty, teaching approach | Silent |
| 1 | Add a review; insert a short prerequisite card; reorder this week's steps; skip a proven step | Applied, shown, undoable |
| 2 | Change weekly hours or pace; open or stash a sprint; swap an elective; move a course between semesters; change a target date | Proposed, needs approval |
| 3 | Change, add or drop a goal; commit | Only the student can do it. The Professor may raise it |

Every tier 1 to 3 change passes the rule checks before the student sees it. A change that would break a rule is never shown as an option.

**"Not this."** When a student rejects a recommendation, the Professor asks for the reason in one tap, records it as a preference or constraint with its source, and offers the best valid alternative with the trade-off stated. This is the PS's "student overrides" case.

**Events that must cause a visible change in the MVP.**

| Event | Expected change |
| --- | --- |
| Strong check or test-out | Skip ahead; the card's steps are removed |
| Weak check, repeated misses | A prerequisite card inserted; support switches to guided |
| Slow progress, many attempts, heavy hint use | Struggle protocol; smaller steps |
| Steps not completed | Week re-balanced; pace change proposed |
| Marks or grades entered | Cards updated; a backlog re-plans the trunk |
| Fewer or more hours | Forecast updated; trim to core proposed |
| Recommended course rejected | Valid swap proposed |
| Goal added, changed or dropped | Journeys re-drawn; trunk re-proposed |
| Interest and evidence diverge | The Fork |
| Exam or deadline approaching | Sprint proposed |
| Admin edits the catalogue | Affected plans re-checked; change card to each student |

**The struggle protocol.** [new] Our team's observation was that every skill has a hill where most people quit, and that getting over it with a hand held is what makes the rest enjoyable.

1. The hint ladder.
2. After a walk-through, one unseen variant alone. Passing earns strong evidence.
3. If the student cannot get three right in a row within ten attempts, stop. Step down to the prerequisite card, or teach it a different way.
4. The Professor says what happened plainly and what it is trying next.
5. Control returns to the student as soon as they pass alone.

### 8.6 Onboarding and diagnosis

The prototype's ten-step onboarding is the base. Four gaps to close: it offers one goal out of two, it does not collect completed courses or grades, it does not collect constraints, and nothing is saved.

**Stage A: to a first plan in about three minutes.**

| Step | Change from the prototype |
| --- | --- |
| Meet; who (name, 18+, consent) | Keep |
| Programme, year, semester | Add semester |
| Goals | Pick up to three, or "not sure". Mark one as leading if there is one. Four journeys offered |
| Sharpen | Keep. This is the clarifying question for vague goals |
| Claim | Keep. Claims show as outlines until tested |
| Check | Keep the two adaptive questions with "Don't know" and confidence |
| Time | Keep the session length; add hours a week |
| Voice | Keep |
| Reveal | "You're N skills from {goal}" with a dealt hand. With several journeys, one hand each |

Everything entered is saved, with its source recorded as "you said".

**Stage B: asked later, one thing at a time, only when it changes the plan.** The Professor says what the answer will buy: "To plan your semesters I need your courses and grades. Two minutes."

- Courses completed and grades, checked against the catalogue.
- Constraints: a credit cap, courses not to take together, a CGPA floor.
- A longer answer about short-term and long-term goals, turned into facts the student confirms.
- For late joiners: "tell me what you have done so far", typed or spoken, turned into claims confirmed one by one.

**Diagnosis is spread out, never an exam.**
- Two or three placement questions when a student first meets a card. These can prove it or skip a level.
- Never more than three assessment questions in a row outside a Board session.
- "Find my gaps" on the Board [prototype] runs a fuller diagnostic on demand: about ten questions, each chosen from the last answer, stopping when the picture is clear.
- Target: a usable picture of a journey in 12 questions or fewer. [untested]

### 8.7 The institute calendar

The academic calendar is seed data, and it drives the product's rhythm.

| Phase | Home's top slot | What Funda does |
| --- | --- | --- |
| Registration | Choose your courses | Proposes courses and electives by code, valid against all rules |
| Teaching weeks | The next step | Steady pace |
| Ten days before an exam | The sprint | Proposes a sprint for each exam course; shifts hours from journeys to the trunk; freezes streaks on exam days |
| After an exam | Enter your marks | Updates cards; adapts |
| Results | Enter your grades | Updates the trunk; handles a backlog |
| Semester end | The checkpoint | The Fork; drafts next semester |

**CGPA and skills in one budget.** The weekly hours are one budget split between the trunk and the journeys. The student sets a CGPA floor; the trunk's share is sized to protect it. Each course token carries a value tag: **feeds your goal** (go deeper here; it is worth more to you than its credits) or **degree requirement**. Electives are where one choice serves both, and Funda's elective recommendations say which cards each elective feeds.

---

<!-- /prd:12 -->
