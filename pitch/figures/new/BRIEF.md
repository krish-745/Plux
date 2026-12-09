# Brief v2 for Plux figure families (every builder reads this first)

Repo: `D:/Professional Work/Business/Adobe_interiit/wt-presentation`, branch `presentation`. **Never commit or push.** Touch only your own folder `pitch/figures/new/<slug>/`. Your scratch folder is `C:/Users/Predator/AppData/Local/Temp/claude/s/551054227536/scratchpad/b/<slug>/` (your generator script and PNG renders live there, never in the repo).

## Files you write (exact names)
- `l1.svg` Simple 1: 3 elements at most + one headline (a number only if sourced). A judge gets it in 3 seconds.
- `l2.svg` Simple 2: 5 elements at most, a different visual form from l1 (e.g. l1 a big number or icon row, l2 a strip or loop).
- `l3.svg` Mid: 7 to 9 elements, labelled arrows.
- `l4.svg` Complex: the full engineering or analytical view.
- `l5.svg` Very complex: l4 plus data stores, failure branches, sourced numbers, a legend. Poster density, still tidy.
- `lens-<kind>.svg`: ONE extra variant from a different angle; kind is the one your task names (product, tech, science or example). Example = a worked walk-through of one concrete student case.
- `meta.json`: `{"title": "<family title>"}`
- `index.html`: all 6 SVGs inline as <img>, each with a 2-line caption.
- If old `simple.svg` / `complex.svg` exist in your folder, DELETE them once l1 to l5 exist.
Carry the same labels and colours across all levels so the progression reads as one family.

## Canvas and design system (r8 "Swiss ledger")
viewBox `0 0 1920 1080`, hand-written SVG (a Python generator in your scratch folder is fine), real <text>, no raster, no scripts, no external URLs.
Colours: paper #fbfaf7, ink #141414, ink2 #5e5b55, rule #d9d4ca, accent #c2611a (Plux), accent light #eda461, dark #1c1d16, second series #3d6db5 (baseline / other), wash #ece7de, stop/red #b3261e (failure, exams, risks). Square corners, square dots.
Font: `font-family="Allo, 'Helvetica Neue', Helvetica, Arial, sans-serif"`. Title 44px bold, labels 22 to 28px, small 16px min. Nothing under 16px.
**Graph-paper field** behind everything: 24px minor grid (rule, 0.5px, opacity .5) and 120px major grid (rule, 1px). Snap boxes to the grid. Margins 96px.
Charts: bars and dots snap to grid, Plux in accent, baseline in #3d6db5, direct labels (no legend if avoidable), axis in ink2.

## Facts (read only what you need)
- `pitch/figures/new/_facts/resolved.md` settles disputed facts. It beats every other source.
- `pitch/figures/new/_facts/*.md` fact sheets (survey-dq, journeys, figma, on-slides).
- `pitch/deck/research/facts.md`, `coreloop_evidence.md`, `wins_audit.md`, `guardrails_results.md`.
- Reference diagrams: `pitch/figures/1_report_branch/docs/backend/diagrams/*.svg`, `pitch/figures/1_report_branch/report-src/figs/studio/*.svg`, and your own old `simple.svg`/`complex.svg` if present.
Every visible number needs a hidden `<!-- source: file:line -->` comment next to it. Never invent a number. Values marked REPORT-ONLY get a small visible tag "reported". Made-up example values only in lens-example or plan-style figures, labelled "Illustrative".

## Never
People's names, the institute's name, file paths, versions or dates on the figure. "she/her" for Plux. Em dashes. Claims that a guard suite passes. Free-text survey answers or quotes. Competitor logos (use name wordmarks in neutral chips).

## Check before you report (required)
1. Render: `python -I pitch/figures/new/_tools/render.py pitch/figures/new/<slug> <your scratch>/png`
2. Look at EVERY PNG with the Read tool. Fix overlapping text, labels crossing lines, clipped text, empty halves. Re-render until clean.
3. Each SVG parses as XML.
Reply in 5 lines max: files, one line per level, doubts. Work token-efficiently: don't re-read files, generate SVGs from one small script.
