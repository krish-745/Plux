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

**CARD-01** **Card front.** Name, art, proof state, weight (core, support, stretch), the journeys it counts for, and a fade indicator when a review is near. [prototype, plus "counts for"]

**CARD-02** **Card back.** The bar; the evidence so far, newest first, each with its strength; the courses that teach it, by code; the resources for it; the next check. [prototype evidence text; new layout]

**Evidence strength.** [new, following PS 2.2]

| ID | Strength | Examples |
| --- | --- | --- |
| CARD-03 | **Strong** | A check passed here alone, first try, on an unseen item; a timed set passed; a milestone passed on its rubric; a good institute grade in a mapped course |
| CARD-04 | **Medium** | A check passed after a hint or walk-through; a say-back passed on the rubric; a verified certificate; a middling grade |
| CARD-05 | **Weak** | "I know this"; an outside step ticked without a return check; a course completed with no grade entered |

**Proof states and what moves them.**

| ID | State | Value in readiness [prototype] | Reached when |
| --- | --- | --- | --- |
| CARD-06 | Not started | 0 | Default |
| CARD-07 | You said so | 0.1 | Weak evidence only |
| CARD-08 | Practising | 0.4 | Some assessed evidence, below the bar. A good grade alone lands here, with a test-out offered |
| CARD-09 | Proven | 1 | The bar is met. Default bar: two strong passes on different items, one an unseen variant done alone. A card may state its own bar |
| CARD-10 | Review due | 0.7 | A proven card's review date has arrived and it has not been reviewed |

**CARD-11** A review passed returns the card to Proven and pushes the next review further out. Two failed reviews return it to Practising. No card becomes Proven on weak evidence, ever.

**CARD-12** **Test-out.** At first contact with a card, or on "I know this", three questions of rising difficulty can prove it in one sitting. This is how a strong student skips content, which the PS requires ("must not assign content the student has already mastered").

**CARD-13** **Readiness** = weighted share of proof across a journey's cards; core counts 3, support 2, stretch is excluded. [prototype]

**CARD-14** **Milestone cards.** The last branch of every journey is "where the rest gets tested for real" [prototype]: timed sets, a build, mock rounds. A build is proven by a rubric on the submission plus a short viva on the student's own work. A mock round is a structured interview scored on a rubric; text-based in the MVP.

### 8.2 Points and streaks

**PTS-01** Points exist to make proof feel good. They never gate anything the goal needs.

**Earning.** [prototype formula, extended]
- **PTS-02** A passed check earns 10 × weight (core 3, support 2, stretch 1) × streak multiplier.
- **PTS-03** [new] Medium evidence earns half. A shown answer earns nothing.
- **PTS-04** Say-back passed: 15. Milestone passed: 50. [15 is prototype; 50 is new]
- **PTS-05** Each item pays once.
- **PTS-06** Nothing is earned for time spent, logging in, ticking, or claiming.

**PTS-07** **Spending.** Deeper cards [prototype prices 80 to 200], and later, cosmetic things for the Professor. Points cannot buy proof and never unlock a core or support card. [prototype rule, confirmed]

**PTS-08** **Hints do not cost points.** We discussed charging for hints. The better mechanism is already in the design: a hint lowers evidence strength, which halves the points earned. The incentive is identical and help is never behind a price.

**Streak.**
- **PTS-09** A day counts when the student passes at least one check or holds one review. Five minutes is enough.
- **PTS-10** Multipliers: 3 days ×1.2, 7 days ×1.3, 14 days ×1.5. [prototype]
- **PTS-11** [new] The streak freezes by itself on institute exam days and holidays, because Funda knows the calendar. The student also gets one rest day a week.
- **PTS-12** A broken streak is stated once, without drama. The heatmap and the longest run remain.

**PTS-13** **The real scoreboard** is the readiness ring. Points and streaks sit on top of it.

**PTS-14** **Paying.** The only thing a student spends in Funda is time. Nothing is sold. (This settles the open question of "how much the user can pay".)

### 8.3 Pace and support

**PACE-01** We discussed many modes: learn, practice, revision, pressure, guided, free. They reduce to two dials and one derived state. There is no mode selector.

| ID | Dial | Applies to | Values | Meaning |
| --- | --- | --- | --- | --- |
| PACE-02 | **Pace** | A branch or sprint | Steady, Sprint | Sprint is deadline-driven: core cards only, "why" chapters trimmed, more past papers, ends in a cheat sheet (later). Steps skipped in a sprint are remembered and return in steady pace |
| PACE-03 | **Support** | A step | Guided, Free | Guided: the Board teaches, then checks. Free: Funda names the source, the student learns elsewhere and returns to prove it |

**PACE-04** **Session intent is derived from the card:** a new card is learning, a practising card is practice, a card with a review due is revision.

**PACE-05** Funda sets the default for both dials (guided when the student is below level or struggling; sprint when the calendar says so) and the student can flip either at any time.

### 8.4 Outside steps

An outside step is a plan step done away from Funda: a section of an online course, a past paper on paper, a lab visit, a club meeting, a conversation with a faculty member, the incubation cell.

- **OUT-01** It names exactly what to do and where, from the knowledge base. Links open in the student's browser; Funda itself fetches nothing.
- **OUT-02** It appears in Coming up with a due date.
- **OUT-03** Ticking it records weak evidence ("You said so").
- **OUT-04** On return, Funda offers a two-minute check. Passing it turns the tick into proof.
- **OUT-05** For steps with no checkable content (a meeting, a visit), the Professor asks one question, "what did you learn?", and records the answer as a memory.

**OUT-06** This is also our to-do list. A student does not maintain a separate one; the plan's outside steps are the to-dos, and the Professor adds them from conversation ("I have a meeting at ten" becomes a constraint on today's plan).

### 8.5 Plan changes

**The change card.**

| ID | Part | Content |
| --- | --- | --- |
| CHG-01 | What changed | "I moved Databases up" [prototype] |
| CHG-02 | Why | The evidence or event behind it, linked: "You said backend, so it's first" [prototype] |
| CHG-03 | What it costs or buys | Readiness by the target date before and after; credits; hours a week |
| CHG-04 | Actions | Approve, Not this, Tell me more (or Undo, if already applied) |

**Autonomy tiers.** [new] How much the Professor may do alone.

| ID | Tier | What | Behaviour |
| --- | --- | --- | --- |
| TIER-0 | 0 | Next exercise, difficulty, teaching approach | Silent |
| TIER-1 | 1 | Add a review; insert a short prerequisite card; reorder this week's steps; skip a proven step | Applied, shown, undoable |
| TIER-2 | 2 | Change weekly hours or pace; open or stash a sprint; swap an elective; move a course between semesters; change a target date | Proposed, needs approval |
| TIER-3 | 3 | Change, add or drop a goal; commit | Only the student can do it. The Professor may raise it |

**CHG-05** Every tier 1 to 3 change passes the rule checks before the student sees it. A change that would break a rule is never shown as an option.

**CHG-06** **"Not this."** When a student rejects a recommendation, the Professor asks for the reason in one tap, records it as a preference or constraint with its source, and offers the best valid alternative with the trade-off stated. This is the PS's "student overrides" case.

**Events that must cause a visible change in the MVP.**

| ID | Event | Expected change |
| --- | --- | --- |
| ADP-01 | Strong check or test-out | Skip ahead; the card's steps are removed |
| ADP-02 | Weak check, repeated misses | A prerequisite card inserted; support switches to guided |
| ADP-03 | Slow progress, many attempts, heavy hint use | Struggle protocol; smaller steps |
| ADP-04 | Steps not completed | Week re-balanced; pace change proposed |
| ADP-05 | Marks or grades entered | Cards updated; a backlog re-plans the trunk |
| ADP-06 | Fewer or more hours | Forecast updated; trim to core proposed |
| ADP-07 | Recommended course rejected | Valid swap proposed |
| ADP-08 | Goal added, changed or dropped | Journeys re-drawn; trunk re-proposed |
| ADP-09 | Interest and evidence diverge | The Fork |
| ADP-10 | Exam or deadline approaching | Sprint proposed |
| ADP-11 | Admin edits the catalogue | Affected plans re-checked; change card to each student |

**The struggle protocol.** [new] Our team's observation was that every skill has a hill where most people quit, and that getting over it with a hand held is what makes the rest enjoyable.

1. **STR-01** The hint ladder.
2. **STR-02** After a walk-through, one unseen variant alone. Passing earns strong evidence.
3. **STR-03** If the student cannot get three right in a row within ten attempts, stop. Step down to the prerequisite card, or teach it a different way.
4. **STR-04** The Professor says what happened plainly and what it is trying next.
5. **STR-05** Control returns to the student as soon as they pass alone.

### 8.6 Onboarding and diagnosis

The prototype's ten-step onboarding is the base. Four gaps to close: it offers one goal out of two, it does not collect completed courses or grades, it does not collect constraints, and nothing is saved.

**ONB-01** **Stage A: to a first plan in about three minutes.**

| ID | Step | Change from the prototype |
| --- | --- | --- |
| ONB-02 | Meet; who (name, 18+, consent) | Keep |
| ONB-03 | Programme, year, semester | Add semester |
| ONB-04 | Goals | Pick up to three, or "not sure". Mark one as leading if there is one. Four journeys offered |
| ONB-05 | Sharpen | Keep. This is the clarifying question for vague goals |
| ONB-06 | Claim | Keep. Claims show as outlines until tested |
| ONB-07 | Check | Keep the two adaptive questions with "Don't know" and confidence |
| ONB-08 | Time | Keep the session length; add hours a week |
| ONB-09 | Voice | Keep |
| ONB-10 | Reveal | "You're N skills from {goal}" with a dealt hand. With several journeys, one hand each |

**ONB-11** Everything entered is saved, with its source recorded as "you said".

**ONB-12** **Stage B: asked later, one thing at a time, only when it changes the plan.** The Professor says what the answer will buy: "To plan your semesters I need your courses and grades. Two minutes."

- **ONB-13** Courses completed and grades, checked against the catalogue.
- **ONB-14** Constraints: a credit cap, courses not to take together, a CGPA floor.
- **ONB-15** A longer answer about short-term and long-term goals, turned into facts the student confirms.
- **ONB-16** For late joiners: "tell me what you have done so far", typed or spoken, turned into claims confirmed one by one.

**ONB-17** **Diagnosis is spread out, never an exam.**
- **ONB-18** Two or three placement questions when a student first meets a card. These can prove it or skip a level.
- **ONB-19** Never more than three assessment questions in a row outside a Board session.
- **ONB-20** "Find my gaps" on the Board [prototype] runs a fuller diagnostic on demand: about ten questions, each chosen from the last answer, stopping when the picture is clear.
- **ONB-21** Target: a usable picture of a journey in 12 questions or fewer. [untested]

### 8.7 The institute calendar

The academic calendar is seed data, and it drives the product's rhythm.

| ID | Phase | Home's top slot | What Funda does |
| --- | --- | --- | --- |
| CAL-01 | Registration | Choose your courses | Proposes courses and electives by code, valid against all rules |
| CAL-02 | Teaching weeks | The next step | Steady pace |
| CAL-03 | Ten days before an exam | The sprint | Proposes a sprint for each exam course; shifts hours from journeys to the trunk; freezes streaks on exam days |
| CAL-04 | After an exam | Enter your marks | Updates cards; adapts |
| CAL-05 | Results | Enter your grades | Updates the trunk; handles a backlog |
| CAL-06 | Semester end | The checkpoint | The Fork; drafts next semester |

**CAL-07** **CGPA and skills in one budget.** The weekly hours are one budget split between the trunk and the journeys. The student sets a CGPA floor; the trunk's share is sized to protect it. Each course token carries a value tag: **feeds your goal** (go deeper here; it is worth more to you than its credits) or **degree requirement**. Electives are where one choice serves both, and Funda's elective recommendations say which cards each elective feeds.

---

<!-- /prd:12 -->
