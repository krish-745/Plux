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

## Agenti-quette reference values

These settings come from the public demos. Use the Funda tokens above for everyday UI. Times in the beat rows are offsets from the start of that scene.

| Move | Demo values | Source |
| --- | --- | --- |
| Rise and fade | Rise 8 px while fading in over 550 ms with `cubic-bezier(.22, 1, .36, 1)`. Fade-only lasts 300 ms with ease-out. The chapter body has a 360 ms delay. | [Site CSS][agq-css], line 1, `rise-in`, `fade-in`, `.chapter-header~*` |
| Mascot bounce-in | 600 ms with `cubic-bezier(.2, 0, 0, 1)` from bottom center. Scale .6 at start, 1.08 at 55%, .97 at 80%, and 1 at the end. Opacity reaches 1 at 55%. | [Site CSS][agq-css], line 1, `bounce-in` |
| Scripted spring | For normalized progress `t`, use `1 - exp(-6t) * cos(10t)` inside the interval. Return 0 at the start and 1 at the end. | [Motion helper bundle][agq-motion], line 1, `spring` |
| Card beats | Pop at 480 ms for 300 ms. Crouch for the last 140 ms before the toss at 780 ms. Rise for 380 ms. Start the five spins 80 ms apart, each lasting 680 ms with `cubic-bezier(.62, .61, .02, 1)`. Begin the 70 ms fall when the last spin is 65% through. | [Arc bundle][agq-arc], `arc.pretty.js` lines 477–502, 692–703, 737–771 |
| Land and fan | Impact squash lasts 160 ms, peaking at +22% width and −22% height. At impact, the wheel starts to fan for 720 ms using `1 - exp(-7t) * cos(5.6t)`. The marks fade over 120 ms. | [Arc bundle][agq-arc], `arc.pretty.js` lines 195–215, 487–497, 772–795 |
| Arrivals | Chapter-list groups start at the end of the fan minus 200 ms, plus 90 ms per group starting with the first. Mascot bounce-in starts at the fan's end. | [Arc bundle][agq-arc], `arc.pretty.js` lines 325–333, 367–373, 439–458, 491–508 |
| Hurry | Ease the remaining stage movement into at most 350 ms. On hurry, queued rises start 30 ms apart and fades have no queue delay. Cap their active runs at 280 ms. The mascot arrival uses a 200 ms queue delay if still waiting and a 300 ms active run cap. | [Arc bundle][agq-arc], `arc.pretty.js` lines 50–68, 138–144, 534–556, 650–652 |
| Mascot beats | Smile at 300 ms, release the smile from 1700 ms, wind up at 1950 ms and spin at 2470 ms. Pull particles in at 2650 ms and burst at 3030 ms. End the spin at 3950 ms, finish the dizzy recovery at 5370 ms and end the routine at 5770 ms. The demo delays this clock by 500 ms. | [Confetti bundle][agq-conf], `conf.pretty.js` lines 163–173, 353–388, 638–651. [Arc bundle][agq-arc], `arc.pretty.js` lines 325–333 |
| Confetti | 24 particles with up to 160 ms offsets on the pull. On the burst, radial travel eases out, downward drift accelerates, and the particles fade from 1300 to 1800 ms after the burst. The mascot springs back from .7 scale over 480 ms. | [Confetti bundle][agq-conf], `conf.pretty.js` lines 197–207, 370–393, 552–591 |
| Grab and release | 220 horizontal px per full turn. Tap means at most 4 px from the grab point and under 250 ms. Fling above .012 rad/ms using a half-weight blend of old and new velocity. Discard samples older than 80 ms. Fling aims four turns beyond the nearest whole turn. Slow release settles over 380 ms with cubic ease-out. | [Confetti bundle][agq-conf], `conf.pretty.js` lines 614–630, 716–760 |
| Velocity blur | Horizontal Gaussian deviation is `max(0, abs(speed) - 56) / 64` with speed in px/s. Apply the filter above .2 px deviation. | [Arc bundle][agq-arc], `arc.pretty.js` lines 118–120, 195–221, 253–267 |

[agq-css]: https://www.agentiquette.dev/_next/static/immutable/chunks/0uaf-v072xkce.css
[agq-motion]: https://www.agentiquette.dev/_next/static/immutable/chunks/26a8xhlqmdxj1.js
[agq-arc]: https://www.agentiquette.dev/_next/static/immutable/chunks/1haiwbz_mbq_7.js
[agq-conf]: https://www.agentiquette.dev/_next/static/immutable/chunks/19osqndlmpaen.js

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
