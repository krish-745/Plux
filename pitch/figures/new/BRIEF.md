# Brief for new Plux figures (shared by every helper)

Repo: `D:/Professional Work/Business/Adobe_interiit/wt-presentation` (branch `presentation`). Do NOT commit, push, or touch files outside your own folder.

## Output
Write only into `pitch/figures/new/<your-slug>/`:
- `simple.svg`: the 1-glance version (5 to 7 boxes at most, readable on a slide at 1920x1080).
- `complex.svg`: the full engineering version (every real step, labelled arrows).
- `index.html`: shows both side by side with a 2-line caption each. Self-contained: no external URLs, fonts via relative path `../../1_report_branch/docs/brand/fonts/Allo-Text-14-420-40.woff2` and `Allo-Label-14-640-60.woff2`.
SVGs: viewBox 1920x1080, hand-written, text as real <text>, no raster images, no scripts.

## Design system (r8 "Swiss ledger" tokens, from `pitch/figures/1_report_branch/report/cover/r8/tokens.json`)
paper #fbfaf7, ink #141414, ink2 #5e5b55, rule #d9d4ca, accent #c2611a, accent light #eda461, dark #1c1d16, second series #3d6db5, wash #ece7de, stop/red #b3261e. Square corners (r 0), square dots. Font family 'Allo', fallback Helvetica Neue, Arial.
**Graph-paper field:** background is paper with a fine 24px grid (rule colour, 0.5px, opacity .5) and a 120px major grid (rule, 1px). Boxes snap to the grid.

## Content rules
- Facts come only from the repo: `docs/backend/` (if present), `pitch/deck/research/*.md` (facts.md, coreloop_evidence.md, guardrails_results.md, figure_map.md), existing diagrams in `pitch/figures/1_report_branch/docs/backend/diagrams/*.svg` and `pitch/figures/1_report_branch/report-src/figs/studio/*.svg`. Read only what you need. Never invent a number; if none fits, draw without numbers.
- Product is "Plux"; never "she/her". No people's names, no institute name, no file paths/versions/dates on the figure. No em dashes. Never claim guard suites pass.
- Plain words, short labels (max ~5 words per box).

## Finish
Reply in under 6 lines: files written, what each shows, any doubt. Finish within ~5 minutes; prefer done over perfect.
