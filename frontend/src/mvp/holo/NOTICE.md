# Where the holo card comes from

The tilt, the foil and the card-opening flight are ported from the team's own card-pack demo. The product lead confirmed the demo is ours. It carries no licence file and bundles no third-party code: the foil, glare, glaze and glitter are its own CSS and an inline SVG noise filter. So nothing here needs a third-party licence header.

## Numbers kept from the demo

- Springs: SwiftUI-style (response, bounce), with k = (2π/response)² and c = 4π(1 − bounce)/response, stepped at 240 Hz. The card uses (0.55, 0.22).
- Tilt under the pointer: rx = (0.5 − y)·36°, ry = (x − 0.5)·40°. A lifted card comes forward 110 px and up 16 px. Perspective is 1400 px.
- Foil: the light moves from the centre to the edge across 24° of tilt. Glare opacity is 0.25 + turn·0.55. The foil waits 0.2 s after landing, then eases in over 0.5 s.
- A card in flight leans with its speed: −vy·0.006 (up to ±8°) and vx·0.008 (up to ±12°).
- A card held by touch stays up for 1.1 s after the finger lifts.
- Idle drift: y = sin(1.2w)·5, rx = cos(0.9w)·4, ry = sin(w)·8.

## What we changed

- Every layer that follows the light moves by `transform` on an oversized child, not `background-position`, so a tilt never repaints the card.
- The foil uses Funda's warm colours (amber, chalk yellow, paper, clay, pistachio) instead of a rainbow. It is about two thirds as strong, because our cards carry small evidence text.
- How much foil a card has follows its proof: proven cards are foil all over, practising and fading cards have glitter only, and claimed or new cards have none.
- Pointer tilt only works on devices that can hover. On touch you press and hold the card, then drag.
- Drift stops by itself after 4 s.
- Opening flies the card from its slot to the middle with an upward kick. Putting it back is quicker and has no bounce.
- With reduced motion there is no tilt, drift or flight. The card cross-fades in place.

## Left out

The pack tear, the ribbon flow, confetti, sound and the demo's character art. They could come back later as `openPack()` for the moment a student earns a card.
