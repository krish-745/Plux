---
stream: 1
owner: product-lead
sections: "§5"
read_when: "You work on the planner, the trial hand, checkpoints or the Fork"
depends_on: "loop, systems"
---
<!-- prd:09 -->
## 5. Explore, then converge

This is our product instinct and a core idea of Funda. No published study or product we found does it [untested]. The PS requires its hardest part regardless: when stated interest and evidence diverge, "the system must surface the gap, adjust the plan to close it, and help the student reassess the goal, rather than ignore either signal".

### 5.1 The idea

A first-year who is trying design, coding and event management at once is not confused. They are sampling. The usual tools punish this: each one assumes a single fixed goal, so the student either lies to the tool or gets a plan that is wrong within a month.

Funda treats holding several goals as the normal early state, makes each one cheap to try, collects honest evidence on all of them, and brings the student to a well-informed choice at natural moments in the institute's calendar.

### 5.2 Rules

- **EXP-01** A student may hold **up to three open journeys**.
- **EXP-02** A journey is in one of five states: **Trial, Open, Leading, Committed, Stashed**.
- **EXP-03** "Not sure" is a valid answer in onboarding. The student gets trial hands for three journeys suggested from a few taps about what they enjoy.
- **EXP-04** Nothing is ever deleted. A stashed journey keeps its cards and their history; the cards fade and can be restored. [prototype: archive, cut, restore shelf]

### 5.3 The trial hand

**EXP-05** Each new journey starts with a **trial hand**: three cards, about 60 to 90 minutes in total, chosen to feel like the real work of that path.

| Journey | Trial hand |
| --- | --- |
| Software engineer | Search trees; Databases; one timed easy set [prototype previews: Search trees, Databases, Mock rounds] |
| AI engineer | Linear algebra; Evaluating a model; fit a small model by hand on the Board |
| Product or founder | Customer interviews; Metrics; Framing a problem [prototype previews: Customer interviews, Metrics, Pitching] |
| Designer | Visual hierarchy; Colour and contrast; Wireframing (one screen of a campus app redrawn) |

**EXP-06** After a trial hand Funda has three honest signals about fit: how quickly the student proved the cards, whether they came back to that journey unprompted, and one tap from the student ("more of this", "fine", "not for me").

### 5.4 Shared cards first

**EXP-07** While a student is exploring, the plan front-loads **cards that count for more than one of their journeys**. A card shows "counts for 2 of your goals". Example: Software engineer and AI engineer share seven cards (the whole Data structures branch, Code review, Timed sets, Mock rounds). Product and Designer share three (Customer interviews, Framing a problem, Prototyping). This makes exploring nearly free where journeys overlap. It also makes the true cost visible where they do not: Designer shares nothing with Software engineer, and the Fork says so.

### 5.5 Checkpoints

A checkpoint happens:

- **EXP-08** **On the calendar:** at the end of every semester, and before elective registration.
- **EXP-09** **On a trigger:** a journey untouched for four weeks; interest and evidence pulling apart; a hard deadline inside twelve weeks with readiness forecast below the bar; or the student asks.

The Professor's line for the idle trigger, from our own discussion: *"It's been five weeks since you touched AI engineering. Do we keep it, or focus on software?"*

### 5.6 The Fork

At a checkpoint the student sees one row per journey:

| ID | Shown | Meaning |
| --- | --- | --- |
| FORK-01 | **Proof** | Readiness now, and its trend over the semester |
| FORK-02 | **Pull** | Share of free hours the student chose to spend here in the last four weeks, plus their trial taps |
| FORK-03 | **Pace** | Cards proven per hour spent. How fast this comes to them |
| FORK-04 | **Forecast** | Readiness by the target date at current hours, and if they committed |
| FORK-05 | **Cost** | Hours a week this journey needs to stay alive |
| FORK-06 | **Shared** | Cards it has in common with the others |

**FORK-07** Choices: **Commit to one**, **Lead with one and keep one on the side** (side journey capped at about a fifth of free hours), **Keep exploring** until the next checkpoint, or **Stash one**.

**FORK-08** Whatever they choose becomes a change card with its full effect, and the trunk follows: Funda proposes next semester's electives, by code, to match.

**FORK-09** When interest and evidence disagree, the same screen is the PS's required conversation. Example: *"You spend most of your free hours on design, and you prove backend cards twice as fast."* The student gets three paths: close the gap (with a forecast), shift to a neighbouring goal (keeping the cards already proven), or keep both with a split. Funda recommends one and never chooses for them.

### 5.7 Committing

**EXP-10** Committing is a deliberate act with its own moment ("Commit to this goal"), because a stated commitment changes behaviour. It is not a lock. A committed journey can be reopened at any checkpoint, and the change is versioned like any other.

### 5.8 By year

| ID | Year | Default stance |
| --- | --- | --- |
| EXP-11 | 1 | Explore. Up to three journeys, steady pace, shared cards first. |
| EXP-12 | 2 | Explore, with a stronger checkpoint before the internship season of third year. |
| EXP-13 | 3 | Converge. The Fork is shown early; sprints for internships and assessments. |
| EXP-14 | 4 | Committed. Sprint pacing; the plan is short and deadline-driven. |

**EXP-15** A student who joins in third or fourth year starts converged, with a compressed plan built from their story and transcript (section 8.6).

### 5.9 How we will test it

- The survey's key question: in which year did you decide what you want to do, and how many things had you tried by then?
- Five students each run two trial hands. Do the three fit signals agree with what they later say they prefer?
- The simulator runs an explorer through two semesters. Does the Fork recommend the journey with the higher hidden aptitude?

---

<!-- /prd:09 -->
