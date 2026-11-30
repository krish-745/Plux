# Reviewing a screen

Work through the checks in this order, and fix the cheapest thing first: delete it, then use the platform, then reuse a token, then correct a value, and only then add something. Report at most 15 findings, ranked, and end with a verdict of **Block** or **Approve**.

## Always HIGH (each one blocks)

- An interactive control with no accessible name.
- A keyboard-reachable control with no visible focus.
- A path that only works with a pointer (drag only, hover only).
- Motion that ignores `prefers-reduced-motion`, or a state change carried by motion alone.
- Clipping or overlap at 320 px wide or at 200% zoom.
- Text that fails contrast, or colour as the only carrier of meaning.
- A destructive action with no confirmation or undo.
- Truncation with no route to the full text.
- An error with no recovery path.

## Then, in order

1. **Accessibility:** `access.md`.
2. **Layout:** grouping, alignment, one primary action, reading order (`type-layout.md`).
3. **Copy:** verbs, errors, empty states, the Professor's voice (`colour-copy.md`).
4. **Typography:** sizes, line height, wrapping, tabular numbers.
5. **Colour:** contrast measured as rendered, one accent, status hues.
6. **Motion and surfaces:** durations, curves, press feedback, radius, elevation (`motion.md`).

## Also from `design`

- Every state is designed: empty, loading (name the step it's on), error and offline. Every action is acknowledged within about 400 ms.
- Agent changes are visible and reversible.
- Show the screen to a judge in 30 seconds.

## How to check

- Look in the browser pane at 1280 px and at 375 px, in light and dark. Tab through the whole screen once.
- Contrast: compute it from the rendered colours (`getComputedStyle`), don't guess.
- Reduced motion: emulate it and watch every transition once.
