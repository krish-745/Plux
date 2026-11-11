# Funda: product definition

**Version** 0.2, 2026-11-11. **Owner** product lead. **Targets** the full Adobe problem statement (`docs/PS.md`); submission 2026-12-06.

This is the first written definition of what we are building. It sets the north star, the core loop, the three students we build for, every surface and system, and how the work splits into wings. It says what the product must do. How to build it belongs to each wing's owner.

Markers used throughout:

- **[prototype]** already exists in the design prototype (`funda-product`, `src/base`).
- **[new]** defined here for the first time.
- **[untested]** a claim or number nobody has checked yet. Each one says how we would check it.

Internal document. Anything copied from here into a judge-facing deliverable needs the humanizer pass and `scripts/anonymity-check.sh`. Say "the institute", never its name. Course codes here are illustrative.

---

## 1. The product in one page

### The problem

A student arrives at the institute with a branch they may not have wanted and an ambition the curriculum was not designed for. A Mechanical student wants a software job. A Computer Science student wants to start a company. A first-year wants to be a designer at an institute with almost no design courses. For four years they must make dozens of choices (electives, a minor, what to study tonight, which of three interests to drop) with almost no guidance beyond a few seniors.

What our own team and the first five interviews say happens:

- Goals are unstable. First-years try several things; many are still unsure in fourth year.
- Useful electives are discovered too late, mostly through seniors (the PS says the same).
- Self-study starts with energy and dies when exams arrive. Nobody restarts it for you.
- Free resources have no order. Students lose so much time judging sources that they retreat to whatever has a fixed list.
- A plan and a to-do list are things students want and do not keep.
- AI tools explain endlessly, give quizzes that are too easy, and know nothing about this institute's courses, rules or papers.

### What Funda is

Funda is a buddy that knows two things a general chatbot does not: **your institute** (its courses, rules, calendar and past papers) and **what you have actually proven you can do**. It keeps one living plan between those two, and changes that plan when the evidence changes.

### The thesis: proof is the currency

Everything in Funda runs on one currency, **proof**. The plan is built from what you have proven. Study sessions exist to produce proof. The plan adapts when proof arrives or fails to. Readiness for a goal is the weighted sum of proof. Points are earned only by proof.

The prototype already states it: *"Proven means shown, not clicked."* The PS states the same distinction: "the student completed the course" versus "the student demonstrated the required level of proficiency".

### What Funda is not

- **Not a content library.** Adobe said in the doubt session that this is not a course app. Funda teaches enough to get you over the first hill of a skill, then points you to the best outside source and checks you when you return.
- **Not a civil-services app, a coding-practice site or a degree-audit tool.** It is the layer that ties a student's degree, skills and goal together inside one institute.
- **Not a chatbot with a sidebar.** Conversation is available everywhere, but the plan, the cards and the board are the product.

### North star

> Every student always knows the one next thing to do toward the life they want, and can prove they are getting there.

**North-star measure:** readiness gained per student per week on their open journeys (section 13). [untested]

---

## 2. Principles

1. **Proof over claims.** Nothing counts as known until it is shown. Claims, ticks and completed courses are recorded, labelled weak, and invited to become proof.
2. **The institute is the ground.** Every course, rule, resource, place or person Funda recommends exists in the knowledge base and is named by its code or title. When the knowledge base does not cover something, Funda says so and gives the partial route it does have.
3. **The agent proposes, code checks, the student decides.** The Professor can change the plan, but every change passes the rule checks first and anything significant waits for the student's yes.
4. **Explore first, converge on evidence.** Holding several goals early is normal and supported. Funda's job is to make exploring cheap and converging well-informed, never to force a choice.
5. **One next step.** Home never shows a list of ten things. It shows the best step for the time the student has right now.
6. **Help is free.** Hints, walk-throughs and full answers are never locked or priced. Using them lowers the strength of the evidence, and that is the only cost.
7. **Show the model.** The student can see everything Funda believes about them, where each belief came from, and can correct or delete it.
8. **No guilt.** No shaming copy, no manufactured urgency, no punishment for a missed day. Motivation comes from visible progress on something the student chose.

---

## 3. Vocabulary

These words mean one thing each. The brain had no glossary for them before this document.

| Word | Meaning |
| --- | --- |
| **Goal** | What the student wants after graduating, in their words. May be vague at first. |
| **Journey** | The path to one goal. A student may hold up to three journeys while exploring. [prototype: two journeys exist, "SDE-ready" and "Founder-ready"] |
| **Branch** | A named group of cards inside a journey with its own reason, for example "Data structures: round one of almost every interview". Can be archived, cut and restored. [prototype] |
| **Trunk** | The degree itself: semesters, courses, credits and institute rules. Shared by all journeys. Always checked by code. |
| **Sprint** | A short branch with a deadline: a mid-sem, an online assessment, an interview. Opened when needed, stashed when done. [new] |
| **Skill card** | One provable skill. The unit of everything. [prototype] |
| **The bar** | The plain statement on a card of what proves it, for example "70% on a timed medium set". [prototype] |
| **Deeper card** | An optional stretch card beyond what the goal needs, bought with points. [prototype] |
| **Course token** | A course on the trunk. Not collectible. Shows credits, semester and which cards it feeds. |
| **Step** | One doable piece of the plan, sized in minutes. Either a board session or outside work. |
| **Check** | Any moment the student is assessed. Produces evidence. |
| **Evidence** | One recorded fact about what the student did, with a source and a strength (strong, medium, weak). |
| **Proof state** | Where a card stands: Not started, You said so, Practising, Proven, Review due. [prototype] |
| **Readiness** | Weighted share of a journey's cards that are proven. [prototype] |
| **Change** | One versioned edit to the plan, with its reason, cost and who decided. |
| **Checkpoint** | A scheduled or triggered moment where the student reviews their journeys and may converge. [new] |
| **The Fork** | The screen shown at a checkpoint that lays out each journey's evidence side by side. [new] |
| **The Professor** | The agent and its avatar. One voice everywhere. [prototype] |
| **The Board** | The live teaching surface where the Professor teaches a card and the student is checked. [prototype] |
| **The desk** | Home. Where the Professor's work for the student is waiting. [new framing] |
| **Wing** | One workstream with one owner (section 9). |

---

## 4. The core loop

The PS names six stages: Assess, Personalise, Learn, Practise, Adapt, Demonstrate Mastery. For the student we compress them into four verbs:

> **Plan → Do → Prove → Adapt**

The loop turns at three speeds. All three must work for the MVP, because each one feeds the next.

| Gear | Turns every | Student's question | What comes out |
| --- | --- | --- | --- |
| **Session** | 5 to 30 minutes | "What do I do right now?" | Evidence on one card |
| **Week** | 7 days | "Am I on track, and what changed?" | A handful of plan changes |
| **Semester** | about 16 weeks | "Is this still the right goal, and what do I register for?" | A journey decision and next semester's trunk |

### 4.1 The session gear

| Stage | What the student does | What Funda does | Hands to the next stage |
| --- | --- | --- | --- |
| **Plan** | Opens Home, says how long they have (5, 10 or 30 minutes) [prototype] | Picks the single best step for that time and says why in one line | One step with a card attached |
| **Do** | Works the step on the Board, or does outside work and comes back | Teaches on the Board, or names the exact outside resource and section | An attempt |
| **Prove** | Answers a check, or says the idea back in their own words | Grades it, records evidence with a strength, says plainly what the evidence was | Evidence |
| **Adapt** | Sees the card change | Moves the proof state, awards points, schedules a review, picks the next step | The next Plan |

**The reward of the session is the card moving.** "You said so" becomes "Practising" or "Proven", the readiness ring moves, and the Professor names the evidence: *"Right on the first try, with no hints. Strong evidence."* [prototype copy]

**The activation moment** is the first session: within ten minutes of signing up, a card the student claimed either becomes proven or honestly drops to practising. The student should think "it found what I don't actually know". Target: first proof inside 10 minutes of sign-up. [untested; measure in the first five hallway tests]

### 4.2 The week gear

| Stage | What happens |
| --- | --- |
| **Plan** | A weekly budget of hours is split between the trunk and each open journey. The week's steps fit inside it. |
| **Do** | Sessions, outside steps, classes. |
| **Prove** | The week's evidence accumulates: checks passed and failed, hints used, time taken, steps skipped, reviews held or missed. |
| **Adapt** | On the first open of a new week the Professor shows a short reckoning: what was planned, what was proven, and the changes it made or proposes. |

The weekly reckoning is the main place adaptation becomes visible. It is three lines and up to three changes, never a report.

### 4.3 The semester gear

| Stage | What happens |
| --- | --- |
| **Plan** | Before registration, Funda proposes next semester's courses and electives by code, valid against every rule, and shows what each choice does for each journey. |
| **Do** | The semester, with sprints opening around the institute's exam calendar. |
| **Prove** | Mid-sem and end-sem marks and final grades are entered and become strong evidence. Milestones are attempted. |
| **Adapt** | At the checkpoint the student sees the Fork and may commit, keep exploring or stash a journey. The trunk for the following semester follows from that choice. |

### 4.4 Where the loop breaks today, and what closes each gap

This table is the heart of the document. Each row is a place where the loop would leak, and the feature that seals it.

| # | Gap | What closes it | Status |
| --- | --- | --- | --- |
| 1 | **A plan nobody opens.** A semester plan is a document; students do not act on documents. | Home resolves the whole plan to one step sized to the time available. | [prototype] step picker; [new] selection rule |
| 2 | **Work done outside is invisible.** Lectures, videos, practice sites and club work leave no trace. | Outside steps with a two-minute return check; entering marks and grades; certificates as evidence. | [new] |
| 3 | **Checks nobody trusts.** AI quizzes are too easy and feel arbitrary. | Checks drawn from the institute's own past papers where possible, a visible bar on every card, grading by code. | [new] |
| 4 | **Evidence that changes nothing.** A failed quiz that leaves the plan untouched teaches the student that the plan is decoration. | Every piece of evidence can trigger a change, and every change appears as a change card with its reason and cost. | [prototype] one change row; [new] full system |
| 5 | **Adaptation that feels like punishment.** Extra remedial work reads as failure. | Remediation is framed by what it buys ("this 10-minute card makes the next three faster") and the struggle protocol hands control back quickly. | [new] |
| 6 | **No reason to come back tomorrow.** | Cards that fade when a review is due, a streak that needs one proof a day, exam countdowns, and changes waiting on the desk. | [prototype] fading, streak; [new] rules |
| 7 | **The goal itself is unstable.** A plan built on one fixed goal is wrong for most first and second years. | Journeys, trial hands, shared cards first, checkpoints and the Fork (section 5). | [new] |
| 8 | **Nothing here that a general chatbot lacks.** | The institute appears at every stage (section 4.5). | [new] |
| 9 | **Grades versus skills.** Students trade CGPA against their goal blindly. | One weekly hour budget across trunk and journeys, a CGPA floor the student sets, and course value tags that show which courses feed the goal. | [new] |
| 10 | **Some goals cannot be proven by quizzes.** Placement readiness needs projects and interviews. | The last branch of every journey holds milestone cards "tested for real": timed sets, a build, mock rounds. | [prototype] cards exist; [new] how they are proven |
| 11 | **The student has to repeat themselves.** | "What I know about you" memory, visible and editable; conversation that returns to the plan after a side question. | [prototype] memory list, `/btw`; [new] rules |
| 12 | **The plan can only be edited by clicking.** | The Professor can change the plan from conversation, inside the autonomy tiers (section 8.5). | [new] |

### 4.5 Where the institute appears in each stage

| Stage | Institute grounding |
| --- | --- |
| Plan | Courses, electives and minors by code; credit limits, prerequisites, semester offerings, eligibility cut-offs; the academic calendar |
| Do | The institute's own notes and slides as cited sources; labs, clubs, the incubation cell and faculty as outside steps |
| Prove | Past papers as checks, labelled with their year; marks and grades as strong evidence |
| Adapt | Exam dates open sprints; a catalogue edit by an admin re-checks every affected plan; a backlog re-plans the trunk |

### 4.6 Why a student studies here when courses exist elsewhere

This was an open question in our discussions. The answer has four parts, and the copy should say them plainly.

1. **It fits now.** A step is sized to the minutes you have and the level you are at, not to a 40-hour course.
2. **It is your institute's.** The questions are from your papers; the plan uses your electives.
3. **It is the only place learning becomes proof.** Watching a lecture elsewhere moves nothing. A check here moves the card, the readiness ring and the plan.
4. **It gets you over the first hill.** The Board teaches the core idea interactively so that the outside course goes faster. Then Funda sends you out, and takes you back in to prove it.

Funda does not compete with outside courses. The rule is: **learn anywhere, prove here.**

---

## 5. Explore, then converge

This is our product instinct and a core idea of Funda. No published study or product we found does it [untested]. The PS requires its hardest part regardless: when stated interest and evidence diverge, "the system must surface the gap, adjust the plan to close it, and help the student reassess the goal, rather than ignore either signal".

### 5.1 The idea

A first-year who is trying design, coding and event management at once is not confused. They are sampling. The usual tools punish this: each one assumes a single fixed goal, so the student either lies to the tool or gets a plan that is wrong within a month.

Funda treats holding several goals as the normal early state, makes each one cheap to try, collects honest evidence on all of them, and brings the student to a well-informed choice at natural moments in the institute's calendar.

### 5.2 Rules

- A student may hold **up to three open journeys**.
- A journey is in one of five states: **Trial, Open, Leading, Committed, Stashed**.
- "Not sure" is a valid answer in onboarding. The student gets trial hands for three journeys suggested from a few taps about what they enjoy.
- Nothing is ever deleted. A stashed journey keeps its cards and their history; the cards fade and can be restored. [prototype: archive, cut, restore shelf]

### 5.3 The trial hand

Each new journey starts with a **trial hand**: three cards, about 60 to 90 minutes in total, chosen to feel like the real work of that path.

| Journey | Trial hand |
| --- | --- |
| Software engineer | Search trees; Databases; one timed easy set [prototype previews: Search trees, Databases, Mock rounds] |
| AI engineer | Linear algebra; Evaluating a model; fit a small model by hand on the Board |
| Product or founder | Customer interviews; Metrics; Framing a problem [prototype previews: Customer interviews, Metrics, Pitching] |
| Designer | Visual hierarchy; Colour and contrast; Wireframing (one screen of a campus app redrawn) |

After a trial hand Funda has three honest signals about fit: how quickly the student proved the cards, whether they came back to that journey unprompted, and one tap from the student ("more of this", "fine", "not for me").

### 5.4 Shared cards first

While a student is exploring, the plan front-loads **cards that count for more than one of their journeys**. A card shows "counts for 2 of your goals". Example: Software engineer and AI engineer share seven cards (the whole Data structures branch, Code review, Timed sets, Mock rounds). Product and Designer share three (Customer interviews, Framing a problem, Prototyping). This makes exploring nearly free where journeys overlap. It also makes the true cost visible where they do not: Designer shares nothing with Software engineer, and the Fork says so.

### 5.5 Checkpoints

A checkpoint happens:

- **On the calendar:** at the end of every semester, and before elective registration.
- **On a trigger:** a journey untouched for four weeks; interest and evidence pulling apart; a hard deadline inside twelve weeks with readiness forecast below the bar; or the student asks.

The Professor's line for the idle trigger, from our own discussion: *"It's been five weeks since you touched AI engineering. Do we keep it, or focus on software?"*

### 5.6 The Fork

At a checkpoint the student sees one row per journey:

| Shown | Meaning |
| --- | --- |
| **Proof** | Readiness now, and its trend over the semester |
| **Pull** | Share of free hours the student chose to spend here in the last four weeks, plus their trial taps |
| **Pace** | Cards proven per hour spent. How fast this comes to them |
| **Forecast** | Readiness by the target date at current hours, and if they committed |
| **Cost** | Hours a week this journey needs to stay alive |
| **Shared** | Cards it has in common with the others |

Choices: **Commit to one**, **Lead with one and keep one on the side** (side journey capped at about a fifth of free hours), **Keep exploring** until the next checkpoint, or **Stash one**.

Whatever they choose becomes a change card with its full effect, and the trunk follows: Funda proposes next semester's electives, by code, to match.

When interest and evidence disagree, the same screen is the PS's required conversation. Example: *"You spend most of your free hours on design, and you prove backend cards twice as fast."* The student gets three paths: close the gap (with a forecast), shift to a neighbouring goal (keeping the cards already proven), or keep both with a split. Funda recommends one and never chooses for them.

### 5.7 Committing

Committing is a deliberate act with its own moment ("Commit to this goal"), because a stated commitment changes behaviour. It is not a lock. A committed journey can be reopened at any checkpoint, and the change is versioned like any other.

### 5.8 By year

| Year | Default stance |
| --- | --- |
| 1 | Explore. Up to three journeys, steady pace, shared cards first. |
| 2 | Explore, with a stronger checkpoint before the internship season of third year. |
| 3 | Converge. The Fork is shown early; sprints for internships and assessments. |
| 4 | Committed. Sprint pacing; the plan is short and deadline-driven. |

A student who joins in third or fourth year starts converged, with a compressed plan built from their story and transcript (section 8.6).

### 5.9 How we will test it

- The survey's key question: in which year did you decide what you want to do, and how many things had you tried by then?
- Five students each run two trial hands. Do the three fit signals agree with what they later say they prefer?
- The simulator runs an explorer through two semesters. Does the Fork recommend the journey with the higher hidden aptitude?

---

## 6. Three students

We build for three specific students. They differ in programme, year, goal, how settled the goal is, and what goes wrong. Together they cover the PS's "two or three dissimilar goals", two of its four Appendix A personas (the switch to software, and the startup) plus a design goal from our own discussions, and beginner, intermediate and advanced proficiency.

Names are invented. The 60 synthetic profiles (section 10) are variations and edge cases around these three.

### 6.1 Riya, the switcher

| | |
| --- | --- |
| **Programme, year** | B.Tech Mechanical, Year 2, Semester 3 |
| **CGPA** | 7.4 |
| **Journeys** | Software engineer (leading), AI engineer (exploring) |
| **Free time** | 8 hours a week; best in 20-minute blocks after class |
| **Has done** | Introductory Programming (B), Maths I and II, first-year core |
| **Starts at** | Beginner. Claims Arrays and Recursion; tests show Arrays only |
| **Constraints** | 2 open-elective slots left; 6 credits of headroom next semester; a computing minor needs a CGPA she is just short of |

**Why she is hard.** Her programme teaches no computing fundamentals, so everything must come through open electives, an online-credit course and her own hours. She is one tenth of a point from minor eligibility. Sources for fundamentals are scattered and she loses time judging them, so she drifts back to coding practice because it has a list.

**What she needs from each stage.**
- **Plan:** an ordered route (programming, data structures, databases, operating systems) that fits two elective slots and the credit cap, with the minor shown honestly as "not possible yet, here is the best valid alternative, and here is the CGPA that would unlock it".
- **Do:** guided Board sessions for fundamentals she has never seen; a single named source per card for the rest.
- **Prove:** past-paper checks from the computing department's papers, even though she is not in that department.
- **Adapt:** a weak check on Recursion inserts a prerequisite card; she rejects a recommended elective and gets a valid swap; an online assessment opens a ten-day sprint that is stashed afterwards; at the Year 2 checkpoint the Fork shows that her two journeys share seven cards.

**Her bar.** 70% on a timed medium set, one deployed project, two mock rounds cleared on the rubric. [prototype bars]

**Great looks like.** In her words to a junior: "It told me which two electives to take and why, a year before my seniors would have."

### 6.2 Kabir, the builder

| | |
| --- | --- |
| **Programme, year** | B.Tech Computer Science, Year 3, Semester 5 |
| **CGPA** | 8.1 |
| **Journey** | Founder-ready (committed). Short-term: an associate product role at placements. Long-term: his own venture |
| **Free time** | 8 hours a week on paper; two positions of responsibility cut it to 4 in practice |
| **Has done** | Core computing courses through Semester 4; a design-thinking elective |
| **Starts at** | Advanced on technical cards, beginner on Customers and Business |
| **Constraints** | Meetings that land without warning; wants to keep CGPA above 8 |

**Why he is hard.** He joins late, so Funda knows nothing of his first two years. Much of what he must learn sits outside the institute's catalogue, and much of his proof is outside the product (talking to real users, the incubation cell). His time collapses mid-semester.

**What he needs from each stage.**
- **Plan:** a story-based intake ("tell me what you have done so far") turned into claims he confirms one by one; a transcript that lets him test out of technical cards in minutes; a plan that weights outside resources more heavily, all from the knowledge base.
- **Do:** mostly free support. Outside steps such as "run five customer interviews by Friday" and "visit the incubation cell", which the PS says sit outside what the buddy tracks.
- **Prove:** return checks on outside work; rubric-graded write-ups; a build milestone ("ten real users is the bar"). [prototype bar]
- **Adapt:** his hours halve, the forecast drops, and the Professor proposes cutting to core cards and stashing a deeper card, with the readiness cost stated.

**His bar.** Two write-ups at 8 of 10 on the rubric, a first version with ten real users, one pitch scored on the rubric, two mock investor rounds. [prototype bars]

**Great looks like.** "When my week blew up it re-planned around my meetings and told me exactly what I was giving up."

### 6.3 Meher, the explorer

| | |
| --- | --- |
| **Programme, year** | B.Tech Computer Science, Year 1, Semester 2 |
| **CGPA** | 8.4 after one semester |
| **Journeys** | Designer (her stated pull), Software engineer (because everyone around her is), Product (curious) |
| **Free time** | 6 hours a week, irregular |
| **Has done** | First-semester common courses; posters and stage design for the institute fest through the design club |
| **Starts at** | Intermediate on programming, untested everywhere else |
| **Constraints** | First open-elective slot arrives next semester; the institute offers very few design courses |

**Why she is hard.** She has three goals and no assessed evidence on any. Her main stated goal lies mostly outside the catalogue: the institute has a design-thinking elective and a design club, and little else, so Funda can only give a partial route and must say so. Her design work so far is real but unassessed (club work, which Funda cannot see). Like several students we interviewed, she starts with energy and stops when exams come. Her stated interest and her evidence will disagree.

**What she needs from each stage.**
- **Plan:** three trial hands; shared cards first (three Designer cards also count for Product); the design-thinking elective recommended for next semester by code; a plain statement of which Designer cards no institute course teaches, and where each one can be learned instead.
- **Do:** short steps that survive an irregular week; guided Board sessions on the Seeing cards; outside steps pointing to open design guides and public tool tutorials held as links, and to the design club's real work for the fest.
- **Prove:** Board checks where code computes the answer (contrast ratio, spacing, target size, reading order); return checks that turn club work into evidence; a case study scored on a rubric.
- **Adapt:** she spends most of her free hours on Designer cards while proving Software cards twice as fast, which opens the Fork. She chooses to lead with one and keep one on the side. A semester later she changes her mind, and the change is one more version.

**Her bar.** Every Seeing card proven; one case study at 8 of 10 on the rubric; two design critique rounds cleared. [new; untested]

**Great looks like.** "It never told me to pick one. It showed me what I was actually doing and let me decide."

---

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

## 9. Wings

Six wings, one owner each. Owners are set in `team.yaml`.

### 9.1 What every wing shares

Wings can go deep independently because they meet at three shared records and nowhere else.

| Record | Holds |
| --- | --- |
| **Evidence** | Who; which card; what kind of check; the result; help used; time taken; strength; source; when; which item |
| **Change** | What moved; what triggered it; which rule or reasoning; readiness and dates before and after; tier; status; who decided |
| **Fact** | Something known about the student; its source; its strength; when it was true |

A wing may add fields. No wing may change the plan or a card's state except through these.

Each wing's brief uses the brain's four ambition levels: **Floor** (the MVP), **Contender**, **Winner**, **Beyond**.

### 9.2 Data and knowledge

**Mission.** Be the ground everything else stands on. Rubric: Data and Knowledge Base, 15%.

**Owns.** Courses, modules and rules; journeys, cards and their bars; the question bank; resources; places and people; the calendar; where every record came from.

| Level | Bar |
| --- | --- |
| Floor | The breadth numbers in section 10. Every record has a source and a date. Every card has at least one course or resource and at least eight questions. Seed data loads from plain files. Anonymised |
| Contender | Past papers tagged to cards with their year. Each course mapped to the cards it feeds. The calendar. A data-quality note generated from checks, not written by hand |
| Winner | An admin edit shows its impact before saving. Outside resources point to the exact section to read |
| Beyond | Lecture segments by timestamp for one journey. Senior and alumni paths, consented or clearly labelled as invented. Faculty research areas |

**Open questions.** The card list in Appendix A needs ratifying. Design sources need a licence check: openly licensed design guides can be bundled; public tool documentation and tutorials stay as links with our own summaries until cleared. Placement-cell interview material is not collected.

### 9.3 Personalisation

**Mission.** Make the first plan, and every explanation, unmistakably about this student. Rubric: Personalisation, 15%.

**Owns.** The student's facts and their strengths; onboarding and intake; the first plan; "why this" explanations; value tags.

| Level | Bar |
| --- | --- |
| Floor | Every fact has a source and a strength. The first plan passes every rule, cites codes, skips proven cards and fits the weekly hours |
| Contender | Later questions are asked only when they change the plan. Preferences shape support, step length and voice |
| Winner | Two students with the same goal and different evidence get visibly different plans, and each difference can be explained in one sentence. Late-joiner story intake |
| Beyond | The teaching approach itself adapts per student |

### 9.4 Adaptation

**Mission.** Make evidence change the plan, visibly and fairly. Rubric: Adaptation, 15%.

**Owns.** Events and the changes they cause; the tiers; sprints; the struggle protocol; the forecast; checkpoints and the Fork; the next-step rule.

| Level | Bar |
| --- | --- |
| Floor | Each of the PS's six signals and each event in section 8.5 produces a versioned change with its reason. "Not possible" always comes with the best valid option |
| Contender | Sprints opened from the calendar, with skipped steps restored afterwards. The struggle protocol. Admin edits re-plan |
| Winner | The Fork with a forecast. Changes disturb as little of the plan as possible. A multi-semester run in the time machine |
| Beyond | Funda learns each student's pace. The Professor does work between sessions and leaves it on the desk |

### 9.5 Mastery

**Mission.** Decide, reliably, whether a skill has been acquired. Rubric: Mastery Evaluation, 15%.

**Owns.** The bar on every card; checks and how they are graded; evidence strength; proof states; reviews; milestones; placement and test-out.

| Level | Bar |
| --- | --- |
| Floor | Every card has a bar and eight or more questions with variants. Closed questions are graded by code. Placement in 12 questions or fewer. No card proven without assessed evidence |
| Contender | Reviews scheduled and fading shown. Open answers graded on a checklist with agreement measured. Test-out |
| Winner | A build milestone with a viva on the student's own work. Timed sets. A reliability report: the same answer gets the same grade ten times out of ten |
| Beyond | Spoken mock interviews. Question difficulty learned from use |

### 9.6 Experience

**Mission.** Make the loop felt. Rubric: User Experience and Design, 15%, and most of Product Thinking, 15%. **Owner:** product lead.

**Owns.** Home, Plan, Board, You; the Professor's character and copy; cards; points and streaks; the demo.

| Level | Bar |
| --- | --- |
| Floor | The full journey for three students, with real data, end to end. Change cards. Proof on every card |
| Contender | Live-generated lessons on 12 cards. Professor reactions tied to evidence. The Fork |
| Winner | A lesson feels like one continuous conversation. Replies in the dock use components. Home follows the semester |
| Beyond | Pack opening; the semester recap; the daily question; voice |

### 9.7 Agent and engineering

**Mission.** Give the Professor a reliable mind, and make the product run anywhere. Rubric: Engineering, 10%, and the conversation half of User Experience. **Owner:** tech lead.

**Owns.** Conversation and memory; turning talk into plan changes; guardrails; the model gateway; admin; the time machine; deployment.

| Level | Bar |
| --- | --- |
| Floor | Everything in PS section 6: one command to start, no network except the model provider, seed files, reset, admin, a database viewer. Multi-turn conversation that returns from side questions. Memory across sessions |
| Contender | Plan changes from conversation, checked before shown. Clarifying questions. Off-topic and injection handled. The same input gives the same plan |
| Winner | The time machine. A student view showing evidence and plan history. Latency and token numbers reported |
| Beyond | Scheduled agent runs. An evaluation page inside admin |

---

## 10. Scope

### 10.1 Breadth and depth

Breadth is what exists for every item. Depth is where we go all the way.

| Thing | PS target | MVP breadth | MVP depth |
| --- | --- | --- | --- |
| Programmes | 1 to 2 | B.Tech Computer Science and B.Tech Mechanical | Both |
| Journeys | 2 to 3 dissimilar goals | 4: Software engineer, AI engineer, Product or founder, Designer | Software engineer and Product (already in the prototype) |
| Courses | 20 to 40 | About 36: core courses of both programmes through Semester 6, plus 10 or more electives (open, design, management, minor) that the journeys use | 4 courses (2 per programme) with module-level past-paper checks for exam sprints |
| Modules | 100 to 300 | 120 or more, from syllabus units | Tagged past papers for the 4 sprint courses |
| Skill cards | 20 to 30 | About 35 (Appendix A), each with a bar | 12 cards taught live on the Board |
| Deeper cards | none | One per journey | The rest later |
| Questions | 100 or more | 280 or more: 8 per card, with variants | Past-paper provenance on the technical cards |
| Rules | credit limits, eligibility, prerequisites, online credit | 8 or more, each traced to its source | All enforced by code |
| Resources | institute and open | 3 or more per card, institute first | Exact sections for the 12 deep cards |
| Places and people | not asked | 15 or more: labs, clubs, the incubation cell, the library, the placement cell | none |
| Synthetic students | 50 to 100 or more | 60, plus the 3 in section 6 | Edge cases below |
| Board components | none | 8 | Each with a computed answer |

Thirty-five cards is above the PS's indicative 20 to 30. That is deliberate (four journeys in the prototype's card style) and the leads can trim it; see section 15.

**The 12 deep cards.** Recursion, Search trees, Scheduling, Databases; Linear algebra, Evaluating a model; Framing a problem, Metrics, Prioritising, Unit economics; Visual hierarchy, Colour and contrast. [proposed]

**Edge cases the 60 students must include** (from PS section 4): backlogs; changing goals; interest that conflicts with evidence; students close to an eligibility cut-off. Ours to add: almost no free time; a late joiner; no elective slots left; a goal that cannot be reached by its date; a student who tests out of everything; a student who only ever claims.

### 10.2 The MVP

> **Three students, one loop, one simulated semester.**

The MVP is done when all three gears of the loop turn for Riya, Kabir and Meher on real seed data.

**In the MVP.**
- Onboarding to a first valid plan, with up to three journeys.
- Home as the desk, with one next step and change cards.
- Plan with journeys, the degree view and history.
- The Board, live-generated on 12 cards, with free support on the rest.
- Skill cards with proof states, bars, reviews and test-out.
- Outside steps with return checks.
- Points, streaks and one deeper card per journey.
- Sprints for exams and deadlines.
- Checkpoints and the Fork.
- You, with sources, observations and contest.
- The Professor in the dock: explanations, side questions, plan changes from conversation.
- Admin with impact preview, the time machine and reset.

**Build order.** Each slice is one gear, and each ends in something that can be shown. [proposed dates, for the leads to set]

| Slice | Proves | Rough date |
| --- | --- | --- |
| 1. One card, proven | The session gear: Home to Board to evidence to a moved card, on real questions | 17 Nov |
| 2. One week, adapted | The week gear: events cause change cards; the plan is valid | 23 Nov |
| 3. One semester, converged | The semester gear: sprints, grades, the Fork, electives by code | 29 Nov |
| 4. Three students, one admin | All three students; admin edit re-plans; the time machine; the demo | 4 Dec |

### 10.3 Later

Nothing here is cut. Each item is sequenced after the MVP, with what brings it in.

| Item | Where it lives | Comes in when |
| --- | --- | --- |
| Pack-opening animation for cards | Reveal, deeper cards | The product lead adds it |
| Cheat sheets | The end of a sprint, built from the student's weak spots and past papers | Sprints work |
| Daily question | One past-paper question a day, the same for everyone on campus | There are real users |
| Discussion | Threads under the daily question and under past papers | There are real users |
| Semester recap | The shareable form of the checkpoint | The Fork works |
| Friend streaks | A streak shared with one friend, no interaction needed | There are real users |
| Certificates for points | Outside evidence at medium strength | Evidence import exists |
| Importing a coding-practice profile | Onboarding stage B, as claims to test out of | Intake works |
| Lecture segments by timestamp | Outside steps that point to exact minutes | Tried on one journey first |
| Senior and alumni paths | Shown at the Fork, low strength, labelled by origin | We have consented or clearly invented data |
| Higher-studies journey | A fifth journey | Faculty research data exists |
| Civil services journey | A sixth journey; the PS's own worked example | Humanities elective data and licence-cleared sources exist |
| Interactive lessons built from design-tool documentation | Board lessons that teach a tool from its public docs | The documentation's licence allows it |
| Voice in and out | The dock and the Board | It can run within the network rule |
| Spoken mock interviews | Milestone cards | Voice works |
| Peer statistics | The Fork | Enough users, with care about herding |

### 10.4 Not doing

- A computer-controlling tutor for desktop software. It cannot run in an offline web app.
- Live web search at run time. The PS forbids it.
- Selling anything.
- Leaderboards that rank students against each other.
- Naming conditions, personality types or diagnoses.
- Passing invented data off as real. Synthetic profiles and paths are labelled as synthetic. Traceability is scored, and Adobe asked us to work with integrity.

---

## 11. The demo

A 3 to 5 minute video, and the same path live.

| Beat | Shows | Rubric line |
| --- | --- | --- |
| 1. Riya signs up, claims two skills, is checked, sees "You're N skills from SDE-ready" | Onboarding, short adaptive diagnosis, evidence by strength | Mastery, Personalisation |
| 2. Her plan: two electives and an online-credit course by code; the minor shown as not possible yet with the best valid option | Valid plan, real codes, "not possible" | Personalisation, Adaptation |
| 3. Ten minutes on the Board: a live lesson on Search trees, a miss, a walk-through, a variant passed alone. The card moves | Learning, practice, feedback, mastery | UX, Mastery |
| 4. Time machine, three weeks on: a weak Recursion check. A change card inserts a prerequisite and says why | Adaptation with reasons | Adaptation |
| 5. She rejects an elective. One tap for the reason, a valid swap, the trade-off stated | Student override | Adaptation |
| 6. Admin moves a course to another semester. "This affects 12 plans." Riya's desk shows the change | Admin, re-processing | Data, Engineering |
| 7. Kabir's hours halve. The forecast drops; the Professor proposes trimming to core | A different student, a different plan | Personalisation |
| 8. Meher's checkpoint. The Fork: three journeys, proof against pull. She leads with one | Explore then converge; interest against evidence | Adaptation, Product Thinking |
| 9. "Why did my plan change?" in the dock, mid-lesson, then back to the lesson | Memory, side question, explanation | UX |

---

## 12. Rubric coverage

| Dimension | Weight | What in Funda serves it | Wing |
| --- | --- | --- | --- |
| Data and Knowledge Base | 15% | Sourced, dated records; rules as data; cards mapped to courses; data-quality note; admin impact preview | Data and knowledge |
| Personalisation | 15% | Facts with strength; first plan valid against all constraints and sized to weekly hours and the calendar; codes cited; test-out so nothing known is reassigned | Personalisation |
| Adaptation | 15% | Change cards with reasons and costs; the events table; "Not this"; "not possible" with the best valid option; the Fork; multi-semester runs in the time machine | Adaptation |
| Mastery Evaluation | 15% | A bar on every card; proof states; placement in 12 questions or fewer; answers computed by code; reviews; milestones | Mastery |
| User Experience and Design | 15% | One next step; the Board; the desk; You; conversation that remembers, handles side questions, returns to the plan and asks when a goal is vague | Experience, Agent |
| Product Thinking | 15% | A named problem, three explicit students, the loop, explore then converge, the measures in section 13 | Product lead |
| Engineering | 10% | Experience requirements below; the proposes-checks-decides split; safe handling of off-topic and injected text | Agent and engineering |

**Experience requirements for engineering.** These are what the student must feel; the tech lead owns how.

- Home appears with a next step without waiting on a model.
- A lesson's first chapter starts within about three seconds, with named steps shown while it loads. [prototype: named loading steps]
- A plan proposal arrives within about ten seconds, with progress shown.
- A model timeout or rate limit never shows an error. The student gets the stock scene or a plain "I'll have that in a moment".
- The same student state always gives the same plan.

The PS's "small asks" are tracked line by line in `docs/ps-checklist.md`.

---

## 13. Measures

All targets are [untested] until we have runs or real students.

**North star.** Readiness gained per student per week, on open journeys.

| Measure | Target | How we check |
| --- | --- | --- |
| Time from sign-up to first proof | Under 10 minutes | Hallway tests with 5 students |
| Plans valid against every rule | 100% | All 60 synthetic students, every run |
| Recommendations that exist in the knowledge base | 100% | Same |
| Mastered content reassigned | 0 | Same |
| Same input, same plan | 100% | Re-runs |
| Questions to a usable diagnosis | 12 or fewer | Simulated students with known ability |
| Same answer, same grade | 10 of 10 | Re-grading |
| Events in section 8.5 that produce a change with a reason | 11 of 11 | Time machine script |
| Changes approved without "Not this" | Report it; no target yet | Hallway tests |
| Students following their plan for 4 or more weeks | Report it (PS example metric) | Needs real users |
| Student-rated usefulness of recommendations | Report it (PS example metric) | Hallway tests, survey |

**Guardrails.** Share of next steps the student chose over the suggested one (autonomy); share of sessions ending in a check (it should not become a reading app); flags per hundred lessons.

We do not use streak length or time in app as a success measure.

---

## 14. Risks

"It is demo day and it failed. Why?"

| Risk | Cheapest protection |
| --- | --- |
| A judge adds a course in admin and the plan ignores it | Make this a scripted demo beat from slice 2 onward, tested on every build |
| A live lesson is poor or slow in front of the panel | Stock scenes for all 12 deep cards; component answers computed by code |
| The Board absorbs the whole team | Depth is capped at 12 cards. Slices 1 to 3 need one card type working, not twelve |
| Non-technical cards (Product, Designer) cannot be graded as firmly as technical ones | Use computed checks wherever a rule exists (contrast, spacing, target size); lean on keyed questions and milestones elsewhere; be open that rubric-graded evidence is medium strength |
| Design content sits mostly outside the institute's catalogue | Openly licensed design guides already in the data plan; links with our own summaries for the rest; the partial route, stated honestly, is what Adobe asked for |
| A design journey reads as flattering a panel that builds design tools | It is one of four journeys on the same loop, and the demo leads with the student's problem, never the tools |
| Explore then converge has no outside evidence | Section 5.9; the Fork is required by the PS regardless |
| Points and streaks read as unserious to the panel | Points come only from proof; lead with readiness, not points |
| Thirty-five cards is too much question-writing | Trim list in section 15 |
| Anonymity slips in a screenshot or seed file | Run the anonymity script on every shipped artefact; check images by eye |

---

## 15. Open decisions

For the product lead and tech lead. Each has a default this document assumes.

| # | Decision | Default assumed here | Cost of the other choice |
| --- | --- | --- | --- |
| 1 | The third goal family | **Decided 2026-11-11 by the product lead: Design and UX.** | Given up: the PS's own civil-services worked example, and Appendix A coverage is two of four. Civil services is sequenced in Later |
| 2 | Card list (Appendix A) | 37 listed, about 35 after two cuts | Dropping Working in a design tool, Networks, Picking a segment, Getting users and Statistics leaves 32, close to the PS's indicative 20 to 30, at the price of thinner journeys |
| 3 | AI engineer as its own journey | Yes, sharing 7 cards with Software engineer | Folding it into Software engineer removes the cheapest explore-then-converge demo |
| 4 | Which 12 cards go deep on the Board | The list in section 10.1 | None; a choice for the product lead |
| 5 | Medium evidence earns half points | Yes | The prototype pays 10 either way |
| 6 | Mock rounds in the MVP | Text-based, rubric-scored | Leaving them out weakens the PS's placement-readiness example |
| 7 | Cut-offs for strong and medium grades | To be set from the institute's grading scale | none |
| 8 | Build-order dates | Section 10.2 | none |
| 9 | Wing owners | Not set | Nobody can start |

---

## Appendix A: journeys and cards

Software engineer and Product are exactly as in the prototype. AI engineer and Designer are new and follow the same shape. Weights: C core, S support, X stretch.

### Software engineer ("SDE-ready") [prototype]

| Branch and reason | Cards |
| --- | --- |
| **Data structures**: round one of almost every interview | Arrays (C), Recursion (C), Search trees (C), Graphs (C). Deeper: Balancing |
| **Systems**: asked as theory in most tests | Scheduling (C), Databases (C), Networks (S). Deeper: Distributed basics |
| **Building**: the thing you talk about in the room | Code review (S), A deployed project (C). Deeper: System design |
| **Interviews**: where the rest gets tested for real | Timed sets (C, "70% on a timed medium set"), Mock rounds (C, "two cleared on the rubric") |

### AI engineer ("AI-engineer-ready") [new]

| Branch and reason | Cards |
| --- | --- |
| **Data structures**: shared with Software engineer | Arrays (C), Recursion (C), Search trees (S), Graphs (S) |
| **Maths for models**: what every model is made of | Linear algebra (C), Probability (C), Statistics (S) |
| **Models**: what you will be asked to explain | Regression and classification (C), Evaluating a model (C). Deeper: Neural networks |
| **Building**: the thing you talk about in the room | Code review (S), A trained model, end to end (C, "one model with a written error analysis") |
| **Interviews**: where the rest gets tested for real | Timed sets (C), Mock rounds (C) |

### Product or founder ("Founder-ready") [prototype]

| Branch and reason | Cards |
| --- | --- |
| **Customers**: everything else depends on this | Framing a problem (C), Customer interviews (C), Picking a segment (S). Deeper: Jobs to be done |
| **Product**: deciding what to build, and what not to | Metrics (C), Prioritising (S), Prototyping (C). Deeper: Pricing tests |
| **Business**: whether it can pay for itself | Unit economics (C), Getting users (S), Pitching (C, "one pitch scored on the rubric"). Deeper: Term sheets |
| **Launch**: where the rest gets tested for real | A first version (C, "ten real users"), Mock investor round (C, "two cleared on the rubric") |

### Designer ("Portfolio-ready") [new]

| Branch and reason | Cards |
| --- | --- |
| **Seeing**: what makes a screen easy before anyone explains why | Visual hierarchy (C), Layout and spacing (C), Colour and contrast (C). Deeper: Typography |
| **People**: design starts with who it is for | Customer interviews (C, shared with Product), Framing a problem (S, shared with Product), Laws of UX (C), Usability testing (S). Deeper: Accessibility |
| **Making**: the craft a portfolio shows | Wireframing (C), Prototyping (C, shared with Product), Working in a design tool (S). Deeper: Design systems |
| **Portfolio**: where the rest gets tested for real | A case study (C, "one case study at 8 of 10 on the rubric"), Design critique round (C, "two cleared on the rubric") |

This journey leans least on the trunk and most on outside steps. The institute's part is the design-thinking elective, the design club and real work for the fest; the rest comes from openly licensed design guides and linked tool tutorials. The Seeing cards suit the Board well, because their answers can be measured: contrast ratio, spacing consistency, target size, reading order. "Laws of UX" covers the named principles (target size and distance, number of choices, familiarity, grouping). "Working in a design tool" is a free-support card: Funda points to the public tutorial for the exact task and checks the result on return.

**Unique cards:** Software engineer 11; AI engineer adds 6; Product 11; Designer adds 9 (three of its twelve are shared with Product). 37 before trimming; the scope table rounds to 35 assuming two cuts.

## Appendix B: where this came from

- `docs/PS.md` and `docs/ps-checklist.md`: requirements and rubric, quoted in sections 4, 5, 8 and 12.
- The design prototype (`funda-product`, `src/base`): every item marked [prototype].
- Adobe's doubt session: grounding in seed data, algorithmic and repeatable grading, admin as an evaluation tool, "not a learning app", external resources allowed when held in the catalogue.
- Team discussions (day 1, before and after the doubt session, the MVP discussion): branches and stashing, pressure pacing, guided and free support, journeys converging, the hill where students quit, the agent-managed to-do list, the semester recap, hints and points.
- Five initial interviews: start-stop study, unstructured free resources, time lost to positions of responsibility, following seniors.
- Outside research on learning products and learning science, used for: one proof a day as the streak rule, never refusing help, reactions tied to performance, showing the student their model, and the definition of repeated failure in the struggle protocol.
