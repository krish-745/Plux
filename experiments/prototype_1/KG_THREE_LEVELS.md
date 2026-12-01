# Splitting the CSE curriculum into three levels: course, topic, micro-topic

Counted on 15 Nov 2026 from the CSE B.Tech. curriculum PDF (97 pages, 64 course syllabi). This is a proposal and a count for stream 4 (graph), written by stream 5. It is not the graph. The counting script is `kg3_count.py` in this folder.

## The three levels

| Level | What it is | Who sees it | Where it comes from in the PDF |
| --- | --- | --- | --- |
| 1. Course | One course | the student, in the semester plan | a syllabus page (title, code, L-T-P-C) |
| 2. Topic | A unit of the course, named in the syllabus | the student, in the plan and in progress views | a headed unit ("Unit II", "Differential Calculus (12 Lectures)"), a numbered item ("3. Structured Query Language"), or a line of the outline |
| 3. Micro-topic | One concept inside a topic: the thing a question tests and the belief is updated on | the engine only | the items in a topic's list, cut on commas and semicolons |

The existing graph holds course and leaf topic only (129 courses, 1,587 leaves in the CSE graph). The leaf here is the micro-topic; level 2 is the new grouping on top.

## The rule used for the count

1. Take the "Course Outline" (or "Course Content") field. Drop the lab note ("Practical component...").
2. **Topics.** If the outline has two or more headed units, each heading and the text under it is one topic. Otherwise, if it has numbered items, each is a topic. Otherwise each line is a topic, except that a long line ending in a comma or colon is a wrapped line and joins the next one.
3. **Micro-topics.** Inside a topic, drop the short label before the first colon or dash (it names the topic), then cut on commas, semicolons and full stops. A topic with no cut counts as one micro-topic.
4. Two counts: **low** cuts only outside brackets; **high** also cuts inside brackets (so "Classification: (kNN, Bayes classifier, decision tree)" counts three, not one).

Example: Foundations of Programming has 12 topics (one per outline line: Pointers, Structures, String, Dynamic memory allocation, File handling, ...) and 15 micro-topics, because a few lines list two or three ideas each.

## Final numbers

These are raw counts. `KG_L3_AUDIT.md` checks the L3 nodes by hand and rule: about 1,100 are usable as cut, and a cleaned set should be about 1,600.

| Group | Courses | Topics | Micro-topics (low) | Micro-topics (high) |
| --- | --- | --- | --- | --- |
| First year (common) | 11 | 103 | 394 | 400 |
| CSE compulsory, semesters 3 to 6 | 17 | 141 | 390 | 415 |
| Department electives (DE-I to DE-VI) | 33 | 309 | 896 | 969 |
| IDEs offered by CSE | 3 | 25 | 94 | 98 |
| **Total** | **64** | **578** | **1,774** | **1,882** |

Averages: about 9 topics per course and about 3 micro-topics per topic (28 to 29 per course). One student's own plan sees only the courses they take: the 28 first-year and compulsory courses are 244 topics and 784 to 815 micro-topics. Electives add about 9 topics and 27 to 29 micro-topics each.

## What is not in these numbers

- **No syllabus page in the PDF:** Indian Knowledge System (listed in semester 2), the capstone, the summer internship, Project I and II, and the HSS electives. Every IDE from another department is also absent, because the PDF only lists the three CSE offers.
- **Thin syllabi.** Artificial Intelligence Concepts has a one-line outline (2 topics, 5 micro-topics). Deep Learning's page lists only prerequisites (4 and 4), so its real content is missing. These two undercount.
- **The PDF's own mistakes.** Course codes are shifted against titles in some pages, so I keyed on titles. Graph Machine Learning's field was split by a line break; the script handles it.

## How far to trust the count

- Topics are the more reliable number: most outlines have visible unit headings. I would plan for 550 to 600.
- Micro-topics are a mechanical cut. A comma is not always a concept boundary ("Process control block, State transition" is two; "Types of graphs (simple, multigraphs, ...)" is one topic with many members), and a bare heading such as "Unit I: Role of algorithms in computing and elementary data structures" counts as one micro-topic when it hides several. Expect the real figure to land within about 15% of 1,800 once a person or a model rewrites the lists into concept names.
- The count says nothing about questions. 932 of the current 1,587 leaves have no question, and a cut of the same size will have the same gap until the question bank exists.

## Decisions this needs from the owners

1. **Is the micro-topic the current leaf?** If yes, the 1,587 leaves in the graph and the roughly 1,800 here describe the same level, and stream 4 only has to add level 2 (about 580 nodes) and link each leaf to one topic.
2. **Who writes the micro-topics.** A model proposes, a person reviews, offline, never at run time (the pipeline's own rule). The count above is only the target size.
3. **Does adaptation run on the micro-topic and the progress view on the topic?** The pipeline does this today if the leaf is the micro-topic; a topic's progress would be derived (for example, the share of its micro-topics proven).
4. **Big topics.** 36 of the 578 topics have 8 or more micro-topics in the high count (17 have 10 or more, the largest 28). A topic that big is usually a whole unit that was not split. Split those 36 by hand before building, rather than capping them. 160 topics (28%) have a single micro-topic, so the topic and its micro-topic are the same node; decide whether those stay as one node.
