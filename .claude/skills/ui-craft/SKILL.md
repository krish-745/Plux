---
name: ui-craft
description: The craft rules for building and reviewing UI in Funda's frontend - motion, accessibility, typography, layout, colour, interface copy and React patterns, with exact numbers. Load with `design` whenever you write or review a component, CSS, an animation, a form, an empty state or in-product copy, or polish a screen.
---

# ui-craft: the numbers behind "it feels right"

`design` says what a screen is for. This skill says how it's built so it feels finished. Load the one reference you need; each is short.

| Reference | Load it when |
| --- | --- |
| `references/motion.md` | Anything moves: enter, exit, press, hover, swap, stagger, a transition between screens |
| `references/access.md` | Controls, focus, keyboard, dialogs, forms, live updates, hit areas |
| `references/type-layout.md` | Text sizes, wrapping, numbers, spacing, grouping, radius, elevation, responsive |
| `references/colour-copy.md` | Colour, contrast, tokens; labels, errors, empty states, confirmations |
| `references/review.md` | Reviewing a screen, or calling UI work done |

## The ten that catch most problems

1. **Use the project's tokens first** (`frontend/src/base/base.css`: `--ease-settle`, `--ease-pop`, `--ease-up`, the `--duration-*` and `--page-*` variables). Reach for a new value only when no token fits, and then add a token.
2. **Ease-out on enter, never ease-in.** Frequent actions (keystrokes, tabs, row hovers) take 150 ms or less on opacity or background only, or don't animate at all.
3. **Press feedback is `scale(0.96)` over about 150 ms.** Disabled controls never scale.
4. **Enter from about 95% size with a small rise and blur, never from `scale(0)`.** Exits are shorter and travel less than entrances.
5. **Respect `prefers-reduced-motion`:** movement, scale and blur fall back to an opacity cross-fade.
6. **Native elements first.** Use `<button>` for actions and `<a href>` for navigation, never `<div onClick>`. Every input has a visible `<label>`, and a placeholder is not a label.
7. **Use `:focus-visible` rings with 3:1 contrast.** Hit areas are at least 24×24 px, aiming for 44×44 on touch.
8. **`text-wrap: balance` on headings, `pretty` on paragraphs, `tabular-nums` on every number that changes or lines up.**
9. **Status is never colour alone:** pair it with a word or an icon. Use one accent per view.
10. **Errors sit beside the field and say how to fix it. An empty state names the place and offers one action. Undo beats "Are you sure?" for anything reversible.**

## How to use it

- **Building:** read the relevant reference before writing the CSS, and use its numbers.
- **Reviewing:** run `references/review.md`. Report at most 15 findings, cheapest fix first, and end with a verdict of Block or Approve.
- **Conflicts:** when two rules disagree, the project's tokens and `design` win, and then this skill. Say which you picked.

Sources: these rules are paraphrased from the ui-skills.com catalogue (www.ui-skills.com): its playbook and the better-ui, better-accessibility, better-typography, better-layout, better-colors, better-writing, better-interface and interaction-design skills, and Emil Kowalski's animation guidance, read on 12 Nov 2026. The text and choices here are ours; the numbers are theirs, credited.
