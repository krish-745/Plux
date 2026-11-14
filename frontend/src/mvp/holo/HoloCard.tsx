/**
 * A card you can turn in the light, and turn over. It wraps any card face: the face tilts toward the pointer, a warm
 * foil slides across it, a glare follows the light and a clear coat reflects two windows. Ported from the team's own
 * card-pack demo (NOTICE.md), with every moving layer moved by `transform` so a tilt never repaints the card.
 *
 * The foil sits under the face's content, not over it: the face's own fill is lifted onto a layer at the bottom, the
 * foil shines on that, and the text and art stay solid on top. Only the clear coat goes over everything.
 *
 * Pointer tilt only where a pointer can hover. On touch, press and hold the card and drag a finger over it.
 * Reduced motion: no tilt and no drift; the foil holds still in the middle, and a turn is a cut, not a spin.
 */
import { useEffect, useImperativeHandle, useLayoutEffect, useRef, type CSSProperties, type ReactNode, type Ref } from 'react'
import { cx } from '@/base/cx'
import { LIFT_Y, LIFT_Z, LINGER, drift, foilAt, foilIn, hoverTilt, type Foil } from './foil'
import { onTick, pose, stepAll } from './spring'

export interface HoloHandle {
  /** extra lean from outside, in degrees, e.g. a card in flight leaning with its speed. Read every frame. */
  lean: { rx: number; ry: number }
}

const HOLD_MS = 180
const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
const canHover = () => typeof matchMedia !== 'undefined' && matchMedia('(hover: hover)').matches

export default function HoloCard({
  children,
  back,
  flipped = false,
  foil = 'full',
  edge,
  active = true,
  drifts = true,
  className,
  style,
  ref
}: {
  /** the front of the card */
  children: ReactNode
  /** the back of the card, shown when `flipped` */
  back?: ReactNode
  /** turned over to its back, on the card's own spring */
  flipped?: boolean
  /** how much of the card is foil (see FOIL in ./foil) */
  foil?: Foil
  /** the colour of the card's edge, seen when it tilts or turns */
  edge?: string
  /** off while the card is in flight: no tilt from the pointer, and the foil eases in only once it turns on */
  active?: boolean
  /** a resting card drifts a little for its first few seconds, as if held */
  drifts?: boolean
  className?: string
  style?: CSSProperties
  ref?: Ref<HoloHandle>
}) {
  const root = useRef<HTMLDivElement>(null)
  const tilt = useRef<HTMLDivElement>(null)
  const turn = useRef<HTMLDivElement>(null)
  const handle = useRef<HoloHandle>({ lean: { rx: 0, ry: 0 } })
  useImperativeHandle(ref, () => handle.current, [])
  const live = useRef({ active, drifts, flipped })
  live.current = { active, drifts, flipped }

  /* each side's own fill goes under the foil: read it off the face's root, then clear it there */
  useLayoutEffect(() => {
    for (const side of root.current?.querySelectorAll<HTMLElement>('.hc-face') ?? []) lift(side)
  })

  useEffect(() => {
    const el = root.current
    const tl = tilt.current
    const tn = turn.current
    if (!el || !tl || !tn) return
    const reduce = still()
    const p = pose({ rx: 0, ry: 0, y: 0, z: 0 }, 0.5, 0.22)
    /* the turn is timed, not sprung: over in 400ms, back in 250ms, on one ease-out curve. Reduced motion never turns
       (the sides cross-fade in CSS instead). */
    const tw = { from: 0, to: live.current.flipped && !reduce ? 180 : 0, x: live.current.flipped && !reduce ? 180 : 0, t: 1, dur: 0.4 }
    /* where the pointer is, 0..1 each way, and whether it is lifting the card */
    const at = { hx: 0.5, hy: 0.5, on: false, until: 0 }
    let t = 0
    let since = 0
    let wasActive = false
    let hold = 0
    let held = false
    let painted = ''
    let turned = ''

    function point(e: PointerEvent) {
      const r = el!.getBoundingClientRect()
      if (!r.width) return
      at.hx = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width))
      at.hy = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))
    }
    const move = (e: PointerEvent) => {
      if (e.pointerType === 'touch') {
        if (held) point(e)
        return
      }
      if (!canHover()) return
      point(e)
      at.on = true
    }
    const leave = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') at.on = false
    }
    /* touch: a press held still for a moment picks the card up; then the finger tilts it */
    const down = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') return
      clearTimeout(hold)
      hold = window.setTimeout(() => {
        held = true
        at.on = true
        point(e)
        el.setPointerCapture?.(e.pointerId)
        el.dataset.held = ''
      }, HOLD_MS)
    }
    const up = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') return
      clearTimeout(hold)
      if (held) at.until = t + LINGER
      held = false
      at.on = false
      /* the click that follows a hold is not a tap on the card */
      setTimeout(() => delete el.dataset.held, 0)
    }
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerleave', leave)
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)

    const off = onTick((dt) => {
      t += dt
      const { active: on, drifts: free, flipped: over } = live.current
      if (on && !wasActive) since = 0
      wasActive = on
      if (on) since += dt
      const lifted = on && !reduce && (at.on || t < at.until)
      if (lifted) {
        const h = hoverTilt(at.hx, at.hy)
        p.rx.to = h.rx
        p.ry.to = h.ry
        p.y.to = LIFT_Y
        p.z.to = LIFT_Z
      } else {
        const d = on && free && !reduce ? drift(t * 0.8, since) : { y: 0, rx: 0, ry: 0 }
        p.rx.to = d.rx
        p.ry.to = d.ry
        p.y.to = d.y
        p.z.to = 0
      }
      const goal = over && !reduce ? 180 : 0
      if (goal !== tw.to) Object.assign(tw, { from: tw.x, to: goal, t: 0, dur: goal ? TURN_OVER : TURN_BACK })
      if (tw.t < 1) {
        tw.t = Math.min(1, tw.t + dt / tw.dur)
        tw.x = tw.from + (tw.to - tw.from) * TURN_EASE(tw.t)
      }
      stepAll(Object.values(p), dt)
      const lean = handle.current.lean
      const rx = p.rx.x + lean.rx
      const ry = p.ry.x + lean.ry
      tl.style.transform = `translate3d(0, ${p.y.x.toFixed(2)}px, ${p.z.x.toFixed(2)}px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`
      const tk = tw.x.toFixed(2)
      if (tk !== turned) {
        turned = tk
        /* turn about the middle of the card's thickness, so it spins in place */
        tn.style.transform = `translateZ(-3px) rotateY(${tk}deg) translateZ(3px)`
      }
      /* the foil eases in once the card is down, then follows the tilt. Painted only when it changes. */
      const a = on ? (reduce ? 1 : foilIn(since)) : 0
      const f = reduce ? { px: 50, py: 50, hyp: 0 } : foilAt(rx, ry, a)
      const key = `${f.px.toFixed(1)} ${f.py.toFixed(1)} ${f.hyp.toFixed(3)} ${a.toFixed(2)}`
      if (key !== painted) {
        painted = key
        el.style.setProperty('--px', f.px.toFixed(1))
        el.style.setProperty('--py', f.py.toFixed(1))
        el.style.setProperty('--hyp', f.hyp.toFixed(3))
        el.style.setProperty('--foil', a.toFixed(2))
      }
    })
    return () => {
      off()
      clearTimeout(hold)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerleave', leave)
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', up)
    }
  }, [])

  return (
    <div ref={root} className={cx('hc', className)} data-foil={foil} data-still={still() ? '' : undefined} data-flipped={flipped ? '' : undefined} style={{ ...style, ...(edge ? { '--hc-edge': edge } : null) } as CSSProperties}>
      <div ref={tilt} className="hc-tilt">
        <div ref={turn} className="hc-turn">
          <i className="hc-slab" aria-hidden="true" />
          <i className="hc-slab" aria-hidden="true" />
          <i className="hc-slab" aria-hidden="true" />
          <Side className="hc-front" hidden={!!back && flipped}>
            {children}
          </Side>
          {back && (
            <Side className="hc-back" hidden={!flipped}>
              {back}
            </Side>
          )}
        </div>
      </div>
    </div>
  )
}

/** one side: its fill, the foil on the fill, the content, and the clear coat over all of it */
function Side({ children, className, hidden }: { children: ReactNode; className: string; hidden: boolean }) {
  return (
    <div className={cx('hc-face', className)} aria-hidden={hidden || undefined} inert={hidden || undefined}>
      <span className="hc-fill" aria-hidden="true" />
      <span className="hc-holo" aria-hidden="true">
        <i />
      </span>
      <span className="hc-glit" aria-hidden="true">
        <i />
      </span>
      <span className="hc-glare" aria-hidden="true">
        <i />
      </span>
      <div className="hc-body">{children}</div>
      <span className="hc-glaze" aria-hidden="true">
        <i />
        <b>
          <i />
        </b>
      </span>
    </div>
  )
}

/** copies the fill of a side's content onto the layer under the foil, and clears it on the content */
function lift(side: HTMLElement) {
  const face = side.querySelector<HTMLElement>(':scope > .hc-body > *')
  if (!face) return
  delete side.dataset.lifted
  const cs = getComputedStyle(face)
  side.style.setProperty('--hc-fill-c', cs.backgroundColor)
  side.style.setProperty('--hc-fill-i', cs.backgroundImage)
  side.dataset.lifted = ''
}

/* ── the turn's timing ── */
const TURN_OVER = 0.4
const TURN_BACK = 0.25
const TURN_EASE = bezier(0.22, 1, 0.36, 1)

/** CSS's cubic-bezier(x1, y1, x2, y2) as a function of progress, solved for x by Newton's method then bisection */
function bezier(x1: number, y1: number, x2: number, y2: number) {
  const at = (a: number, b: number, s: number) => 3 * a * (1 - s) ** 2 * s + 3 * b * (1 - s) * s * s + s * s * s
  const slope = (a: number, b: number, s: number) => 3 * a * (1 - s) ** 2 + 6 * (b - a) * (1 - s) * s + 3 * (1 - b) * s * s
  return (x: number) => {
    if (x <= 0 || x >= 1) return x <= 0 ? 0 : 1
    let s = x
    for (let i = 0; i < 6; i++) {
      const d = slope(x1, x2, s)
      if (Math.abs(d) < 1e-6) break
      s -= (at(x1, x2, s) - x) / d
    }
    if (s < 0 || s > 1 || Math.abs(at(x1, x2, s) - x) > 1e-4) {
      let [lo, hi] = [0, 1]
      for (let i = 0; i < 30; i++) (at(x1, x2, (s = (lo + hi) / 2)) < x ? (lo = s) : (hi = s))
    }
    return at(y1, y2, s)
  }
}
