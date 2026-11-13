/**
 * A card you can turn in the light. It wraps any card face: the face tilts toward the pointer, a warm foil slides
 * across it, a glare follows the light and a clear coat reflects two windows. Ported from the team's own card-pack
 * demo (NOTICE.md), with every moving layer moved by `transform` so a tilt never repaints the card.
 *
 * Pointer tilt only where a pointer can hover. On touch, press and hold the card and drag a finger over it.
 * Reduced motion: no tilt and no drift; the foil holds still in the middle.
 */
import { useEffect, useImperativeHandle, useRef, type CSSProperties, type ReactNode, type Ref } from 'react'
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
  foil = 'full',
  edge,
  active = true,
  drifts = true,
  className,
  style,
  ref
}: {
  children: ReactNode
  /** how much of the card is foil (see FOIL in ./foil) */
  foil?: Foil
  /** the colour of the card's edge, seen when it tilts */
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
  const handle = useRef<HoloHandle>({ lean: { rx: 0, ry: 0 } })
  useImperativeHandle(ref, () => handle.current, [])
  const live = useRef({ active, drifts })
  live.current = { active, drifts }

  useEffect(() => {
    const el = root.current
    const tl = tilt.current
    if (!el || !tl) return
    const reduce = still()
    const p = pose({ rx: 0, ry: 0, y: 0, z: 0 }, 0.5, 0.22)
    /* where the pointer is, 0..1 each way, and whether it is lifting the card */
    const at = { hx: 0.5, hy: 0.5, on: false, until: 0 }
    let t = 0
    let since = 0
    let wasActive = false
    let hold = 0
    let held = false
    let painted = ''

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
      }, HOLD_MS)
    }
    const up = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') return
      clearTimeout(hold)
      if (held) at.until = t + LINGER
      held = false
      at.on = false
    }
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerleave', leave)
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)

    const off = onTick((dt) => {
      t += dt
      const { active: on, drifts: free } = live.current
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
      stepAll(Object.values(p), dt)
      const lean = handle.current.lean
      const rx = p.rx.x + lean.rx
      const ry = p.ry.x + lean.ry
      tl.style.transform = `translate3d(0, ${p.y.x.toFixed(2)}px, ${p.z.x.toFixed(2)}px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`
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
    <div ref={root} className={cx('hc', className)} data-foil={foil} style={{ ...style, ...(edge ? { '--hc-edge': edge } : null) } as CSSProperties}>
      <div ref={tilt} className="hc-tilt">
        <i className="hc-slab" aria-hidden="true" />
        <i className="hc-slab" aria-hidden="true" />
        <i className="hc-slab" aria-hidden="true" />
        <div className="hc-face">
          {children}
          <span className="hc-holo" aria-hidden="true">
            <i />
          </span>
          <span className="hc-glit" aria-hidden="true">
            <i />
          </span>
          <span className="hc-glare" aria-hidden="true">
            <i />
          </span>
          <span className="hc-glaze" aria-hidden="true">
            <i />
            <b>
              <i />
            </b>
          </span>
        </div>
      </div>
    </div>
  )
}
