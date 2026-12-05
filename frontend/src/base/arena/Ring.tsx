'use client'
/**
 * Arena kit v2: the ring. A match is staged, not listed: a ring in slight perspective (the back edge narrower than the
 * front), three ropes a side, a post at each corner. The student's corner is amber (the one accent), the opponent's
 * takes its own tint, the back two are neutral. The floor is matte stock with a warm light from above, a skirt along
 * the front edge, and whatever the match is (the tape) stands on it.
 *
 * Plux referees from the back of the canvas, just inside the back ropes (in front of them: no rope crosses its face).
 * Its call goes in its thought bubble, over the ropes: the one thing to watch, in a few words.
 *
 * The two corners are named on the apron, the ring's front face, as a ring is: the student's on the left in amber, the
 * opponent's on the right in its tint, each over its post. Under the apron, centred, the way in (`foot`).
 *
 * A spotlight hangs over it all. The bell: `set` brings the spotlight up and lifts the corners; `go` is the clash, timed
 * by the screen, where the ropes twang and the ring takes the jolt. Geometry is exact (a 1000 × 560 plan stretched to
 * the box, strokes kept crisp); no picture, no GPU.
 */
import { useEffect, useLayoutEffect, useRef, type CSSProperties, type ReactNode } from 'react'
import Face from '@/base/Face'
import PluxThought from '@/base/PluxThought'
import type { MoodId } from '@/base/moods'
import './arena-kit.css'

export type Bell = 'idle' | 'set' | 'go'
/** ms from the bell's `go` to the clash: a screen sliding its two sides together should land them in this long */
export const CLASH = 220

/** the plan: back corners, front corners (x, y in a 1000 × 560 box) */
const BL = [96, 112], BR = [904, 112], FL = [24, 492], FR = [976, 492]
/** the apron: the front face, from the front edge down to here */
const APRON = 548
/** the back edge's height in the box (0–1): the referee stands on it */
const BACK = BL[1]! / 560
const ROPES = [1, 2, 3]
/** the referee's size, px */
const REF = 80
/** how far each rope rises above the floor's edge, at the back and at the front (perspective: the front is taller) */
const BACK_RISE = 10, FRONT_RISE = 14
const at = (p: number[], rise: number) => `${p[0]} ${p[1]! - rise}`
const rope = (a: number[], b: number[], ra: number, rb: number, sag = 4) => {
  const mx = (a[0]! + b[0]!) / 2, my = (a[1]! - ra + b[1]! - rb) / 2 + sag
  return `M${at(a, ra)} Q${mx} ${my} ${at(b, rb)}`
}
const pct = (p: number[]) => ({ left: `${p[0]! / 10}%`, top: `${(p[1]! / 560) * 100}%` })

/**
 * The canvas as a plane: the unit square (u across, v from the back edge to the front) onto the floor's four corners in
 * the plan, a projective map (Heckbert's square-to-quad). What stands on the canvas is laid on it through this, so it
 * lies at the ring's own angle: the far rows smaller, everything foreshortened as the floor is.
 */
type H3 = [number, number, number, number, number, number, number, number]
function squareTo(q: number[][]): H3 {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q as [[number, number], [number, number], [number, number], [number, number]]
  const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3
  const dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3
  const den = dx1 * dy2 - dx2 * dy1
  const g = (dx3 * dy2 - dx2 * dy3) / den
  const h = (dx1 * dy3 - dx3 * dy1) / den
  return [x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h]
}
const apply = (m: H3, u: number, v: number) => {
  const w = m[6] * u + m[7] * v + 1
  return [(m[0] * u + m[1] * v + m[2]) / w, (m[3] * u + m[4] * v + m[5]) / w]
}
/** the canvas's depth against its width, as it is seen: a little shallower than square, so the far rows still read */
const DEPTH = 0.46
/** how much of the canvas what stands on it may take, across and deep, and where its middle sits (0 back, 1 front) */
const FIT = 0.84, MID = 0.54

/** Lays `el` (its own size, unscaled) flat on the canvas of a ring box `W` × `H`, centred and as big as fits. */
function layFlat(el: HTMLElement, W: number, H: number) {
  const w = el.offsetWidth, h = el.offsetHeight
  if (!W || !H || !w || !h) return
  /* the floor in px: the plan stretched to the box */
  const floor = squareTo([BL, BR, FR, FL].map(([x, y]) => [(x! / 1000) * W, (y! / 560) * H]))
  /* in the canvas's own units (width 1, depth DEPTH): as big as fits, keeping its shape */
  const a = Math.min(FIT, (FIT * DEPTH * w) / h)
  const b = (a * h) / w / DEPTH
  const u0 = 0.5 - a / 2, v0 = Math.min(1 - b - 0.04, Math.max(0.04, MID - b / 2))
  const quad = [apply(floor, u0, v0), apply(floor, u0 + a, v0), apply(floor, u0 + a, v0 + b), apply(floor, u0, v0 + b)]
  /* the element's box onto that quad: the square-to-quad map, with the box scaled into the square first */
  const m = squareTo(quad)
  el.style.transform = `matrix3d(${m[0] / w}, ${m[3] / w}, 0, ${m[6] / w}, ${m[1] / h}, ${m[4] / h}, 0, ${m[7] / h}, 0, 0, 1, 0, ${m[2]}, ${m[5]}, 0, 1)`
}

function twang(box: HTMLElement | null) {
  if (!box || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  box.querySelectorAll<SVGPathElement>('.ak-rope').forEach((r, i) => {
    const d = (i % 3 === 2 ? 5 : 3.5) * (i < 3 || i >= 9 ? 1 : 0.6)
    r.animate([{ translate: '0 0' }, { translate: `0 ${d}px` }, { translate: `0 ${-d * 0.6}px` }, { translate: `0 ${d * 0.3}px` }, { translate: '0 0' }], { duration: 520, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', delay: (i % 3) * 18 })
  })
  box.animate([{ translate: '0 0' }, { translate: '-3px 1px' }, { translate: '3px -1px' }, { translate: '-1.5px 0' }, { translate: '0 0' }], { duration: 300, easing: 'ease-out' })
}

export function Ring({ you, them, referee, bell = 'idle', foot, children }: {
  /** the student's corner: its name on the apron, and a line one hover away */
  you: { label: ReactNode; tip?: string }
  /** the opponent's corner: its name, tint and a line one hover away; `id` re-lights the corner when the opponent changes */
  them: { label: ReactNode; tint: string; id: string; tip?: string }
  /** Plux refereeing: its face stands at the back of the canvas, inside the ropes; its call floats over them */
  referee?: { call: string; mood?: MoodId }
  bell?: Bell
  /** under the apron, centred: the way in */
  foot?: ReactNode
  children: ReactNode
}) {
  const box = useRef<HTMLDivElement>(null)
  const flat = useRef<HTMLDivElement>(null)
  /* what stands on the canvas lies on it, at the ring's angle: laid again whenever the ring or the tape changes size */
  useLayoutEffect(() => {
    const ring = box.current, el = flat.current
    if (!ring || !el) return
    const lay = () => layFlat(el, ring.clientWidth, ring.clientHeight)
    lay()
    const ro = new ResizeObserver(lay)
    ro.observe(ring)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  /* the ropes take the clash a beat after the bell: when the two sides meet at the spine (CLASH) */
  useEffect(() => {
    if (bell !== 'go') return
    const t = setTimeout(() => twang(box.current), CLASH)
    return () => clearTimeout(t)
  }, [bell])
  const sides: [number[], number[], number, number][] = [[BL, BR, BACK_RISE, BACK_RISE], [BL, FL, BACK_RISE, FRONT_RISE], [BR, FR, BACK_RISE, FRONT_RISE], [FL, FR, FRONT_RISE, FRONT_RISE]]
  return (
    <div className="ak-ring-wrap" data-bell={bell} style={{ '--ak-them': them.tint, '--ak-back': BACK, '--ak-front': FL[1]! / 560, '--ak-apron': APRON / 560 } as CSSProperties}>
      <span className="ak-beam" aria-hidden="true" />
      <div ref={box} className="ak-ring">
        <span className="ak-ring-shadow" aria-hidden="true" />
        <svg className="ak-ring-floor" viewBox="0 0 1000 560" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <radialGradient id="ak-ring-light" cx="50%" cy="42%" r="58%">
              <stop offset="0%" className="ak-light-core" />
              <stop offset="100%" className="ak-light-edge" />
            </radialGradient>
            <linearGradient id="ak-apron-fall" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" className="ak-apron-top" />
              <stop offset="100%" className="ak-apron-low" />
            </linearGradient>
          </defs>
          <polygon className="ak-skirt" points={`${FL} ${FR} ${FR[0]! - 6} ${APRON} ${FL[0]! + 6} ${APRON}`} fill="url(#ak-apron-fall)" />
          <polygon className="ak-canvas" points={`${BL} ${BR} ${FR} ${FL}`} />
          <polygon className="ak-light" points={`${BL} ${BR} ${FR} ${FL}`} fill="url(#ak-ring-light)" />
          <path className="ak-canvas-rim" d={`M${FL} L${FR}`} vectorEffect="non-scaling-stroke" />
          {/* the canvas's own border, a little in from its edge */}
          <polygon className="ak-canvas-line" points="132 134 868 134 920 464 80 464" vectorEffect="non-scaling-stroke" />
        </svg>
        {referee && (
          <div className="ak-ring-ref" data-mood={referee.mood}>
            <span className="ak-ref-face"><Face mood={referee.mood ?? 'listening'} size={REF} tone="Paper" /></span>
          </div>
        )}
        <svg className="ak-ring-ropes" viewBox="0 0 1000 560" preserveAspectRatio="none" aria-hidden="true">
          {sides.map(([a, b, ra, rb], s) => ROPES.map((k) => (
            <path key={`${s}-${k}`} className="ak-rope" data-k={k} data-front={s === 3 ? '' : undefined} d={rope(a, b, ra * k, rb * k, s === 0 || s === 3 ? 4 : 2)} vectorEffect="non-scaling-stroke" />
          )))}
        </svg>
        <span className="ak-post is-back" style={pct(BL)} aria-hidden="true" />
        <span className="ak-post is-back" style={pct(BR)} aria-hidden="true" />
        <span className="ak-post is-front is-you" style={pct(FL)} aria-hidden="true" />
        <span key={them.id} className="ak-post is-front is-them" style={pct(FR)} aria-hidden="true" />
        <div className="ak-ring-floor-content"><div ref={flat} className="ak-ring-flat">{children}</div></div>
        {referee && <PluxThought text={referee.call} className="ak-ref-call" />}
        <div className="ak-apron">
          <span className="ak-apron-name is-you" data-tip={you.tip}>{you.label}</span>
          <span key={them.id} className="ak-apron-name is-them" data-tip={them.tip}>{them.label}</span>
        </div>
      </div>
      {foot && <div className="ak-ring-foot">{foot}</div>}
    </div>
  )
}
