---
stream: 1
owner: product-lead
sections: "§4.1–4.5"
read_when: "You build or test anything in the session, week or semester gear"
depends_on: "index, systems"
---
<!-- prd:07 -->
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

<!-- /prd:07 -->
