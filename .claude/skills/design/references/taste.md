# Taste rules

The product lead's corrections, turned into rules. Each rule comes from something they said. A why marked *inferred* is our best reading of their reason, not their words. Read this before you build or restyle any screen.

`scripts/taste-lint.py` checks the rules that code can catch.

## Surfaces

- **The warm sky glow rising from below is the base of the look. New styles (ASCII, new type, motion) go on top of it and never replace it.** Try a new idea on one screen or one element first, behind a URL flag that is never saved.
  Why: the glow, especially on onboarding, is the part of the look they love. A redesign that swapped it out was rejected outright.
  <!-- 2026-11-29: "where is that glow that was there before you started working I loved that... especially in the onboarding" -->
- **Surfaces are matte, not glassy or shiny: real material and real shadow, no gloss.** The default look (`look-ascii.css`) sets `--glass-blur: none` and draws "glass" as a lit rim on card stock. Never hard-code a blur to get around it.
  Why: their correction while the look was being built.
  <!-- 2026-11-29: "the glassy is very weird rn" ; 2026-11-30 (recorded in look-ascii.css): "not glassy, not shiny, not this dark" -->
- **New styling reuses the app's own surfaces, tokens and type. A new screen should look like it was always part of the app.** Extend the original Board UI. Don't rebuild it, and don't drop effects it already has (like the holo rainbow).
  Why: work that doesn't match the rest of the app reads as cookie-cutter, not designed.
  <!-- 2026-11-29: "it's not BLENDING with the app right? It should feel like a designer's taste... very cookie-cutter work" -->
- **Glass panes blur with `--glass-blur`, and full-screen backdrops (an open card, a pack) with `--scrim-blur` (both in `base.css`). Never write a raw `backdrop-filter: blur(Npx)`.** Checked by `taste-lint.py`.
  Why: one blur everywhere keeps the glass consistent. Mixed values (8, 16, 18px) are a likely reason it looked "very weird".
  <!-- 2026-11-29: "the glassy is very weird rn" → "its a lot less glassy now" -->

## Colour and emphasis

- **Each view has three emphasis levels: one main thing at full strength, supporting things quieter, background things faint. Never put everything at full strength.**
  Why: most things on screen don't need the student's attention.
  <!-- 2026-11-29: "NOT everything will require user's attention so much" → "Much much better... Perfect" -->

## Layout

- **Show objects (cards, drawings, rings), not paragraphs. Cut text until the screen still works without it.**
  Why (*inferred*): the Board and its cards are what make Funda feel like Funda; walls of text make it look like a template.
  <!-- 2026-11-30: "Layout of home, spacing, heirarchy a little, to much text" -->
- **No stacks of identical dark slab rows for fewer than 5 items. Say a reason once. Tappable things look tappable, with one primary action per view. One left edge per view.**
  Why: slab stacks read as a generic template, not Funda.
  <!-- 2026-11-13: "This doesn't look good bro there are many sections like this in the UI... we can do SO MUCH better" -->
- **No thick left-border accent stripes on cards, chips or rows.** Checked by `taste-lint.py`.
  <!-- 2026-11-13: "This too I don't like this kind of design... the left line" -->
- **Check pixel detail at 2x zoom before calling a screen done:** no seams, overlapping strokes, blur or clipped ends.
  Why: the product lead zooms in.

## Icons

- **Use the Plux icon set (ours) everywhere. Draw each icon for the idea it stands for, and don't restyle the old one.** Always render through `<Icon name=…>` (`src/base/Icon.tsx`). A missing icon gets drawn into the Plux set with `draw-icons` against `frontend/icons.yaml`: never a Kubai, mx or inline SVG stand-in. Give the set even visual weight, so icons look the same size to the eye, not just in pixels.
  Why: they said it directly. Kubai was the default for a day; the Plux set replaced it on 2026-11-30.
  <!-- 2026-11-29: "you should rethink what the icon could like like FOR the concept" ; 2026-11-30: "we're using the plux icon set" -->

## Plux

- **Inside the app, Plux appears as the mascot (the ink face in the cap). Never as the logo or wordmark. Never as background decoration.**
  Why (*inferred*): the logo is for outside the app. Inside it, Plux is a character, and a character used as wallpaper stops being one.
  <!-- 2026-11-29: "Plux's logo in Plux is super bad and cringe make sure we just use the mascot itself" ; 2026-11-30: "remove the plux thing you did in the background" -->

## Motion

- **A reveal the student is meant to do (tearing a pack, flipping a card) waits for their gesture. It never plays by itself.**
  Why: doing it yourself is the reward.
  <!-- 2026-11-14: "I will tear the card it should not happen on its own... it should just show the pack, then I'll tear it" -->
- **Nav and dock icons react when you hover or press them.** Use the motion skills (`animate`, `choreograph`, `emil-design-eng`) for this.
  Why (*inferred*): icons that never move make the app feel dead.
  <!-- 2026-11-30: "There are icons that don't really animate (example board)" -->
