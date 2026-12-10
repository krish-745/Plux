# Plux architecture diagrams

`index.html` holds the architecture in 17 sheets plus an overview. Open it in a browser and click any card to go to its sheet. Every sheet has Overview and Back buttons.

| File | What it is |
|---|---|
| `index.html` | The diagrams, with a review layer (see below) |
| `plux-architecture.svg` | The same diagrams as one SVG file |
| `SPEAKER-NOTES.md` | One section per sheet: what to say, and why each schema and choice is the way it is |
| `src/` | The generator; run `python src/build_plux.py` to rebuild both files |

Numbers come from the code or from measured runs. Targets, options and anything not yet built are labelled as such.

## Review

`index.html` has two review tools:

- **Drawing toolbar** (bottom-left):
  - **Draw** to draw on the sheet, **Text** to place a note.
  - **Undo** and **Clear**.
  - **Save PNG** downloads the sheet with your drawing on it.
- **Agentation** (bottom-right): click any element and write a comment, then copy the comments as text. This button loads from esm.sh, so it needs internet.

## Editing

The sheets live in `src/plux_sheets.py` and the overview in `src/plux_overview.py`. The drawing helpers are in `src/plux_lib.py`.
