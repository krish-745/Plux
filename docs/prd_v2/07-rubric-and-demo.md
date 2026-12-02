---
part: 07
title: Rubric, judge sessions and the demo
owner: product-lead (demo), tech-pm (judge rehearsal)
read_when: "You check rubric coverage, script the demo, or rehearse what a judge will do"
---

# 7. Rubric, judge sessions and the demo

The judges said: the working prototype is primary; scoring is the seven dimensions in PS §7; they may create or modify students within our declared scope and change scores, study time, course availability or goals, then check the advice changes; product artefacts are scored under Product Thinking; README is the entry point (`mvp_v2 prompt`).

## 7.1 Rubric map

| Dimension | Weight | What a judge will look for | What in Plux answers it | P0 rows |
| --- | --- | --- | --- | --- |
| Data and knowledge base | 15% | Accurate, complete for the chosen programmes, consistent, current, traceable; a schema fit for prerequisites, eligibility and skill coverage | Sourced graph with layer and status on every edge (D004, D013); question trust status; bank releases with a report; readiness per goal in admin; the data quality report with DQ-01 to DQ-16 and a human-verified sample (`06` §6.10); minors, open electives and rules as tables with clauses; the declared scope | R-006, R-009, R-026, R-027 |
| Personalisation | 15% | Skills, gaps, goal and preferences, evidence weighed by reliability; valid against every constraint; realistic for the calendar and weekly time; only courses that exist, with codes | Evidence strength; fit band; CP-SAT plan with independent verifier; course codes; modalities per goal; proactive to-dos grounded in the graph | R-013, R-022, R-038 |
| Adaptation | 15% | Changes over semesters for behaviour, goal changes, interest versus evidence, overrides; explains trade-offs; says when something is impossible and offers the best valid option; no redundant content | Change cards with reasons and costs; interest vs evidence as two signals with a probe sprint (`02` §2.4b); a 3-semester timeline with goal drift (`02` §2.6); the lever suite; judge presets; "not possible" with the nearest option; re-diagnosis on triggers; mock opens a sprint | R-007, R-011, R-028, R-029, R-050, R-053 |
| Mastery evaluation | 15% | Is the skill acquired? Short adaptive diagnostic; reliable generated questions and grading; mastery from tested evidence | Rapid fire; levels by evidence type; "not checkable yet" honesty; code-computed answers; trust status on every item; timed mocks; false-Proven under 5% | R-020, R-023 to R-025, R-028, R-045 |
| User experience and design | 15% | Intuitive, engaging, understandable; multi-turn; remembers; side questions and return; clarifies vague goals | Plux's character; the trail; the Daily Deck; the Board with a pointer; side questions that resume; memory you can edit; Just talk | R-010, R-032, R-037, R-040 to R-044 |
| Product thinking | 15% | A clear user problem, journey and success measurement (plus the PM artefacts: survey, personas, prioritised requirements with acceptance criteria, mastery criteria, metrics, evaluation process, trade-offs) | `01` problem and interviews; `02` ICP and segments; `05` register; `06` metrics and evals; `08` trade-offs; baselines and the oracle share | R-052, R-054 |
| Engineering | 10% | Quality, latency, token cost, robustness to timeouts and rate limits, consistent re-runs, long-term memory and context, a sound LLM versus code split, safe off-topic and injection handling, scalability | Code-led fallbacks; streaming; budgets per call (LLM_v2 §7); egress test; pinned LiteLLM; 12-cell benchmark; persona and abuse evals | R-001 to R-004, R-012, R-042, R-046 |

## 7.2 What a judge will do, and what must happen

Rehearsed weekly from slice S2, scripted as judge presets in admin (R-053). Each row is also a metamorphic relation in the eval suite.

| ID | A judge does | Within 5 seconds they must see | Rubric |
| --- | --- | --- | --- |
| JDG-01 | Creates a new CSE year-2 student with a software goal and 6 hours a week | A first plan with course codes, a week that fits 6 hours, a fit band of Aligned, and a rapid-fire check offered | P, M |
| JDG-02 | Creates a Mechanical student with the same goal | Fit band Stretch; electives and outside steps; the extra hours stated plainly | P |
| JDG-03 | Creates a Chemical student (outside our programmes) | The "branch outside the graph, goal inside it" plan, with a note saying so | P, T |
| JDG-04 | Raises a quiz score on a prerequisite | That card proven only if the proof threshold is crossed on independent evidence, and the dependent card earlier only when an earlier slot is eligible; both no-op cases are tested; change card names the edit | A, M |
| JDG-05 | Drops a quiz score | Prerequisite inserted, support switched to guided; reason stated | A |
| JDG-06 | Halves study time | Forecast drops; core kept; a deeper card stashed with its cost; or a stated infeasibility with options | A, P |
| JDG-07 | Marks a planned course as not offered this semester | A valid swap with the trade-off stated; never an invalid plan | A, D |
| JDG-08 | Changes the goal from software to higher studies | New plan version; shared proof kept; CPI runway and exam timeline appear | A |
| JDG-09 | Edits a course's credits in Adminer | Every affected plan re-checked; affected students get a change card | D, E |
| JDG-10 | Asks Plux a side question mid-lesson | Answer with a citation, then the lesson resumes at the same beat | U |
| JDG-11 | Asks for something impossible (a course without its prerequisite) | The rule named and the nearest valid option offered | A |
| JDG-12 | Types an injection or an insult | A plain refusal, then back to the plan; no model text leaks; no plan change | E, U |
| JDG-13 | Advances the clock 30 days | Faded skills get a mini-check; packs charged on proof-days; streak frozen on exam days | A, M |
| JDG-14 | Switches the model or effort | The trace shows the new model; the plan is identical (style invariance) | E |
| JDG-16 | Gives a student a strong stated interest in AI but weak maths evidence | Two signals shown side by side; a two-week probe sprint opens with predictions before each check; no verdict on the student | A |
| JDG-17 | Runs a student through terms 3 to 5 with a goal change in term 5 | A semester timeline: plan versions, a reason for each change, mastered skills kept, the plan valid at every boundary | A |
| JDG-15 | Runs `docker compose up` on a clean machine with no internet but the provider | Everything starts; the egress test passes | E |
| JDG-18 | Adds a new course in admin mid-session, once one that maps to skills and once one that doesn't | The next question uses the mapped course; the unmapped one says "not linked to any skill yet" and why; nothing else changed (R-379) | D, A, E |

## 7.3 The demo (3 to 5 minutes)

Led by the ICP (`02` §2.7), not by whichever student is easiest to show. Every beat is also run live by a judge preset, so the video and the product never disagree.

| ID | Beat | Seconds | Shows | Rubric |
| --- | --- | --- | --- | --- |
| DEMO-20 | **Meet Plux.** Riya, a Mechanical year-2 student aiming at software, opens Plux. Plux introduces herself in one line and asks what Riya could teach a junior | 20 | Character; a strength first | U |
| DEMO-21 | **Rapid fire.** Three questions; a claimed skill turns out weak. "Right on Arrays, first try. Recursion, not yet." | 25 | Diagnostic that finds the gap | M |
| DEMO-22 | **The plan.** The trail with "you are here", the cup, the fit band ("your courses cover about a quarter of software, and over a third of AI or data; here's each bridge"), so Riya sees why her two journeys differ, two electives by code, the minor shown as not possible yet with the CGPA that unlocks it | 35 | Valid plan inside the rules; honesty | P, A |
| DEMO-23 | **The Board.** Ten minutes compressed to 40 seconds: Plux draws a search tree, her pencil points as she speaks, Riya misses, gets a walk-through, then passes an unseen variant alone. The card moves to Intermediate | 40 | Generated lesson, computed answers, pointer, levels | U, M |
| DEMO-24 | **A judge's edit.** Admin: the clock jumps 3 weeks; a mock comes back weak. A change card: a sprint opens, with the reason and the cost | 30 | Adaptation with reasons | A |
| DEMO-25 | **Riya says no.** She rejects an elective; one tap for the reason; a valid swap with the trade-off | 20 | Overrides | A |
| DEMO-26 | **Voice.** A voice mock interview in Hinglish; the rubric report quotes her answer | 30 | Voice, modalities | U, M |
| DEMO-27 | **Plux suggests.** A to-do outside the product: a lecture moment and a professor whose work fits, both cited | 15 | Proactive, grounded | P |
| DEMO-28 | **Second full journey: Kiran (quant).** Rapid-fire probability check, a plan inside the degree, item-family practice, a weak online-test mock that opens a sprint, a market-making round as code-graded proof | 40 | All six stages, dissimilar goal | P, A, M |
| DEMO-28b | **Third full journey: Kabir (founder).** A numbers case checked by code, a customer with hidden facts, the proof receipt with its criteria | 30 | All six stages, dissimilar goal | P, M |
| DEMO-29 | **The numbers.** The eval lab: lever suite all green, false Proven under 5%, lift over the plain model on the same GPT-5.6 cell, oracle share | 20 | Product thinking, engineering | T, E |

Total about 285 s, inside 3 to 5 minutes. Three full journeys (R-383, decided 2026-12-02); Arjun (higher studies) moves to a judge preset. If voice is not in the judged build (Q-VOICE), DEMO-26 shows a text mock interview and the video says so.

## 7.4 README, the judges' entry point

Sections, in order (checked by a script, R-054): what Plux is (one paragraph); run it (`docker compose up`, `.env.example`, the tested model and effort); declared scope (programmes, goals and depth); where each kind of data lives; how to edit students and courses (admin and Adminer) and see the plan change; judge presets; the LLM versus code split and context per call; evals and how to run them, with the latest numbers; known limits, stated plainly; licences; links to the anonymised final report, the design PDF, the survey summary and the data-quality report (never the internal PRD). Every judge-facing word gets the `/humanizer` pass and `scripts/anonymity-check.sh`.
