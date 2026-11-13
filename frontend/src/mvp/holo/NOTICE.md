# Where the holo card comes from

The tilt, the foil, the card-opening flight and the card pack are ported from the team's own card-pack demo. The product lead confirmed the demo is ours. It carries no licence file and bundles no third-party code: the foil, glare, glaze and glitter are its own CSS and an inline SVG noise filter, its sound is synthesised in code, and its pack, tear and ribbons are its own CSS and script. So nothing here needs a third-party licence header.

## Numbers kept from the demo

- Springs: SwiftUI-style (response, bounce), with k = (2π/response)² and c = 4π(1 − bounce)/response, stepped at 240 Hz. The card uses (0.55, 0.22), and so does its turn to the back. The pack uses (0.7, 0.28).
- Tilt under the pointer: rx = (0.5 − y)·36°, ry = (x − 0.5)·40°. A lifted card comes forward 110 px and up 16 px. Perspective is 1400 px.
- Foil: the light moves from the centre to the edge across 24° of tilt. Glare opacity is 0.25 + turn·0.55. The foil waits 0.2 s after landing, then eases in over 0.5 s.
- A card in flight leans with its speed: −vy·0.006 (up to ±8°) and vx·0.008 (up to ±12°).
- A card held by touch stays up for 1.1 s after the finger lifts.
- Idle drift: y = sin(1.2w)·5, rx = cos(0.9w)·4, ry = sin(w)·8.
- The pack: 0.69:1, a tear line in 96 ragged segments between 8% and 19.5% of its height, a strip curled in 12 slices (8 on phones), 35 ribbons, 240 bits of confetti (130 on phones), gravity 2600 px/s².

## What we changed

- Every layer that follows the light moves by `transform` on an oversized child, not `background-position`, so a tilt never repaints the card.
- The foil, glitter, glare and clear coat sit under the card's text, not over it. HoloCard lifts the face's own fill onto a bottom layer and the light plays on that. The text stays solid ink.
- The foil, ribbons, confetti and pouches use Funda's warm colours (amber, chalk yellow, paper, clay, pistachio) instead of a rainbow.
- How much foil a card has follows its proof: proven cards are foil all over, practising and fading cards have glitter only, and claimed or new cards have none.
- Pointer tilt only works on devices that can hover. On touch you press and hold the card, then drag.
- Drift stops by itself after 4 s.
- Opening flies the card from its slot to the middle with an upward kick, then turns it over to its back. Putting it back is quicker and has no bounce.
- The pack holds one card, has no mascot and prints the card's name. Once torn, the card is fired up out of the pack and becomes an ordinary open card.
- Sound is off until someone turns it on, and only starts on that click.
- With reduced motion there is no tilt, drift, flight, tear animation, ribbons or confetti. The card cross-fades in, already on its back.
- The tear redraws `clip-path`, the ribbons redraw an SVG and the confetti is one canvas, for about a second. This is the only place the holo code paints instead of moving layers, because a tear can't be a transform.

## Left out

The demo's character art, its mascot and the mascot's voice, and the five-card orbit and fan (we open one card at a time).
