# Plux pitch deck

This is the team's working deck: 7-minute talk, 5-minute demo, plus the appendix for Q&A. It lives on the `presentation` branch.

## Review (everyone)
1. `git switch presentation && git pull`
2. Open `pitch/review/index.html` in Chrome or Safari. No setup is needed.
3. Type your name, then mark each slide **Keep / Rework / Cut**, suggest a better title, write a slide note, and click on the slide to pin comments.
4. Click **Export JSON**, save the file into `pitch/feedback/`, then commit and push. Or send the file to whoever is running Claude.

Teammates' feedback that's already in the repo shows in blue, so everyone sees each other's notes.

## Change the deck (with Claude)
Open Claude in this repo and paste this:

> We're working on the Plux pitch deck in `pitch/` on the `presentation` branch. Read `pitch/CLAUDE.md` and use the plux-deck skill. Pull first. Apply the new feedback in `pitch/feedback/` (or: <what you want changed>), rebuild with `package.py --no-zip`, show me the changed slides, then commit and push so the team can review the new version.

## Files

| Path | What it is |
|---|---|
| `pitch/deck/deck.html` | The deck (1920×1080 slides). Run `python3 build/package.py --no-zip` in `pitch/deck/` to also get `Plux_5709.pdf` |
| `pitch/deck/build/` | The generator: `build.py` holds every slide; components, diagrams, export, package |
| `pitch/deck/OUTLINE.md` | The story, the speaker script for each slide, timings and Q&A pointers |
| `pitch/deck/research/` | Every number the deck may use, the core-loop evidence, the wins audit, the title study and the guardrail run |
| `pitch/review/` | The annotation tool and the rendered slide images |
| `pitch/feedback/` | Reviewers' exported JSON. Applied files move to `applied/` |
| `.claude/skills/plux-deck`, `.claude/skills/slide-copy` | The skills Claude uses for the deck |

Building needs Python 3 with Pillow, Chrome or Chromium, and poppler (`brew install poppler`).
