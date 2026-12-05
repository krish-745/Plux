# Colour and interface copy

## Colour

- **Think in OKLCH lightness** (L from 0 to 1) when choosing steps. Fix contrast by changing lightness, not hue.
- **Measure the rendered pair** against the background it actually sits on, including glass and gradients. Never estimate. White text on a mid-tone (a "500") fill usually fails 4.5:1, so go a step darker.
- **Hues within 15° read as the same colour.** Keep status hues (right, wrong, due) at least 15° from the accent.
- **One accent per view.** Headings stay neutral; the brand colour is for links and actions. Primary actions get contrast and space, not a glow.
- **Primitives name values** (`--color-pine`). Components use semantic tokens (`--text`, `--soft`, `--row`, `--paper`). Don't add a ramp step that no role uses.
- **Muted text still passes contrast.** `--soft` and `--faint` must clear 4.5:1 where they carry content.
- **Gradients** interpolate `in oklab` by default, or `in oklch` when a two-hue gradient goes grey in the middle.
- **One dark-mode mechanism** throughout.

## Copy (in-product; run `/humanizer` on judge-facing text)

- **Buttons start with a verb and name the object:** "Start, 10 min", "Undo the move", "Prove it now". Never "OK", "Yes" or "Submit".
- **Errors** say what happened and how to fix it, beside the field. No "Oops" and no exclamation marks.
- **Reversible and frequent → Undo.** Irreversible → confirm with a title that names the action and the object ("Delete Riya's plan history?") and buttons in verb-object form ("Delete history", "Keep it"). Never "Are you sure?"
- **Empty states** say what the place is and how to fill it, with one action. A filtered empty state names the filter and offers a way out of it.
- **Toggle labels describe the ON state.** Avoid "Don't…" or "Disable…".
- **Placeholders** give an example in the expected format ("e.g. CS201").
- **Plurals:** build whole strings with `Intl.PluralRules` or explicit forms, not `n === 1 ? '' : 's'` glued onto a word.
- **Plux's voice:** short, plain sentences; she never shames and never invents urgency (`design`, PRN-08). One `!` per screen, only in a celebration (CPY-07). Write and score copy with the `copy-voice` skill, and run `scripts/copy-lint.py`.
