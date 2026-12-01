---
part: 03e
title: Data first, from the screen to the agent
owner: product-lead
read_when: "You build or review anything that shows, retrieves, reasons over or is tested against the knowledge graph: cards, the plan, Plux's lines, retrieval, tools, memory, question generation or evals"
depends_on: "03-experience.md (MOD, EXM, NAV); 04-system.md (KG, QB, AGT); 04b-board-tools-and-todos.md; llm_v2/; research/02_knowledge_graph.md; research/07_data_first.md"
---

# 3e. Data first, from the screen to the agent

Decided by the product lead, 2026-11-21: "it should all be data first", for every programme, and in the tech (retrieval, the agent, tools, memory, evals) as much as on screen. Method and measurements are in `research/07_data_first.md`.

**The rule (DAT-00).** Every place (Today, Plan, Board, Arena, Notebook, You) has at least one moment that only our graph could produce. **The test:** if a general chatbot could say it without our data, it isn't data-first yet. "Recursion matters for interviews" fails. "Recursion feeds {n} of your cards, and our papers asked it {k} times" passes. On the system side, the same rule reads: **the graph answers first, and the model words the answer.**

## 1. What we hold, per programme

*Computed* on `wbs/4.1-knowledge-graphs` at `cb07478`. "Tagged" means a question is tagged to a skill. Gradable counts (with an answer key) are in `research/02` §2. Every `requires`, `tests` and `needs` edge is still `proposed`.

| Programme | Skills | `requires` edges (cross-course) | Tagged questions (multi-skill) | Skills with no tagged question | Skills in 2+ courses | Goal links |
| --- | --- | --- | --- | --- | --- | --- |
| CSE | 1,583 | 1,950 (614) | 3,922 (1,323) | 917 (57%) | 132 | SDE, AI |
| AI&DS | 1,512 | 1,817 (533) | 4,015 (1,346) | 816 (53%) | 110 | SDE, AI |
| ME | 1,431 | 1,105 (330) | 3,545 (1,116) | 854 (59%) | 96 | None of its own; SDE and AI through the shared skills |
| Econ | 1,503 | 1,224 (323) | 3,338 (1,173) | 980 (65%) | 145 | None |
| Founder | 69 | | 0 | 69 (100%) | | Founder |
| Designer | 71 | | 0 | 71 (100%) | | Designer |

What each programme leans on most (direct `requires` edges into a skill):
- **CSE and AI&DS:** graph terminology (22 and 19 skills lean on it), expectation and variance, hash functions, conditional probability.
- **ME:** dry friction, the flexure formula, equations of equilibrium (211 tagged questions).
- **Econ:** Nash equilibrium (11), expectation and variance, maximum likelihood, the Solow model.

**What differs by programme.** ME's and Econ's department questions have no answer key yet (`research/02` §2.1), so their tagged counts overstate what can prove. That makes DAT-02 matter most there. ME and Econ have no goal graph of their own, so DAT-06 prices their courses in what they open later and what the papers ask. An ME student who picks SDE or AI is priced in that goal's skills. Founder and Designer have no questions at all, so their cards run on DAT-02 and DAT-10 until rubric tasks exist (`research/02` KG-15).

## 2. On screen

| ID | Moment | What the student sees (code fills every slot) | Data | Where |
| --- | --- | --- | --- | --- |
| **DAT-01** | A card says what it opens | Label "Opens {n} cards". Today and Plan put unproven cards that open the most goal weight first. Plux: "{skill} opens {n} of your cards. Start here?" | Direct `requires` edges into the skill, times the goal's `needs` weight (for ME and Econ with no goal, the count of later-semester skills) | Card, Today, Plan |
| **DAT-02** | Honest cards where we can't test | Evidence line "No test for this yet. Teach it back in two lines?", which runs the DLY-07 teach-back. A read-only Founder or Designer card: "Read only: no test yet". A passed teach-back moves it to In progress, never Proven. **Readiness** counts only testable cards; untested ones show beside it as "{n} read, not tested", so a goal can't reach 100% by reading | Gradable questions per practice unit; MOD-06's "not checkable yet" with a next move | Card, Plan, You |
| **DAT-03** | A miss walks back to its cause | After two misses: "Two misses on {skill}. It leans on {prereq}, still In progress. Fix that first?" One tap runs one recall and one question on the prerequisite, then returns | Direct `requires` edges read backwards, against the student's proof words. Never names a Proven prerequisite | Board, deck |
| **DAT-04** | One answer, several skills | Label "One question, {n} skills". After a right answer: "One answer, {n} skills moved." Each skill gets its share, never a full point | `tests` weights (already sum to 1). Evidence is logged per skill at its weight; proof stays per practice unit (KG-01) | Board, deck |
| **DAT-05** | Show its neighbours | Button "Show its neighbours" opens a two-step map: what feeds this skill and what leans on it, each with its proof word. Plux: "{before} skills feed this one and {after} lean on it. Want the map?" | Direct `requires` edges, two steps each way, never the whole graph | Card, Plan |
| **DAT-06** | Courses and electives priced in data | A Plan course row: "Teaches {n} skills your {goal} goal needs". At an elective slot: "For {goal}, {course_a} teaches {a} skills you need and {course_b} teaches {b}. Pick one?" With no goal (ME, Econ course journeys), the price is what the course opens later and its past-paper marks | `needs` weights (counted at 0.7 or more, so a 0.2 rating never tips a choice), `kg_programme_slots`, `ref`-shared skills | Plan |
| **DAT-07** | Students grow the bank | In Notebook, "Share as practice" on a question the student wrote. It goes through QB-02's gates and the admin review queue. If it passes: "Your question passed review. Others practise on it now. Write another?" | Opt-in per question, carries no name, never counts as its author's proof (NB rule) | Notebook |
| **DAT-08** | Past-paper marks order an exam sprint | In exam mode (EXM-02), inside a topic, the skill worth the most marks comes first; the card shows EXM-01's count | Marks-based `part_of` weights (already computed by `build.py --load`) | Today, Plan in exam mode |
| **DAT-09** | One proof, several courses | On a skill shared by courses: "Counts in {n} of your courses" | `ref` and `same_as` | Card |
| **DAT-10** | Outside practice as a plan step | For a unit with too few questions: "Do {n} problems from {set}, then tell me how it went." The claim comes back as weak evidence that never proves; the next in-app question confirms it | 980 `practice` resources and 579 timed videos in `kg/cs/ext`, tagged to skills | Plan, Today |

## 3. In the system

The graph answers first; the model only words the answer. None of these adds a main-lane tool (the ceiling stays twelve, AGT-02). **How each is built:** DSY-01 and DSY-05 in `04d` §2 and §5; DSY-02, DSY-03 and DSY-04 in `04c` §4, §3 and §6; DSY-06 in `04e` §4 and §10; DSY-07 in `04f` §3; DSY-08 and DSY-09 in `06` §6.9 and `04e` §6; DSY-10 is the `graph` parameter every `kb` call already takes (T030).

| ID | Area | Requirement | Why it's data-first |
| --- | --- | --- | --- |
| **DSY-01** | Retrieval | **Graph-first retrieval, on what stream 4 built.** T030 already resolves a query to nodes first (`find_nodes`, `resolve`, then `passages`, with RRF k = 30 over the D020 rows, I-405). Add three things. Material through the `kg_skill_material` view, so `same_as` groups count as one. A rerank that prefers nodes on the student's frontier (DSY-02). And a logged fallback whenever no node resolves | The answer is citable to a node, cheap and repeatable. A skill with no material becomes a known gap (DAT-02), not a vague answer |
| **DSY-02** | Context | **The student's frontier in the student block** (LLM_v2 §7 block 2, inside its 1,500 tokens): at most 10 skill ids with their proof words. These are the card in focus, its In progress and Shaky prerequisites, and the top two from DAT-01. About 150 tokens | Plux talks about where the student stands in the graph, not in general |
| **DSY-03** | Tools | **Graph in, graph out.** `explain_path(card, direction)` takes `forward` (why it's here, as today) or `back` (DAT-03's walk-back). `show_cards` accepts a neighbourhood (DAT-05). `search_notes` returns skill ids with each snippet | Two jobs, no new tool |
| **DSY-04** | Validators | **No graph, no claim.** Every number, prerequisite, course or past-paper fact in a Plux line must come from a tool result or a code-filled slot in this turn. A validator checks each named skill or course id exists, and that a claimed link (`requires`, `needs`, past-paper count) is in the graph. The same pattern as `04b` L10 | Stops the model inventing structure |
| **DSY-05** | Memory | **Memories carry skill ids:** a new `skills` field on a memory (LLM_v2 §8), filled by code from the turn's resolved nodes. Compaction segments already keep card ids in `topics` (§6). Recall also matches the frontier's neighbours, so a note about heaps comes back when the student is on Dijkstra | Recall follows the graph, not only the words |
| **DSY-06** | Engine | **Evidence and order from the data.** Evidence spreads by `tests` weight (DAT-04). The plan's value score (`04b` §3) gains an opens term (DAT-01). Exam mode orders by marks weight (DAT-08) | The same numbers drive the screen and the engine |
| **DSY-07** | Question bank | **Generate where the graph says it hurts.** QB-01 item families are aimed at the empty-skill list, ordered by direct dependents times goal weight, per programme. Each distractor is tagged with the prerequisite misconception it signals, so a wrong option can trigger DAT-03 without a second miss | The bank grows where it opens the most, and wrong answers become diagnoses |
| **DSY-08** | Evals | **Evals made from the graph.** A regression set from `covers` edges (query: a skill name or alias; gold: the notes that cover it), hundreds of cases for free, for hybrid search only; it can't judge graph-first retrieval, which reads the same edges. Graph-first is judged on student-worded queries (I-405's 42, grown by stream 2). Metamorphic plan tests from checked `requires` edges (a dependent is never scheduled before its prerequisite). A walk-back eval: a simulated student weak on a prerequisite gets that prerequisite named | Our eval cases come from our data, so they grow with it |
| **DSY-09** | Data health | **Use audits the graph.** Student flags (KG-12 in `research/02`), questions everyone gets right or wrong (QB-06), and edge doubt all go to the admin review queue. Edge doubt means a `requires` edge where students proven on the prerequisite do no better on the dependent than those who aren't | Every week of use makes the graph more trustworthy |
| **DSY-10** | Programmes | **One code path for every programme.** The programme is a parameter: CSE, AI&DS, ME and Econ share all of the above. A programme with no goal graph (ME, Econ) uses the course and exam journey, with marks weights and what each course opens later | ME and Econ get the same product, not a thinner copy |

## 4. Gates (nothing above reaches a student before its gate passes)

- **G-EDGE.** Stream 4 spot-checks 50 random direct `requires` edges per programme. The bar is 45 sensible. It gates DAT-01, DAT-03, DAT-05 and DSY-08's plan tests. An eyeball check of 15 CSE edges found 13 sensible [untested beyond that]. Below the bar, those wait, and DAT-02, DAT-04, DAT-06 and DAT-08 go ahead.
- **G-TAG.** The EXM-01 tag spot check (18 of 20) also covers multi-skill `tests` weights for DAT-04. One check pays for both.
- **Direct edges only on screen.** Counts taken over the whole chain inflate badly. Epsilon-delta would "open" 247 CSE skills, and one chain runs Dijkstra back through freeing memory.
- **Plux hedges structure.** For a prerequisite, Plux says "the syllabus links these", never "you must", until the edge is person-checked.

## 5. Copy

Every string in §2 passes `scripts/copy-lint.py` (15 strings, 0 errors). None has been scored blind yet; it goes into the next copy-voice round.
