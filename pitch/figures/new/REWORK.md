# Rework round (read after BRIEF.md; this file wins where they differ)

Reviewer notes are in `pitch/figures/feedback/figs-tech-pm.json`. Read only your figures' notes.

## What changes from BRIEF.md
- **Write NEW files, keep the old ones**: save reworks as `<name>-v2.svg` next to the original (e.g. `l5-v2.svg`, `lens-product-v2.svg`). Never overwrite. Then update your family `index.html` to include the v2 files.
- **Spoken English**: write labels like you'd say them to a judge. Short, plain, active ("Plux checks every sentence", not "Sentence-level citation verification"). Cut text by about half versus the original.
- **Imagery is now allowed** inside SVGs, embedded as data URIs so it renders inside <img>:
  `import sys; sys.path.insert(0, r"D:/Professional Work/Business/Adobe_interiit/wt-presentation/pitch/figures/new/_tools"); from embed import uri, svg_uri`
  - Product screenshots: `pitch/deck/assets/shots/*.png` (prefer `*_crop.png`; also `arena_ring.png`, `planner_crop.png`, `proof_crop.png`, `board_crop.png`, `cards_crop.png`, `chat_change_crop.png`, `time_machine_crop.png`, `transcript_confirm_crop.png`, `rooms_crop.png`).
  - ASCII card art: `pitch/deck/assets/ascii/card-art-<name>-poster.webp` (book, graph, database, loop, servers, shield, schedule, query, tree, stack, rocket, exam, chart, lamp, flag, sprout...).
  - Skill card states: `pitch/deck/assets/cards/states/{new,practising,proven,shaky,claimed,advanced}.png`.
  - Tool logos (allowed): `pitch/architecture/src/icons/*.svg` via `svg_uri()`. Competitor logos are NOT allowed: name wordmarks only.
  - Look at an image with Read before using it. Pass a width close to the box size; each image under ~120 KB; an SVG under ~1.5 MB.
- Dark keynote style is allowed where your task says so: background #1c1d16, tiles #26271f, text #fbfaf7, accent #eda461 / #c2611a, rounded tiles r 20.
- Render and look at every new file (render.py renders all SVGs in the folder; fine). Reply in 5 lines.
