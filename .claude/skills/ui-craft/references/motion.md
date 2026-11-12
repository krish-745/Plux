# Motion

Motion explains cause and effect. If it doesn't, cut it.

## Durations

| What | Duration |
| --- | --- |
| Micro-feedback: press, toggle, hover tint | 100–150 ms |
| Keystrokes, row hovers, tab switches | 150 ms or less, opacity or background only, or none |
| Small transitions: a popover, a card swap, an icon swap | 200–300 ms |
| Modals and screen changes | 300–500 ms |
| Choreographed sequences (a lesson beat, an onboarding reveal) | 500 ms and up, and only where the student is watching, not working |

## Curves

- **Use the tokens.** `--ease-settle` (0.22, 1, 0.36, 1) is the default ease-out. `--ease-pop` is for small things popping in. `--ease-up` is for rises. `--ease-spring` gives one visible overshoot, so use it rarely.
- **Ease-out on enter**, since ease-in feels slow to start. Use ease-in only on something leaving for good.
- **Feedback (toggles, toasts, ticks) uses ease, not springs,** because springs wobble.
- If you need a curve outside the tokens: ease-out `cubic-bezier(0.16, 1, 0.3, 1)`, ease-in-out `cubic-bezier(0.65, 0, 0.35, 1)`, or for an icon cross-fade `cubic-bezier(0.2, 0, 0, 1)` over 300 ms.

## Patterns

- **Press:** `:active { transform: scale(0.96) }` over 150 ms ease-out. Disabled controls never scale.
- **Enter:** opacity from 0, a 12 px rise, a 4 px blur, 300 ms ease-out, starting near 95% scale. Never from `scale(0)`.
- **Exit:** opacity, 4 px of blur and at most −12 px of travel, over 150 ms. Never animate the container's full height away.
- **Enter and exit on the same path,** so something leaves the way it came.
- **Stagger:** about 100 ms apart, and only on infrequent first loads. A list the student reopens all the time appears at once.
- **Icon or label swap:** cross-fade with scale (0.25 → 1), opacity and a 4 px blur. A short blur hides an imperfect morph between two labels.
- **Popovers grow from their trigger** (`transform-origin` at the trigger), and fade out briefly with no travel.
- **Interruptible:** open and close states use CSS transitions, not keyframes, so a reversal mid-way doesn't jump.

## Hygiene

- Name the properties: `transition: opacity 150ms, transform 150ms`. Never `transition: all`.
- Animate `transform` and `opacity`, and `filter: blur()` only briefly. Never animate width, height, top or left on anything large.
- Add `will-change` only after you've seen a first-frame stutter, and name the property.
- Wrap hover styles in `@media (hover: hover)` so touch devices don't stick on a hover state.
- **Reduced motion:** gate movement, scale and blur behind `@media (prefers-reduced-motion: no-preference)`. The reduced version is an opacity cross-fade, never nothing at all when the change carries meaning.
- A state change is never carried by motion alone. The end state must read correctly on its own.
- Suppress transitions while the theme switches.
- Anything that moves on its own for more than 5 s gets a pause control.

## In this codebase

- Screen and list motion uses `Transition` and `TransitionGroup` (`src/base/Transition.tsx`) with Vue-style class names (`x-enter-from`, `x-enter-active`, `x-leave-to`, `x-move`). Write the CSS against those names.
- The avatar's motion belongs to the engine (`src/bot/`). Never retime it from CSS.
