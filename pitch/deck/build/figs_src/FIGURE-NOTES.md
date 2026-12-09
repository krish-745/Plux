# Figure notes from the product lead (6 Dec)

The lead's picks and notes from the diagram studio. Every figure here gets acted on; the table says where it goes.

General rule: **captions are short.** A caption is one sentence: the finding and its number. Text inside a figure is a short source line, not a paragraph.

| Figure | Note | What was done | Goes in |
| --- | --- | --- | --- |
| `pd-figLandscape` competitor 2×2 | Loved. Swap dot-plus-name for a name in a box (or a logo). | Names now sit in pills, one colour per quadrant; Plux is the one loud pill | End-term report, Section 1 (related work); deck competitor slide |
| `pd-figMarket` market sizing | Do a proper market analysis; ship only if confident. Bearish/projected/bullish is cringe. | Rebuilt as a sourced bottom-up count (see the figure's source line) | Deck only, once checked; not the report unless the brief asks for it |
| `sys-figSysVtwo` system zones | Best of the three. Make it feel properly technical; fix layout. | Re-laid out as a tiered architecture diagram with ports and protocols | End-term report, Section 7 (system) |
| `al-alCasesStrip` 24 case pairs | Lots of potential; include in the final report. | Kept; caption shortened | End-term report, Section 4 (Adaptation), one column |
| `al-alHoursDumbbell` | Beautiful; caption far too long. | In-figure text cut to one line | End-term report, Section 4, next to the case strip |
| `al-alHackathon` | Good; make it much better; short caption. | Redrawn as chat → card → week, before and after | End-term report, Section 6 (Experience); demo storyboard |
| `al-alProveIt` | Good; caption way too long. | In-figure text cut to one line | End-term report, Section 5 (Mastery) |
| `al-alOcr` | Matters a lot to Adobe. Short caption; decide where it goes. | Kept; caption shortened | End-term report, Section 2 (Data: onboarding from a transcript), one column; deck slide |

## To do before the report is final (tech)

The tech side is not frozen, so these figures must be re-checked against the code on the day the report locks:

- `sys-figSysVtwo` (and V1, V3): services, ports, Docker and deploy shape, the model gateway, job queue. Today's drawing follows `docs/architecture` on `v2-final-demo`.
- Latency numbers (p95 184 ms in the report text vs 237 ms in the latest receipt).
- Any figure that names an endpoint, a table or a model.

## Round 2 picks (6 Dec, evening): the final figure set

Global: minimum font size 10 pt everywhere (figures too), 1.15 line spacing, Allo (variable cuts allowed). Hierarchy by weight and colour, not by going below 10 pt.

| Figure | Note | Cols |
| --- | --- | --- |
| arch (studio) | Good | 1 |
| state (studio) | Mastery state machine: more visual, less text, more cohesive; drop if repeated | 1 |
| forget (studio) | Wanted; restyle to the design system; much more visual (vertical grey bands / swimlanes) | 2 |
| agree (studio) | Good; redesign | 1 |
| logloss (studio) | Redesign; include the explain/same-day/ship models | 1 |
| cr-crArch / cr-crPlanner | Keep one if both say the same thing | 2 |
| cr-crMastery | Ladder not cohesive; more statistical/mathematical, no new parts | 2 |
| cr-crUX | Real UI elements from frontend/ instead of wireframes | 2 |
| cr-crReview | Remove the review-page tab on top; one cohesive diagram with the 1,330 / 714 / 219 counts | 2 |
| cr-crEvidence | Good | 1 |
| cr-figReviewPage | Use the real human review page, redesigned in the design system, seeded with good progress; no wireframe | 1 |
| cr-figFsrsEval | Much more minimal, no cards below, less text; graphs are good | 1 |
| cr-figFsrsNightly | Good | 1 |
| cr-figIrtEval | Same as FSRS eval | 1 |
| eng-crReview | Too much going on; integrate | 2 |
| eng-crEvidence | Good; more cohesive | 2 |
| cs-figJourney | Lots of potential; improve the design hard | 1 |
| cs-figSemester | Lovely; make it one complete picture, visual, little text | 2 |
| cs-figWaffles | Good; super concise | 1 |
| cs-figGoals | Maybe; our call | 1 |
| pd-figLandscape | Love it; logos if found, else name in a box | 1 |
| pd-figMarket | Small layout issue; good | 1 |
| sys-figSysVtwo | Revert to the previous version (layout was better), restyled to the design system, still technical, better wording | 2 |
| al-alCasesStrip | Include in the report | 1 |
| al-alHoursDumbbell | Beautiful | 1 |
| al-alHackathon | Doesn't look good yet | 1 |
| al-alGoalWaffle | One cohesive GitHub-style grid, not three | 1 |
| al-alProveIt | Diagram and caption not centred | 1 |
| al-alRetrieval | Reframe; it reads as bad for us | 1 |
| al-alOcr | Perfect; remove the tag | 1 |
| cd-cdAnatomy | Too much annotation text | 2 |
| cd-cdKinds | Beautiful | 2 |
| cd-cdLadderLoop | Really good | 2 |
| cd-cdGlyphs | Awesome | 1 |

## Report direction (6 Dec, evening)

- Product-centred: about 30% real UI (screenshots from v2-final-demo `docs/demo/walkthrough-s037` and `case-proofs`, in `img/demo/`, plus UI elements), and the rest diagrams. Diagrams carry the story, so text doesn't repeat what a figure already says.
- Don't round too much. Smaller radii everywhere.
- The cover page is not LaTeX. It's a dark HTML page with the Plux mascot at the centre, 5709 and Plux, in Allo, with the product's glows. Make 5 variations, each more different than the last. Don't redesign the LaTeX front page now.
- One style across all the documents: the end-term report, data report, product (UX) report and survey summary.
- Tone: storytelling, but technical and product-centric. Grounded in real survey numbers. Show empathy, long research, iteration (built, tested, changed), and the moats and alphas. Aimed at what Adobe's brief asks for.
- Run the humanizer and the slop checks, and use the design skills.
- Any figure left out gets listed with its studio link.
