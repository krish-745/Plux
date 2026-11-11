/** The play and pause mark from Bencho's Step player (MIT, bencho.dev/licence), ported from React to Vue and back. Used by StepPlayer and the board's dock. */
import { useEffect, useRef, useState } from 'react'

/* Read once, the way the wheel and the pill nav do. A
   preference, not a live input. */
const still = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

/* in AND out, for the one thing here that is a round trip
   between two shapes rather than an arrival at one */
const SWING = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2)

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))
const mix = (a: number, b: number, t: number) => a + (b - a) * t

/* ── the play mark is DRAWN, not swapped ───────────────────
   Two icons exchanged is a cut, however short you make the
   crossfade, and a transport button is the one control here
   you press more than once — a cut you see forty times is the
   thing you end up looking at.

   So both marks are the SAME two quadrilaterals, and the
   difference between them is where eight points are. The
   pause is a pair of bars; the play is that pair with the
   inner edges pulled to the middle and collapsed to a point,
   which is a triangle split down its own axis. Nothing
   appears and nothing leaves — the shapes are continuous the
   whole way, so there is no frame where the button is
   ambiguous about what it does.

   The points are lucide's own, so it sits at the same weight
   as the skip glyphs beside it: bars at x 6..10 and 14..18,
   a triangle from 6.5 to 20, stroked 2 with a round join,
   which is where the softened corners come from.

   Wound the same way in both — top-left, top-right,
   bottom-right, bottom-left — or the halves would turn
   inside out on the way across. The play's right half is a
   triangle written as a quad with its two right points on
   top of each other. */
const PAUSE_L = [6, 4, 10, 4, 10, 20, 6, 20] as const
const PLAY_L = [6.5, 4, 13.25, 8, 13.25, 16, 6.5, 20] as const
const PAUSE_R = [14, 4, 18, 4, 18, 20, 14, 20] as const
const PLAY_R = [13.25, 8, 20, 12, 20, 12, 13.25, 16] as const

const quad = (a: readonly number[], b: readonly number[], t: number) => {
  let d = ''
  for (let i = 0; i < 8; i += 2) d += `${i ? 'L' : 'M'}${mix(a[i]!, b[i]!, t).toFixed(2)} ${mix(a[i + 1]!, b[i + 1]!, t).toFixed(2)}`
  return `${d}Z`
}

/* 0 is the pause, 1 is the play. Eased both ends, unlike
   the box's own move: this one leaves a shape as well as
   arriving at one, and a curve that only softens the
   landing snaps out of the shape it was. */
export default function PlayMark({ playing, size = 14, className }: { playing: boolean; size?: number; className?: string }) {
  const [t, setT] = useState(playing ? 0 : 1)
  const tRef = useRef(t)
  tRef.current = t
  const first = useRef(true)
  useEffect(() => {
    if (first.current) {
      first.current = false
      return
    }
    const to = playing ? 0 : 1
    if (still()) {
      setT(to)
      return
    }
    let raf = 0
    const from = tRef.current
    const t0 = performance.now()
    const step = (now: number) => {
      const u = Math.min(1, (now - t0) / 300)
      setT(from + (to - from) * SWING(u))
      raf = u < 1 ? requestAnimationFrame(step) : 0
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [playing])

  /* ── the goo ─────────────────────────────────────────────
     Zero at both ends and one in the middle, so everything
     below is a bulge on the way rather than a difference
     between the two states — press twice and it lands on
     exactly what it started as.
  
     Three things ride it, and they are all the same idea:
     the mark squashes across as it stretches up, the two
     halves lean into each other until they touch, and the
     whole thing tips a few degrees and comes back level. A
     shape that changes size without ever changing volume is
     what makes something read as soft rather than as
     redrawn. The tilt swaps sign with the direction, so
     pausing is not just playing run backwards. */
  const goo = Math.sin(clamp(t, 0, 1) * Math.PI)
  const pull = 1.6 * goo
  const tip = (playing ? -9 : 9) * goo

  // per cent, not pixels: this is the element's own box and the box is whatever size the morph is at.
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      aria-hidden="true"
      fill="currentColor"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinejoin="round"
      strokeLinecap="round"
      style={{ transformOrigin: '50% 50%', transform: `rotate(${tip}deg) scale(${1 - 0.13 * goo}, ${1 + 0.11 * goo})` }}
    >
      <path d={quad(PAUSE_L, PLAY_L, t)} transform={`translate(${pull} 0)`} />
      <path d={quad(PAUSE_R, PLAY_R, t)} transform={`translate(${-pull} 0)`} />
    </svg>
  )
}
