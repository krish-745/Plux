---
type: insight
date: 2026-11-16
handle: tech-pm
feeds: [2, 4, 5, 6, 7, 1]
links: [I-503, T027, D013, D017, I-501]
---
# Meeting notes, 16 Nov: where the graph is read from, onboarding, checks and mastery

English notes from a walkthrough of prototype 1 (branch `wbs/2.4-prototype-v1`). The recording was mostly Hindi and partly unclear, so questions and proposals are kept as questions and proposals. Nothing here is a decision yet.

## 1. Where the knowledge graph is read from (first to-do)

**Finding.** Prototype 1 has two copies of the graph, and the planner uses the copied one.

| Part of the app | Reads | How |
| --- | --- | --- |
| Planner (semester plan, week, re-plans; stream 5's engine) | `experiments/kg/base/cs/cse/out/graph.json`, git-ignored, loaded into memory once at start | Python, no SQL |
| Screens and grading (questions, keys, course names, notes) | Postgres `kg_*` tables, filled at start from `kg/cs/seed/kg.seed.gz` (in git) | Plain SQL |
| Professor, "explain a topic" | Postgres | The one recursive SQL query (`kg_read.skill_courses`) plus plain SQL |

Both copies come from stream 4's `kg/` folder, but from different builds, and nothing checks that they match. This one fact causes two No rows in I-503: a fresh clone crashes (A2, `graph.json` is not in git) and Adminer edits never reach the plan (A13).

**Wanted:** read the graph live from Postgres, not from a copy, and work out what indexing that needs. The recursive SQL today only walks `part_of` up and down; prerequisites are followed with a loop of one-step queries.

**Options.** The quick fix is to commit `graph.json`. The sharper one is that the planner loads its graph from Postgres at start (one copy, fixes A2 and A13, no drift), at the cost of a change in stream 5's code. Owners: 5 (tech-2) with 7 and 4.

## 2. How a plan is built (agreed understanding)

The goal links straight to leaf skills (`needs` edges, weighted). The gap is those skills minus what is proven, plus missing prerequisites (`requires`). The CP-SAT solver picks courses per semester: a course is worth more the more gap skills it teaches, weighted by the goal, and it must obey the institute's rules (core courses, credit cap, prerequisites earlier, CBCS and elective slots, CGPA). An independent checker re-checks every plan. The week then orders this semester's leaf skills, prerequisites first. Onboarding data such as the semester is an input.

Rubric note: this belongs under personalisation. Personalisation, adaptation and mastery are 15% each (PS section 7).

## 3. Onboarding: what does "I've done a little DSA" mean?

- A sentence like that can't say which topics or subtopics are known. "A little sorting" could mean bubble and quick sort well but not topological sort, or every sort in theory but none in code.
- Today, a claim is spread evenly over a whole card (0.25, 0.55 or 0.85 for beginner, intermediate or advanced), never proves anything, and a chat claim isn't recorded at all. The adaptive diagnostic in `engine/diagnose.py` is not wired into the prototype.
- Onboarding must not become a five-minute interrogation. Use grades and other evidence first: a student with a good grade shouldn't be asked about everything.
- **Proposal from the meeting:** L3 has too many topics to test them all. Sample questions from different L2 topics instead. If the student gets 2 or 3 in a row right, assume more is known and raise confidence, then ask fewer questions (for example 4 instead of 8).
- **Open:** that is an assumption. How many questions, what weights, what thresholds, and where the point of diminishing returns is (14 of 14 right says little more than 5 of 5) still need working out, with a reason behind the number.
- Asked-for write-up format: (1) what the prototype does now, (2) what should be done and the plan, in plain English.

## 4. Checks, ability and mastery

- **What the bars mean** (checked in code after the meeting): "Checks taken" counts every graded answer on the topic, not check sessions. "Different ones right" counts distinct questions answered right. Proof needs all of: 3 or more answers, 2 or more different ones right, the last answer not wrong, and ability at least 0.85 (`kt_engine.py`, D017).
- **The problem seen on screen:** binary, octal, hexadecimal and base conversion showed 3 of 3 checks and 2 of 2 right, but ability only 0.54 against 0.85. Each answer moves ability a small step, so a correct student needs several rounds. How does a student ever reach 0.8 to 0.85? Goal progress showed 0.7 elsewhere, and 0.75 was also mentioned, so the thresholds don't read as one scheme.
- A strong-week simulation left **no topic mastered**. Some topics have no questions at all, so they can never be mastered.
- **Proposal:** mastery should have levels, not one bar. Keep a difficulty or mastery index and ask harder questions each time. There can't be enough questions prepared in advance in the graph, so generate them **at runtime**, tagged with that difficulty. Method open.

## 5. Bugs and behaviour seen in the walkthrough (screenshots taken)

1. A change card said **"No trigger"** while the plan moved to a new version (v3, then v4).
2. The same week showed topics both **added and taken off**: binary, octal, hexadecimal and base conversion, and also AI subfields and applications.
3. Arrays of pointers showed under "You said so" with nothing checked. Another topic sat at 0.55 with no questions on file, so it can't be mastered.
4. The frontend doesn't work properly in places even where the engine runs.
5. Asking the same thing three times gave the same content with only the English words changed. Generated questions should differ in substance, not only in wording.
6. Maths needs proper rendering: a LaTeX renderer in the frontend.

## 6. How we work with Claude

Don't accept decisions the model made on its own that nobody can explain later. First form our own approach, then ask the model to reason about it, then review what was actually built against it.

## Priorities

1. Settle the graph's read path: live from Postgres, or justify the copy; define indexing (streams 5, 7, 4).
2. Define onboarding checks: how sampled answers, prior grades, confidence, ability and thresholds work together (stream 5, product lead for the question budget).
3. Investigate: version change with no trigger, topics added and removed together, mastery unreachable in simulation, repeated questions (streams 5 and 6).
4. Frontend behaviour and equation rendering (stream 1).

Near-term focus: make personalisation, adaptation and mastery work well before the end-semester break, with more research and a clearer pipeline.

## Open questions

- What is the live graph read path, and what indexing does it need?
- How many sampled questions are enough, and what is the reason for that number?
- Which thresholds govern goal progress and mastery, and how can a student reach them in a reasonable time?
- Why did the plan change with no trigger, and why were the same topics added and removed?
- How should runtime-generated questions vary in content and difficulty?
- How do we check that model-made decisions and frontend behaviour match the intended design?
