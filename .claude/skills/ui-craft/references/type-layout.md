# Typography and layout

## Type

- **Line height is unitless.** Display text 1.1, headings 1.2–1.3, body 1.5–1.6. Anything that wraps to three or more lines gets at least 1.4.
- **Sizes:** body starts at 16 px; inputs and menus at 14 px or more (16 px on phones); captions at 13 px; rarely anything below 12 px.
- **Weights:** 400 or heavier below 18 px. Use thin weights (100–300) only at 28 px and up.
- **Tracking:** headings from 24 px up get −0.01 to −0.02 em; short uppercase labels at 14 px or smaller get 0.05 em; body gets 0.
- **Measure:** 60–75 characters per line for anything the student reads in full.
- **Wrapping:** `text-wrap: balance` on headings and short centred text, `text-wrap: pretty` on paragraphs, never `balance` on paragraphs.
- **Numbers:** `font-variant-numeric: tabular-nums` on timers, counters, points, percentages, scores and every numeric column.
- **Overflow:** truncate a single line with an ellipsis, or clamp several with `-webkit-line-clamp`. There must always be a route to the full text (a title, an expand control, the detail view).
- **Characters:** use the real ellipsis (…), curly quotes and apostrophes, and × for multiplication. Judge-facing copy uses no em dashes (see `/humanizer`).
- **Fonts:** at most three families on a screen. Load every weight you use, so the browser never fakes bold.
- **Sentence case** for labels, buttons and headings.

## Layout

- **Group with space before lines.** The gap between groups is at least twice the gap within a group (8 px inside means 16 px or more between). Add a divider only when space alone can't separate the groups.
- **Align to shared edges,** with one spacing step per nesting level (16 px is the default step).
- **One primary action per view.** Once a view has more than three secondary actions, put them in a menu.
- **Full-width buttons sit inside the page margins,** about 16 px in on phones.
- **Horizontal scrollers show 16–32 px of the next item,** so it's clear they scroll. Fade the scroll edges with `mask-image`.
- **Breakpoints come from the content,** not from device sizes. Prefer container queries for components.
- **Safe defaults:** `minmax(0, 1fr)` in grids, `100dvh` rather than `100vh`, `width: 100%` rather than `100vw`, and `scroll-padding-block-start` under sticky headers.
- Use logical properties (`margin-inline-start`, `text-align: start`) for anything that would mirror.
- **Reserve space** for media with `aspect-ratio`, and give skeletons the real layout's shape, so nothing jumps when content arrives.

## Surfaces

- **Concentric radius:** the outer radius equals the inner radius plus the padding (plus any border). Past about 24 px of padding, treat the two as separate surfaces with independent radii.
- **Shadows mean elevation and borders mean structure.** Under a shadow ring, keep `border: 1px solid transparent` so the edge survives forced-colours mode.
- **Images** get a 1 px inset neutral outline (black or white at 10% alpha), not a tinted ring.
- **Modal scrims are solid,** not blurred.
- **Icons** use `currentColor`, outline by default and filled when active. Stroke follows the text weight: 1.5 px beside regular text, 2 px beside semibold. Nudge them optically when they look off-centre.
