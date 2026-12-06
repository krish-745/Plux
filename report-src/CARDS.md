# Card and icon figures (product report only)

The figures draw the app's own cards, proof states and icons, so the report looks like the product. They are not for the UX report.

## Build
- Sheet: `tectonic --outdir build/cards cards-demo.tex`, run from report-src/ after `mkdir -p build/cards`.
- Macros live in `figs-cards.tex`. It needs `figstyle.tex` first, then `\input{figs-cards}`.
- Icons: `\plIcon[colour]{name}{size in mm}` inline, or `\plIconAt[colour]{x,y}{name}{mm}` inside a tikzpicture.

## Assets used (from origin/v2-final-demo, read with git show only)
- Card builds and tokens: `frontend/src/base/cards/{SkillCard.tsx, TaskCard.tsx, FoilCard.tsx, cards.css, sample.ts, set.ts}` and `frontend/src/base/SkillCard.tsx`.
- Proof ladder: `frontend/src/base/journey.ts` for Advanced (MOD-01), and `prototype/api/engine2/{mastery.py, config.py}` for the proof rules.
- Icons: `frontend/src/base/icons/*.svg` (72) and `frontend/icons.yaml`, which sets a 24 grid, a 2.5 stroke and round caps.
- Art: `frontend/public/assets/cards/` gives the skills-n_*, chalk-n_*, bg_code and kinds_* images. These are copied to `figs/cards/*.png` at 400 px, 13 files, 1.4 MB.
- Deck layout reference: `frontend/src/riffs/cards/v2/Cards.tsx`. Demo students: `docs/demo/PROFILES.md`.

## Facts the figures follow
- Colour means the skill's family, never its proof. Proof changes how the card is built:
  - Not started: a chalk sketch on #161917.
  - In progress: colour art in its window.
  - Shaky: the card is cooled and dimmed.
  - Proven: a thick family band, and the art breaks out of the window.
  - Advanced: gold #c99a46 and a star.
- Proof marks are shapes: an empty ring, a disc, a faded disc, a diamond and a gold star.
- Proof values (PROOF_VALUE): new 0, claimed 0, practising 0.4, fading 0.7, proven 1.
- Proof rules:
  - The first counted answer starts practice.
  - A card is Proven when cautious mastery is 0.80 or more, 2 different questions have passed, and the last answer was not a miss.
  - When the due date passes, the card turns Shaky.
  - From Shaky, a pass makes it Proven again. A miss sends it back to In progress and clears its passes.
  - Advanced means Proven plus a hard question and a timed or mixed set.
- A claim ("You said so") reads Not started and counts for nothing.
- Card shape: ratio 63:88, corner radius 12% of the width. The deck stock is #1c1b19 and the plate is #24221f.
- The back is the board #1b211e with a #2a2620 rim. "Next" is amber #d8a25e.
- Task cards use #15151a stock with a kind field:
  - step #f2a43c
  - recall #8e7cf2
  - check-in #2fc0a6
  - mistake #ea5a4c
  - teach: slate #22302a with a #6b4f33 frame
- Task cards never wear foil.
- Inside a card the app's tokens win. Outside a card, figstyle roles apply.

## Figures (cards-demo.tex)
- K1 `\cdAnatomy` (17.4 cm): the front and back of the Recursion card, with callouts for the creature, plate, checks, foot and proof mark.
- K2 `\cdKinds` (17.4 cm): three skill cards (in progress, proven, advanced) above the five task kinds.
- K3 `\cdLadder` (17.4 cm, variant A): six proof states in a row. Each has its word, its value and its rule.
- K4 `\cdLadderLoop` (17.4 cm, variant B): the same ladder as a loop. It shows Shaky, the way back down after a missed review, and that a claim never climbs.
- K5 `\cdGlyphs` (8.4 cm): the proof marks with their words, values and evidence.
- K6 `\cdIconSet` (17.4 cm): a legend of 62 Plux icons with their names.

## Icons
`figs/icons/plux-icons.tex` is generated from the app's SVGs. Each icon becomes plain TikZ paths: coordinates are absolute, arcs are turned into Béziers, and y is flipped. The icons stay vector and can be recoloured. To regenerate, export the SVGs from origin/v2-final-demo into a folder, then run `python3 figs/icons/svg2tikz.py <svg folder> figs/icons/plux-icons.tex`.

## Deviations and gaps
- Icons ship as TikZ definitions in one file, not as one PDF per icon. Per-icon PDFs can be compiled from them if needed.
- The card art is raster PNG, because the app's illustrations are raster. All text on the cards is live.
- The board font (Virgil) is not in the repo, so card backs use Allo.
- There are no static per-topic proof states for a demo student, so the hand uses the app's own sample deck (sample.ts).
- Packs and the mascot are not drawn.
- The foot row on the K1 front ("Stands on / Shaky on / Counts for") is tight at 10 pt.
- Taste names 5 proof states. The code has new, claimed, practising, proven and fading, plus Advanced. The figures follow the code.
