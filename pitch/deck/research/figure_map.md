# Figure map: deck slide → team report figure

These are the team's own figures from `~/funda-interiit/report-src`, re-exported for the deck. The pipeline is:
1. Copy the sources to `deck/build/figs_src/`. The originals are untouched.
2. Compile each figure with tectonic (`/tmp/deckwork/mkfig.sh <macro>`).
3. Convert to SVG with `pdftocairo -svg`.
4. Recolour with `build/figs_src/remap.py`. Neutrals invert; s1 and acc become amber; s2 becomes the one blue; s3 becomes warm grey; s4 becomes pistachio; stop becomes salmon; pastel cards become the same tint over the dark tile.
5. Write the result to `deck/assets/figs/<macro>.svg`.
6. Embed it with `fig(name, style)` from `build/components.py`.

Structure, layout, chart type and order are unchanged. Source lines (`\fsSource`, `\crsrc`) are stripped at compile time.

Legibility: report text is 10 pt. A one-column figure (about 87 mm) is shown at 545 px or wider, and a full-width figure (about 178 mm) at 1,110 px or wider, so text renders at 22 px or more on a 1920-wide slide.

| Deck slide | Team figure (file → macro) | Plan / status |
|---|---|---|
| 4 Two in three dropped a plan | figs-creative-survey → `figJourney` (49 / 64 / 58 of 92 waffles) | **Used whole**, replacing our waffle. The quote is kept. |
| 5 Tools students use | figs-creative-survey → `figWaffles` (72 / 63 / 39 / 36 / 20 / 7 of 92) | **Used whole**, replacing our bars. The struck "what none of them knows" list is kept. |
| 8 One plan (loop) | none (the report's loop is the old `figTeaser`) | Ours kept: the mascot-centred chalk loop. |
| 9 Transcript upload | none for the pipeline (`alOcr` is the results) | Ours kept; `alOcr` is on A15. |
| 10 Goal → skill graph | the schema inside sections/2-data (no goal weights) | Ours kept: the team schema has no goal→skill weights, which is the slide's point. |
| 11 Data quality | the data lead's latest Figure 2 is **not in any repo branch**; `figs-dq-old` `dqChecks` is an older version | Ours kept: the stat grid built from the latest figure's numbers. |
| 12 Proof | `crMastery` (rule diagram); the AUC / three-dataset panel has no team figure | Ours kept: the core-loop lead's newer numbers. `crMastery` is on A22. |
| 13 Replaced ideas | `figFsrsEval`, `figIrtEval`, `stLogloss` (same numbers) | Ours kept: the old → new cards the user asked for. The team figures are on A16 / A19. |
| 14 Planner | figs-creative-report → `crPlanner` | **Used whole**, replacing our chalk planner. |
| 15 Adobe cases | figs-alpha → `alCasesStrip` + `alHoursDumbbell` | **Both used whole**, replacing our 8 × 3 matrix. The dumbbell carries S037 8 → 4 h, 480 → 240 min. |
| 16 Agent | figs-studio → `stArch` | **Used whole**, replacing our chalk agent flow. The mascot sits beside the 141/145 tile. |
| 17 Cost | none | Ours kept. |
| 19 Still gets wrong | none | Ours kept. |
| A3 Goals move | figs-creative-survey → `figGoals` | **Used whole**, plus two stat tiles. |
| A9 Graph levels | figs-dq-old → `dqStack` | **Not used**: the figure's own "brief" labels overlap at any size. Table kept. |
| A13 Data quality, test by test | latest Figure 2 not in repo | Our table kept: it matches the latest figure row for row. |
| A15 Transcript reading | figs-alpha → `alOcr` | **Used whole**, replacing our bars. |
| A16 FSRS-7 vs alternatives | figs-studio → `figFsrsEval` | **Used whole**, beside our full table (AUC, ECE and year split aren't in the figure). |
| A17 One lapse | figs-fsrs → `figFsrsSaw` (computed from shipped code) | **Used whole**, replacing our sampled line. |
| A18 Nightly refit | figs-studio → `figFsrsNightly` | **Used whole**, plus two stat tiles. |
| A19 IRT picker | figs-studio → `figIrtEval` | **Used whole**, beside our full table. |
| A22 Proof rule | figs-creative-report → `crMastery` | **Used whole**, beside the confirm-question tile. Its label was changed: see mismatches. |
| A31 One agent turn | figs-agent → `figAgentTurn` | **Not ported**: at 179 × 146 mm it only fits the slide at about 18 px text. |
| A32 Model vs code | figs-alpha → `alWhoDecides` | **Used whole**, replacing our chalk boundary drawing. |
| A33 Retrieval | figs-dq-old → `dqDumbbell` | **Used whole**, beside our table. |
| A39 Compose | figs-system2 → `figSysVtwo` | **Not ported**: at 178 × 198 mm it only fits at about 14 px text. |
| A44 Proof lapse | figs-cards → `cdLadderLoop` | **Used whole**, replacing our chalk lapse diagram. |
| (unused) | `figSemester`, `alGoalWaffle`, `alGoalBars`, `alHackathon`, `alProveIt`, `alHoursSlope`, `alRetrieval`, `cdKinds`, `cdAnatomy`, `crEvidence`, `crReview`, `figMatrix`, `stAgree`, `stForget`, `stLogloss` | Compiled and recoloured in `assets/figs/`, ready if a slide wants them. `crArch` failed: its raster is missing. |

## Mismatches found (nothing silently picked)
1. **`crMastery` label.** The team figure says "False proofs … 'completed' 7.1%". The core-loop evidence says this is a stand-in measure and should read "didn't hold up". In the deck copy only, it now reads "Didn't hold up 1,261 real students: 3.3%, 'finished the work' 7.1%". The numbers are unchanged.
2. **`stAgree`** (not used) gives answer keys at 97.6% of 6,166. The team-confirmed numbers are 5,992 of 6,166, which is 97.2%. One of them needs reconciling before `stAgree` goes anywhere.
3. **`crReview`** (not used) says "1,330 questions carry a human verdict; claims rest on the 714 gated". This is stale, superseded by 6,166 keys read and 5,992 confirmed.
4. **`figs-dq-old` `dqChecks`** is an older data-quality figure. Its rows and values differ from the latest Figure 2 (for example "Solver keys agree", and "Reworded, embedding 10%"). Not used. The latest figure's LaTeX source should be committed so it can be ported.
5. **`dqStack`** says "592 courses". `facts.md` notes that courses are shared across graphs, so 592 isn't a unique count. Not used anyway because of the overlap.
6. **`alGoalBars` and `alGoalWaffle`** (not used) carry a "Demo state, 21 Oct" date in the figure body, which the hygiene rule bans. They'd need it stripped before use.
