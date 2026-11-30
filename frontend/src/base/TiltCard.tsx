/** Tilt card, from Bencho (MIT, bencho.dev/licence), ported from React to Vue and back. The picture is the children: Bencho's own images do not travel. */
import { useRef, useState, type ReactNode } from 'react'
import { clamp, mix, stillness, useSpring } from './spring'

/* ══ Tilt ═════════════════════════════════════════════════
   A picture card that gives under the pointer.

   IT SINKS, IT DOES NOT LIFT. Every tilt card on the internet
   rotates TOWARD the cursor: the corner you are nearest rises
   to meet you and the card reads as a slab of glass catching
   the light. This one does the opposite — the point you are
   over goes AWAY, and the far side comes up. The difference
   is one minus sign and it is the whole component: a surface
   that rises to your finger is being displayed to you, and a
   surface that gives under it is being touched.

   Which means the sign is not a detail to get right by
   fiddling. Cursor at the top → the top edge has to go back,
   which is a POSITIVE rotateX; cursor at the right → the
   right edge goes back, which is a positive rotateY. Hence
   `rx = -ny` and `ry = +nx`, the negation of the usual pair.

   THE ROTATION ALONE IS NOT ENOUGH. A rotation about the
   centre is symmetric — the near side down, the far side up
   by the same amount — and on its own it reads as a card
   pivoting, not as one being pressed. What makes it a press
   is that the darkest point tracks the pointer: a depression
   catches shadow at its deepest, and the rim opposite catches
   light. Those two gradients are doing at least as much of
   the work as the transform is, and neither would convince on
   its own.

   ONE PAIR OF NUMBERS IS THE STATE. Two springs hold where
   the pointer is, normalised to -1..1, and the rotation, both
   gradients and the shadow are all read off them. Nothing
   here has a transition of its own — see the note on Sound
   for why that matters, which is the same reason. */

/* Portrait, and the picture is cropped to it by
   scripts/butterfly.sh rather than being fitted at runtime —
   change one and change the other or the crop moves. */
const W = 260;
const H = 320;

/* ── how deep the room is ──────────────────────────────────
   The one number that decides whether this reads as a card
   turning or as a poster being sheared. Perspective is the
   distance from the viewer to the screen, so a small number
   is a face close to the glass: the near corner grows, the
   far corner shrinks, and ten degrees looks like thirty.

   800 against a 320px card is about two and a half card
   heights back — far enough that the foreshortening is a
   suggestion rather than a fisheye, close enough that the
   corners are visibly different sizes. It is not a knob
   because it is not a separate idea from the tilt: both
   answer "how 3D", and two sliders for one feeling is how a
   panel stops meaning anything. */
const DEPTH = 800;

/* how far the whole card retreats while it is being touched.
   Small on purpose — this is the difference between a card
   that tips and a card that is pushed, and at anything past
   about twenty it stops being a press and becomes a zoom. */
const SINK = 14;

const CORNER = 20;
const TILT = 10;
const SHADE = 60;


export default function TiltCard({
  /* the most either axis turns, in degrees */
  tilt = TILT,
  corner = CORNER,
  /* how dark the dent gets, 0..100 */
  shade = SHADE,
  width = W,
  height = H,
  children
}: { tilt?: number; corner?: number; shade?: number; width?: number; height?: number; children?: ReactNode }) {
  const skin = useRef<HTMLDivElement>(null)
  const [pos, setPos] = useState({ x: 0, y: 0 })
  const [on, setOn] = useState(false)
  const [still] = useState(stillness)

  /* ── the state, and there is only this ───────────────────
       Where the pointer is, as -1..1 on each axis, sprung. The
       spring is on the POSITION rather than on the rotation, so
       the gradients and the transform can never disagree about
       where the finger is. The lag is what gives it mass. */
  const sx = useSpring(on ? pos.x : 0, 50, still)
  const sy = useSpring(on ? pos.y : 0, 50, still)
  /* one more for how much of any of this applies, so the
       shadow and the sheen fade rather than cutting */
  const lit = useSpring(on ? 1 : 0, 50, still)

  const max = clamp(tilt, 0, 20)

  /* the pointer in the card's own terms, as a PERCENTAGE */
  const px = ((sx + 1) / 2) * 100
  const py = ((sy + 1) / 2) * 100
  const dark = (clamp(shade, 0, 100) / 100) * 0.55 * lit
  const rim = (clamp(shade, 0, 100) / 100) * 0.34 * lit

  function track(e: React.PointerEvent) {
    const el = skin.current
    if (!el) return
    /* measured from the FRAME, which never moves. */
    const r = el.getBoundingClientRect()
    setPos({ x: clamp(((e.clientX - r.left) / r.width) * 2 - 1, -1, 1), y: clamp(((e.clientY - r.top) / r.height) * 2 - 1, -1, 1) })
    setOn(true)
  }
  /* `out` with a containment test, NOT `leave`: a scripted pointerout with
     `relatedTarget: null` still counts as leaving. */
  function out(e: React.PointerEvent) {
    const el = skin.current
    const to = e.relatedTarget as Node | null
    if (!el || !to || !el.contains(to)) setOn(false)
  }

  const cardStyle = {
    borderRadius: `${clamp(corner, 0, 40)}px`,
    /* translateZ FIRST, so the retreat is measured in the room's axes. */
    transform: `translateZ(${-SINK * lit}px) rotateX(${-sy * max}deg) rotateY(${sx * max}deg)`,
    /* the shadow TIGHTENS: a thing pressed into a surface has less air under it. */
    boxShadow: `0 ${mix(20, 9, lit)}px ${mix(44, 24, lit)}px -8px rgba(15, 23, 42, ${mix(0.22, 0.15, lit)})`
  }
  /* the dent, and the rim opposite it */
  const sheen = {
    backgroundImage: `radial-gradient(42% 34% at ${px}% ${py}%, rgba(9, 14, 28, ${dark}) 0%, rgba(9, 14, 28, 0) 100%), radial-gradient(52% 42% at ${100 - px}% ${100 - py}%, rgba(255, 255, 255, ${rim}) 0%, rgba(255, 255, 255, 0) 100%)`
  }

  return (
    <div ref={skin} className="tlt" style={{ width: `${width}px`, height: `${height}px`, perspective: `${DEPTH}px` }} onPointerMove={track} onPointerOut={out} onPointerCancel={() => setOn(false)}>
      <div className="tlt-card" style={cardStyle}>
        {children}
        <span className="tlt-sheen" aria-hidden="true" style={sheen} />
      </div>
    </div>
  )
}
