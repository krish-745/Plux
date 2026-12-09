# Figures already on the pitch deck

Source: pitch/deck/build/build.py (slide calls, in order) and pitch/deck/research/figure_map.md. Main-slide numbers are by call order; figure_map numbers are used where it names a slide. A-numbers are by ap() call order.

| Slide | Title | Figure type | What it shows |
|---|---|---|---|
| 4 | 64 of 92 dropped a study plan | Waffle (fig figJourney) | 49 / 64 / 58 of 92 students at each stage of a plan |
| 5 | Students patch plans from AI chat, YouTube, seniors | Waffle (fig figWaffles) | Tools used: 72 / 63 / 39 / 36 / 20 / 7 of 92 |
| 8 | One plan at four speeds | Diagram (engine_svg, loop_svg) | The update loop: every answer, every proof, every week, every semester |
| 9 | Transcript upload and student confirm | Step list and diagram (transcript_svg) | Transcript pipeline steps |
| 10 | Every recommendation traces to institute courses | Graph (GRAPH_SVG) | Goal to skill to course schema |
| 11 | 99% of answer keys pass | Stat grid, no chart | 16,973 of 17,147 questions |
| 12 | A skill counts as proven after a fresh check | Two horizontal bar charts | Prediction AUC by rule (0.636 vs 0.571, 0.558, 0.554); badges that did not hold up by subject (finished work vs Plux proof) |
| 13 | We replaced our first ideas | Three before/after stat cards, no chart | Review ladder 0.645 to 0.551; picker 0.440 to 0.429; difficulty reset 0.475 to 0.440 |
| 14 | Every plan follows every rule | Diagram (fig crPlanner) | Planner rulebook and time split |
| 15 | Adobe's 8 test cases | Strip plus dumbbell (fig alCasesStrip, alHoursDumbbell) | Per-case plan changes; weekly hours 8 to 4 (S037: 480 to 240 min) |
| 16 | Agent proposes, code checks, student decides | Architecture diagram (fig stArch) | Agent, code check and student loop; 141/145 tile |
| 17 | Cost and runtime (bento) | Tiles, no chart | About half a cent a turn; single-laptop run |
| 19 | Three things Plux still gets wrong | Table, no chart | Known weak spots and the fix for each |
| A1 | Interviews: 27 of 30 made a plan | Not checked | Interview counts (text/tiles) |
| A2 | Survey: who answered | Three small bar charts (cols, hbar) | Year (15/33/36/6), programme (CS 31, Chem 17, AI&DS 10, Elec 9), main goal (29/19/10) |
| A3 | Goals move: 49 of 92 changed goal | Goal figure (fig figGoals) plus two stat tiles | Goal changes across the 92 students |
| A4 | Electives picked for easy grading | Horizontal bar | Easy grading 33, interest 10, goal 9 |
| A5 | Students study under ten hours a week | Not checked | Study hours |
| A6 | In their words | Quotes | Interview quotes, no figure |
| A7 | 169 synthetic profiles span 13 goals | Horizontal bar | Goal mix of synthetic profiles |
| A9 | Graph has three levels and six link kinds | Table, no figure | dqStack not used (labels overlap) |
| A12 | Generated questions almost all checked | Horizontal bar | Generated 99.8%, derived 90.6%, past papers 9.4%, tutorials 4.1%, assignments 0.4% |
| A13 | Data quality, test by test | Table, no figure | Our table; latest team Figure 2 not in repo |
| A14 | Sources: 321 collections, licences | Horizontal bar | Proprietary 178, unknown 27, MIT 18, CC-BY-4.0 17, others |
| A15 | Transcript reading holds up until blurred | Figure (fig alOcr) | OCR results on transcript photos |
| A16 | FSRS-7 beats FSRS-6 and old ladder | Figure (fig figFsrsEval) plus table | Log loss and model comparison |
| A17 | One lapse, reviews start short again | Figure (fig figFsrsSaw) | Review interval after a lapse |
| A18 | Nightly refit ships only if it wins | Figure (fig figFsrsNightly) plus two stat tiles | Refit gate on held-out reviews |
| A19 | IRT picker against eight alternatives | Figure (fig figIrtEval) plus table | Log loss, AUC, ECE by model |
| A21 | Calibrating difficulty: anchor the whole bank | Horizontal bar | Teacher level 0.545, old anchor 0.475, fixed 0.440, true 0.429 |
| A22 | Proof rule: 80% sure, two passes, one unseen | Diagram (fig crMastery) | Proof rule steps |
| A25 | New question is a guess for about ten answers | Line chart | Difficulty error by answer number, 0.545 to 0.426 |
| A28 | Every decision a measurement changed | Table, no figure | Decision log |
| A30 | Semester view, one timeline | Text/UI, no figure | Course timeline |
| A32 | Change one input, plan changes the right way | Horizontal bar | Plan change counts per input (97, 97, 96, 132, 0) |
| A34 | What the model may do, and what only code may do | Diagram (fig alWhoDecides) | Model versus code boundary |
| A35 | Retrieval: embeddings cut to 768 dims | Dumbbell (fig dqDumbbell) plus table | Recall at 5 and MRR, skill and note |
| A44 | Split changes with the student's week | Split diagram (split_svg) | Time allocation |
| A45 | Where the minutes go | Split diagram (split_svg) | Illustrative calculation on synthetic inputs |
| A46 | A proof can get stronger, or lapse | Loop diagram (fig cdLadderLoop) | Proof ladder and lapse loop |
| A57 | Starting from student history beats cold start | Horizontal bar | Log loss by opening model (0.429 ours vs 0.438 to 0.540) |
| A58 | Memory model beats fixed review steps | Stat tiles, no chart | Brier difference -0.0030 |
| A59 | Student answers halve bad badges | Stat tiles, no chart | 10.3% vs 4.8% badges that did not hold up |

Note on numbering: figure_map names A31 (agent turn), A32 (model vs code), A33 (retrieval), A39 (compose), A44 (lapse). Build order gives those figures A33, A34, A35, A40s and A46. The map numbers are stale. Also figure_map says slide 12 uses crMastery, but build.py slide 12 has two bar charts; crMastery is on A22.

## Figures named as candidates but not on slides
- figSemester (semester timeline)
- alGoalWaffle, alGoalBars (goal mix; carry a dated label, need stripping)
- alHackathon, alProveIt, alHoursSlope, alRetrieval
- cdKinds, cdAnatomy (card kinds and anatomy)
- crEvidence, crReview (crReview is stale: 1,330 vs 6,166 keys)
- figMatrix
- stAgree (97.6% vs team-confirmed 5,992 of 6,166 = 97.2%; reconcile first)
- stForget, stLogloss
- figAgentTurn (not ported: too small for text)
- figSysVtwo (not ported: too small for text)
- dqStack (not used: labels overlap); dqChecks (old, do not use)
- crArch (failed to compile: raster missing)
- figFlow (in assets, not in figure_map)

## Gaps
- Learning outcome: no chart of student learning gain; slide 19 and A59 say "prediction, not learning". A judge may ask for a learning claim figure or an honest "not yet measured" figure.
- Cost: slide 17 is tiles only; a per-turn cost breakdown bar could be shown.
- Latency: A38 is three stat tiles; a distribution plot (3.7 s mean, 15.2 s max) would show spread.
- Privacy data flow: A50 is a table; a diagram of what leaves the device would show the rule.
- Survey-to-decision link: the team's core question has no single headline chart on the main slides beyond slide 4 and 5.
- Adobe brief fit: rubric dimensions (7 tracks) have no coverage figure.
- Team timeline or process chart: A55 is tiles only.
