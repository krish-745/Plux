# Alphas and new figures (6 Dec)

What Plux does that the current figures don't show yet, a facts check of the figure sheets, notes on consulting-style exhibits, and the new figures in `figs-alpha.tex` (sheet: `alpha-demo.tex`, built to `build/alpha/alpha-demo.pdf`). Facts were read from `origin/v2-final-demo` (0072db5d). `v2-final` merges into it, and the demo's numbers win on a clash (`docs/demo/CONTRACT.md`).

## 1. Alphas

| Alpha | What it is | Evidence (v2-final-demo) | Real numbers | In a figure today? |
|---|---|---|---|---|
| Adobe's 8 cases, live on 3 students | Every case re-plans from the student's own data, or is refused with the rule named | `docs/demo/CONTRACT.md` §4 | 24 before/after pairs: 21 re-plan, 3 refused (422/409), plan unchanged | **No.** New: A1, A2 |
| The week follows the hours | Cutting hours shrinks the week in proportion, on one reset | CONTRACT §4 case 1 | 479→240, 300→119, 480→240 min; 42→24, 27→18, 29→21 sessions | **No.** New: B1, B2 |
| Live agent moment | One sentence → a proposal card → Approve → the week moves; total held | CONTRACT §3 | Sat 24 kept free; 1 h 8 moves; Fri 1 h 42, Sun 1 h 39; 480 of 480 min | **No.** New: F |
| Model where it helps, code where it decides | 5 of 14 steps use a model, each checked by code; 0 calls with no model | `docs/LLM_VS_DETERMINISTIC.md` | 3 calls per free-text plan (+≤1 retry each), 0 without a model | Partly (crArch shows layers, not the per-step ledger). New: E |
| Each student's own goal map | Topics per goal with proof states; claims kept apart from proof | `docs/demo/PROFILES.md` | N01 67 (16/1/5/45), C011 46 (4/1/12/29), S037 38 (0/2/4/32) | **No.** New: D1, D2, D3 |
| Prove it at onboarding | Three live answers move the estimate and re-plan, never count as proof | CONTRACT §5 | 0.662→0.762; 0.658→0.791; 0.704→0.791; plan v3→v4 | **No.** New: C |
| Evidence beats self-report | Diagnostic decides when claims disagree | PROFILES (S037: framing 78%, users 32%, prioritising 34%) | as left | crEvidence shows the weights, not a student. Candidate for a later figure |
| Retrieval honesty | Right note in the top 3 by programme, against a bar it misses | `evals/retrieval_port/README.md` | 69/86 vs bar 72; founder 7/13; off-topic 1/60 | **No.** New: G |
| Transcript reading | Photos and PDFs read into the record; where it breaks | `evals/t205/results/RESULTS.md` | 100% on clean PDFs and photos ($0.131 / $0.117 per 10); blur 27.5%, 600 px 21.4% | **No.** New: H |
| Plux eval suites with bars | claims 300 (≥95/100 planted blocked), tools 48, side 20, guard 31, paths 22, why 20 | `evals/plux/README.md` | bars only; results not in that file | No. Needs a results file before a figure |
| Same answers after merges | 27 route snapshots identical across the engine merge | CONTRACT §6 | 27/27 | No. One line in Section 8 |
| Strict live, never the sample | Every place shows the student's own data, waits, or says it didn't load | CONTRACT §1 | 13 places listed | No. A screen strip is better than a chart |
| Learning-loop replay | Goal switch, 21-day gap, 25% time cut on the real planner | `evals/learning_loop/README.md` | S026 software fit 5.2% → 33.3% | No. Candidate |

## 2. Facts check of the current figure sheets

Survey sheet (`figs-creative-survey.tex`): every count matches `ops/insights/I-508-student-survey-counts.md` (Q1 15/33/36/6, Q5 29/19/10/7/7/5/5, Q9 43/27/22, Q14 75 under 10 h, Q15 64, Q16 58, Q21 72/63/39/36/20/7).

FSRS and IRT figures: numbers match `experiments/core_loop_final/FSRS7_REPORT.md` and `IRT_REPORT.md` (0.5508, 0.5687, 0.5811, 0.5996, 0.6450, 12,345 predictions, 1,261 students; 0.4291, 0.4306, 0.4402, 0.4443, 0.5395, 299,566; 31 of 34 weights, 1,000 reviews, 0.002 margin, 0.023 forgetting).

Wrong, stale or untraceable:
1. **`figFsrsEval`: the flat guess (0.5442) beats the shipped FSRS-7 (0.5508)** on this public dataset (lower is better; FSRS7_REPORT.md lines 80 and 84). The figure must not suggest FSRS-7 wins overall. The report already explains the dataset forgets little, so say so in the figure.
2. **`crReview` (both versions): "1,143 = 714 + 429" and "96.7%, kappa 0.000"** are not in any committed file, and they disagree with Section 8 of draft 15 (7,496 items judged twice; κ = −0.004 on the keys). The rating files are git-ignored (`evals/labels/ratings/.gitignore`). Update the figure to the draft-15 numbers, or commit the counts.
3. **`figs-cr-eng.tex`**: the committed version rendered "#5" after every stat chip ("184 ms#5"), because `\crstat` used an undeclared fifth argument. The restyle in the working tree already declares it. The source lines still print "Sec. ??" (an unresolved \ref) in eng-crMastery and eng-crPlanner when built outside the report.
4. **"p95 184 ms"** (crArch/eng, crUX) only appears in report text. The newest committed receipt (`docs/backend/cutover-receipt-3-tech-lead.md`) measured Professor p95 237 ms and Plux p95 417 ms (smoke run, 5 turns).
5. **IRT calibration "0.4747 → 0.4378"**: the report's summary row says 0.4398 "now"; 0.4378 is the "anchor the whole bank" row (IRT_REPORT.md lines 19 and 136). Pick one and name it.
6. **Persona storyboard (`figPersona`)**: the course codes MA204, CS201, MA201 and ST202 come from test fixtures, not the demo catalogue (N01's real codes look like MEX39). "Week 115 of 480 min" doesn't match N01's 479 of 480. The persona matches N01 otherwise (Mechanical, Sem 3, CGPA 7.4, 8 h, software). Either label it a composite or use N01's real codes.
7. `figs-system2.tex` needs `figs-system.tex`, which is not committed, so it can't be rebuilt.

## 3. How consulting firms draw exhibits

- **Action title**: the caption is a full sentence a reader could disagree with, holding a verb and a number. Read in order, the titles tell the whole story (horizontal logic); each exhibit proves only its own title (vertical logic). [slideuplift](https://slideuplift.com/blog/mckinsey-style-presentation/), [genppt](https://genppt.com/blog/mckinsey-slides)
- **One exhibit, one point**: title, exhibit, source line. No separate chart title; gridlines barely visible; direct labels. [chatslide](https://www.chatslide.ai/guides/mckinsey-consulting-style-slides), [autopresent](https://www.autopresent.ing/blog/mckinsey-style-presentations/)
- **One accent**: structure in brand colours, one accent on the data point that proves the title. [slidespilot](https://www.slidespilot.com/blog/mckinsey-style-presentation)
- **Chart follows the question**: change between two points → slope chart; a total built from parts or a bridge → waterfall; size and mix → Mekko; a cause → issue or driver tree; priorities → 2×2; timing → roadmap. [mekkographics](https://www.mekkographics.com/product/cascade-chart-waterfall-chart/), [mcell](https://mcell.ai/blog/consulting-presentation-templates), [deckary](https://deckary.com/blog/pillar-powerpoint-charts-guide)
- **Ghost deck first**: write the titles on empty pages, agree the story, then draw. [poesius](https://poesius.com/blog/how-mckinsey-bcg-bain-structure-final-presentations)

All of these sources are slide-tool blogs describing the firms' practice, not the firms' own guides.

Applied here: every new figure has an action title with its number, a source line inside the figure, one accent (blue) on the finding, and grey for the rest. B1 is a slope chart, D3 a build-up waterfall, and A1 a case matrix.

## 4. Figures built (`figs-alpha.tex`)

| Macro | Width | Form | Message |
|---|---|---|---|
| `\alCases` | full | case × student matrix | 8 cases on 3 students: 21 re-plan, 3 refused |
| `\alCasesStrip` | column | dot strip | The same 24 pairs at a glance |
| `\alHoursSlope` | full | two slope panels | Minutes and sessions fall with the hours |
| `\alHoursDumbbell` | column | dumbbell | The week keeps the share of the hours |
| `\alWhoDecides` | full | ledger with role pills | A model touches 5 of 14 steps, all checked; 0 calls with no model |
| `\alHackathon` | full | storyboard + day bars | One ask moves the week; 8 of 8 h holds |
| `\alGoalBars` | full | stacked bars | Each goal map is its own; claims sit apart from proof |
| `\alGoalWaffle` | full | unit waffles | The same, one square per topic |
| `\alGoalBridge` | column | build-up waterfall | N01's 67 topics add up |
| `\alProveIt` | column | dumbbell | Three answers move the estimate 0.09 to 0.13, never proof |
| `\alRetrieval` | column | sorted bars vs bar line | 69 of 86, 3 short of the bar |
| `\alOcr` | column | sorted bars vs bar line | Reading holds until heavy blur or tiny files |

Built on the friendly `figstyle.tex` (pastel role cards, pills, rounded bars). All text is live 10 pt Allo (`pdftotext` reads it). The sheet builds with no errors. A few figures run 1 to 2 mm past the 174 mm text width (small overfull boxes, nothing visible clips).
