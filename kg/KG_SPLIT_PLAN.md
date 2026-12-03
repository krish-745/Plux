# Plan: course, topic and micro-topic (L1, L2, L3), built for the student

Written on 15 Nov 2026 by stream 5 (tech-2) as a proposal. The graph is stream 4's (tech-1). What a student sees is the product lead's call. This plan needs both of them to say yes before anyone builds it.

It builds on `KG_THREE_LEVELS.md` (counts from the curriculum PDF) and `KG_L3_AUDIT.md` (quality of a mechanical cut).

## 1. The finding that changes the plan

The team's graph already has these levels. It is stored as a tree of free depth (`experiments/kg/base/SCHEMA.md`: course → topic → … → skill). On graph `4de3343` (CSE):

| | Count |
| --- | --- |
| Courses | 129 in the programme: 61 with content (28 compulsory, including first year, and 33 DEs), 68 stubs (63 HSS and other departments' IDEs, plus IKS, the capstone, the internship and Projects I and II) |
| Top-level topics (L2 candidates) | 402 |
| Middle groups (topics under topics) | 104 |
| Leaf skills (L3) | 1,587; 58 shared by two courses |
| Leaf depth | 1,260 at depth 2 (already course → topic → leaf), 321 at depth 3, 6 at depth 4 |

I ran the L3 audit from `KG_L3_AUDIT.md` on these 1,587 leaf names. The rules flag 27 (1.7%), against 23% for the mechanical cut from the PDF. In a hand read of 80 random leaves, nearly all name one learnable, testable idea ("Schedules and conflict serialisability", "Revised simplex method", "Binary file I/O: fread and fwrite"). Two or three were soft ("What data mining is: tasks and applications").

**So the plan is not to rebuild from the PDF.** Keep the existing leaves as L3, make the top-level topic L2, and fix the parts that are the wrong size. The PDF stays as the check that the topic names match what the student sees in their syllabus.

## 2. What the student should feel at each level

| Level | The student sees it as | Size that feels right | Where it appears |
| --- | --- | --- | --- |
| L1 course | "my course this semester", as the institute names it | as the institute defines | semester plan, course card |
| L2 topic | "a chunk of the course", the unit names they hear in class | 1 to 2 teaching weeks; 3 to 8 micro-topics; 6 to 12 per 3-credit course | the week plan ("This week: Process synchronisation"), progress per course |
| L3 micro-topic | "one idea I can check off" | 20 to 60 minutes; 1 to 3 short questions prove it; a name of 2 to 7 words | inside a topic as a checklist; the target of every lesson, check and review |

Rules that follow from this:

1. **The student never sees an empty or one-item topic.** A topic with one micro-topic merges into a neighbour. A topic with no micro-topics is not shown.
2. **Progress is counted where the evidence is.** Proof and the belief update happen on L3 only. L2 progress is the share of its L3 proven ("3 of 5 ideas proven"). L1 progress is the share across its topics. Nothing is proven at L2 or L1 directly.
3. **One idea, proven once.** A micro-topic taught in two courses is one node (`ref` in the schema). Proving it in Data Structures shows as proven in Algorithms too, marked "proven in another course".
4. **Names a student recognises.** L2 uses the syllabus's own unit words, rewritten only to be readable. L3 names say the idea, not the activity: "Deadlock avoidance: banker's algorithm", not "Lab 4" or "Introduction to deadlocks".
5. **No noise nodes.** No tools (they become resources), no lab logistics, no introductions or histories of their own, no single list items ("SSID"), no fragments. `KG_L3_AUDIT.md` has the full rule.
6. **The week reads in topics, not in a wall of ideas.** A week plan groups its blocks by L2, so a student sees about 3 to 6 topics a week with the micro-topics folded inside, not 30 separate items.

## 3. Target numbers

| | Now | Target |
| --- | --- | --- |
| L1 courses with content | 61 | 61 (plus IKS if its syllabus is found) |
| L1 courses in the semester plan | 129 | 129; stubs are plannable but have no topics |
| L2 topics | 402 | about 440 |
| L3 micro-topics | 1,587 | about 1,580 to 1,650 |
| L2 per course | 6.6 | about 7 (6 to 12) |
| L3 per L2 | 3.9 | about 3.6 (3 to 8) |
| L3 per course | 26 (median 24) | about 26 (20 to 40 per 3-credit course) |

Where 440 comes from: the 27 topics with 9 or more micro-topics (314 micro-topics between them, the largest 27) split into about 3 each (+54), and the 14 one-item topics merge (−14). These are estimates; the build's own count is the real number.

These differ from my PDF-only answer (about 580 topics), for two reasons. The PDF count was a mechanical cut of 64 courses including the three CSE IDEs. And the graph's authors grouped units more coarsely than the PDF's line breaks. Of the two, the graph's grouping is closer to "1 to 2 teaching weeks".

## 4. The build, step by step

| Step | What | Owner | Check that it is done |
| --- | --- | --- | --- |
| 0 | **Decide.** Record a decision: storage stays a tree of free depth (`SCHEMA.md`); a strict three-level **view** is exported from it. L2 is the top-level topic, L3 is the leaf. Also fix the size bands in section 2 | tech-1, product lead | a decision file in `ops/decisions/` |
| 1 | **Export the view.** `build.py` writes `out/levels.json`: each course, its L2 topics in syllabus order, and each L2's L3 leaves. Middle groups (104) become sub-headings inside their L2, or a new L2 when the parent is too big (step 2) | stream 4 | a test: every leaf belongs to exactly one L2 per course; no L2 is empty |
| 2 | **Fix L2 sizes.** Split the 27 topics with 9 or more micro-topics along their own middle groups, or along the PDF's units where there are none. Merge the 14 one-item topics. Flag courses whose L2 count differs from the PDF's unit count by more than half, for a person to look at | stream 4, with a model proposing and a person approving | a build lint: 90% or more of L2 inside 3 to 8 micro-topics; none at 1 |
| 3 | **Match names to the syllabus.** For each course, line up the L2 names with the PDF's units (`kg3_count.py` already extracts them). A student should recognise every topic name from their syllabus or lectures | product lead reviews; stream 4 edits | a 5-student check (step 8): 80% or more of topic names recognised |
| 4 | **Fix L3.** The 27 flagged leaves first (12 lumps to split, 8 soft, 3 tools to resources, 2 lab, 1 generic, and "for loops", which the rule flagged by mistake). Then a hand read of 5% per course. Then near-duplicate names across courses become one node with `ref` | stream 4; audit by stream 2 | the `KG_L3_AUDIT.md` rules on CI: 0 flags; a hand sample passes at 90% or more |
| 5 | **Fix the heavy courses.** Algorithm has 94 micro-topics, Data Structure 59, Digital Logic 54, Foundations of Programming 47, Discrete Mathematics 46. Check each one for splits that are too fine, and for content another course owns (for example, recursion taught again) | stream 4 | each course inside its band, or a written reason |
| 6 | **Questions and notes on every L3.** 938 of 1,587 micro-topics have no question. 333 are in compulsory courses and 605 in electives. Write questions offline: a model proposes, a person reviews, never at run time. Compulsory courses first, at least 3 short questions per micro-topic. A micro-topic with no question is shown as "self-study, not checked" until it has one | stream 4 (questions), stream 2 (review sample) | `coverage.json`: compulsory L3 with 3 or more questions, 90% or more |
| 7 | **Prerequisites and cards.** `requires` stays on L3 (1,943 edges today). L2 order and L2 "needs" are derived from it, never written by hand. The product's cards (PRD Appendix A) are sets of L3, so a card and a course topic can share proof | stream 4 (edges), product lead (cards) | a test: no L2 cycle; every card names only real L3 |
| 8 | **Try it on students.** Show 5 students their own course as L1 → L2 → L3 and ask: do you recognise these topics, is anything missing, is any item too small or too big to be "one thing to learn"? Time two micro-topics each in a pilot | product lead | notes in `ops/insights/` |
| 9 | **Wire the engine.** Stream 5 reads `levels.json`: mastery and proof on L3, roll-ups to L2 and L1, the week grouped by L2. Re-test the proof rule per L3 sized to 1 to 3 questions. The D017 rule as ported needs 16 straight passes per leaf, which no week can give (`PROTOTYPE_FULL.md` section 17) | stream 5 | prototype tests and a full run pass on the new view |

Steps 1, 4 and 6 can start at once. Steps 2 and 3 need step 0. Step 9 needs step 1.

## 5. How we know it is better

| Measure | Bar |
| --- | --- |
| L3 hand audit, random 5% per course | 90% or more name one learnable, testable idea |
| L3 rule flags (`KG_L3_AUDIT.md` classes) | 0 |
| L2 inside 3 to 8 micro-topics | 90% or more |
| Courses inside their L3 band (20 to 40 per 3 credits) | 90% or more, the rest with a written reason |
| Compulsory L3 with 3 or more questions | 90% or more |
| Students who recognise their course's topic names | 80% or more (5 students) |
| A week plan shows | 3 to 6 topics, never more than 8 |

## 6. Decisions needed

1. **View or storage?** My pick is a three-level view over today's tree. The sharper option, flattening the storage to exactly three levels, loses the 104 middle groups and the 58 shared subtrees. It also means rewriting `build.py` and its tests. Cost: about two days for stream 4. Gain: one less concept for everyone to learn.
2. **Middle groups.** Show them as sub-headings inside a topic, or drop them from what the student sees? My pick is sub-headings, only when a topic has 6 or more micro-topics.
3. **Stub courses.** 63 HSS and IDE courses have no topics. For the CSE-only demo they stay plannable with no topics. Writing them is a separate task.
4. **Cards versus topics on screen.** Cards (goal side) and topics (course side) both roll up the same L3. Which one the week plan leads with is the product lead's call.

## 7. Risks

- **Two sources disagree.** The graph's L2 count and the PDF's unit count differ by more than a quarter in 27 of 60 matched courses, and by more than half in 12 (for example Internet of Things 6 against 21, Graph Theory 7 against 17, Deep Learning 9 against 4). The PDF side is a mechanical count, so some of the gap is the PDF's line breaks. Step 3 settles names per course; nobody should pick one source silently.
- **Questions lag.** Without step 6, most electives show "not checked", and proof stays rare. This is the biggest gap and the slowest step.
- **Size bands are guesses.** The 20 to 60 minutes and the 3 to 8 per topic are assumed, not measured. Step 8 measures them.
