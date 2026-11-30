---
stream: 1
owner: product-lead
sections: "§1 The problem, §4.6, Appendices B and C"
read_when: "You need the reasoning or history behind a choice, or are writing the pitch"
depends_on: "index"
---
<!-- prd:03 -->
### The problem

A student arrives at the institute with a branch they may not have wanted and an ambition the curriculum was not designed for. A Mechanical student wants a software job. A Computer Science student wants to start a company. A first-year wants to be a designer at an institute with almost no design courses. For four years they must make dozens of choices (electives, a minor, what to study tonight, which of three interests to drop) with almost no guidance beyond a few seniors.

What our own team and the first five interviews say happens:

- Goals are unstable. First-years try several things; many are still unsure in fourth year.
- Useful electives are discovered too late, mostly through seniors (the PS says the same).
- Self-study starts with energy and dies when exams arrive. Nobody restarts it for you.
- Free resources have no order. Students lose so much time judging sources that they retreat to whatever has a fixed list.
- A plan and a to-do list are things students want and do not keep.
- AI tools explain endlessly, give quizzes that are too easy, and know nothing about this institute's courses, rules or papers.

<!-- /prd:03 -->

<!-- prd:08 -->
### 4.6 Why a student studies here when courses exist elsewhere

This was an open question in our discussions. The answer has four parts, and the copy should say them plainly.

1. **It fits now.** A step is sized to the minutes you have and the level you are at, not to a 40-hour course.
2. **It is your institute's.** The questions are from your papers; the plan uses your electives.
3. **It is the only place learning becomes proof.** Watching a lecture elsewhere moves nothing. A check here moves the card, the readiness ring and the plan.
4. **It gets you over the first hill.** The Board teaches the core idea interactively so that the outside course goes faster. Then Funda sends you out, and takes you back in to prove it.

Funda does not compete with outside courses. The rule is: **learn anywhere, prove here.**

---

<!-- /prd:08 -->

<!-- prd:19 -->
## Appendix B: where this came from

- `docs/PS.md` and `docs/ps-checklist.md`: requirements and rubric, quoted in sections 4, 5, 8 and 12.
- The design prototype (`funda-product`, `src/base`): every item marked [prototype].
- Adobe's doubt session: grounding in seed data, algorithmic and repeatable grading, admin as an evaluation tool, "not a learning app", external resources allowed when held in the catalogue.
- Team discussions (day 1, before and after the doubt session, the MVP discussion): branches and stashing, pressure pacing, guided and free support, journeys converging, the hill where students quit, the agent-managed to-do list, the semester recap, hints and points.
- Five initial interviews: start-stop study, unstructured free resources, time lost to positions of responsibility, following seniors.
- Outside research on learning products and learning science, used for: one proof a day as the streak rule, never refusing help, reactions tied to performance, showing the student their model, and the definition of repeated failure in the struggle protocol.

<!-- /prd:19 -->

<!-- prd:20 -->
## Appendix C: reasoning behind the requirements

Moved here from the requirement files (T011 idea 2) so they keep only what must be true. Each heading names the section the reasoning belongs to; that section has a "Why: why.md" line where the text was.

### §5 Explore, then converge

This is our product instinct and a core idea of Funda. No published study or product we found does it [untested].

### §5.1 The idea

A first-year who is trying design, coding and event management at once is not confused. They are sampling. The usual tools punish this: each one assumes a single fixed goal, so the student either lies to the tool or gets a plan that is wrong within a month.

Funda treats holding several goals as the normal early state, makes each one cheap to try, collects honest evidence on all of them, and brings the student to a well-informed choice at natural moments in the institute's calendar.

### §5.7 Committing

Committing gets its own moment because a stated commitment changes behaviour.

### §8.2 Hints and points

We discussed charging for hints. The better mechanism is already in the design: a hint lowers evidence strength, which halves the points earned. The incentive is identical and help is never behind a price.

### §8.2 Paying

This settles the open question of "how much the user can pay".

### §8.3 Pace and support

We discussed many modes: learn, practice, revision, pressure, guided, free. They reduce to two dials and one derived state.

### §8.5 The struggle protocol

Our team's observation was that every skill has a hill where most people quit, and that getting over it with a hand held is what makes the rest enjoyable.

### §7.3 Live-generated lessons

This settles the question of scripted versus generated lessons.

### §7.3 Answers computed by code

A weak model can produce a dull lesson. It cannot mark a right answer wrong.

### §7.6 Admin

Adobe said it will test with the admin page: add a course, ask for a plan, see whether the course is used.

### §7.6 The time machine

The time machine is how adaptation is demonstrated without months of real use, which the PS explicitly asks for.

### §10.1 Card count

Thirty-five cards is above the PS's indicative 20 to 30. That is deliberate (four journeys in the prototype's card style) and the leads can trim it; the card list is an open question in `ops/status.md`.

<!-- /prd:20 -->
