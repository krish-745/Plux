/**
 * The card's drawing lifts off its face (H6), as the art does in the team's own card-pack demo: a perspective box, the
 * drawing in layers at different depths, and a soft contact shadow on the face that grows as they lift. It lifts on
 * hover (only where a pointer can hover) and on keyboard focus, and the layers follow the pointer across the card, so
 * the drawing shows parallax against the face. On the open card it is always lifted and follows the card's own tilt.
 *
 * Only transform and opacity move. Reduced motion: no lift, the drawing only brightens a little.
 *
 * `<HoloDepth back={…} front={…} />` takes any layers; `<ChalkDepth …/>` is the helper for a skill card's ChalkArt,
 * split into its base (back) and the one piece it picks out (front). Every drawing in ChalkArt's ART has that piece,
 * so every one splits.
 */
import { useEffect, type ComponentProps, type ReactNode } from 'react'
import { cx } from '@/base/cx'
import ChalkArt from '../ChalkArt'

/** `shadow`: the drawing's own silhouette, blurred onto the face, so it falls under the strokes and never inside a
 * hollow shape. Without one, a soft oval. */
export default function HoloDepth({ back, front, shadow, className }: { back: ReactNode; front?: ReactNode; shadow?: ReactNode; className?: string }) {
  useEffect(follow, [])
  return (
    <span className={cx('hd', className)} aria-hidden="true">
      <span className="hd-stage">
        <span className={cx('hd-shadow', { solid: !shadow })}>{shadow}</span>
        <span className="hd-glow" />
        <span className="hd-l hd-back">{back}</span>
        {front && <span className="hd-l hd-front">{front}</span>}
      </span>
    </span>
  )
}

/** A skill card's ChalkArt, in two layers. Takes ChalkArt's own props. */
export function ChalkDepth({ className, ...art }: Omit<ComponentProps<typeof ChalkArt>, 'layer'>) {
  return <HoloDepth className={className} back={<ChalkArt {...art} layer="back" />} front={<ChalkArt {...art} layer="front" />} shadow={<ChalkArt {...art} draw={false} />} />
}

/* ── the pointer: one listener for the whole page, writing --hx/--hy (-1 to 1) on the card under it ── */
let users = 0
let off: (() => void) | null = null

function follow() {
  if (++users === 1 && typeof matchMedia !== 'undefined' && matchMedia('(hover: hover)').matches) off = listen()
  return () => {
    if (--users === 0) off?.(), (off = null)
  }
}

function listen() {
  let card: HTMLElement | null = null
  let at: [number, number] | null = null
  let frame = 0
  const clear = (el: HTMLElement | null) => el && (el.style.removeProperty('--hx'), el.style.removeProperty('--hy'))
  const paint = () => {
    frame = 0
    if (!card || !at) return
    const r = card.getBoundingClientRect()
    const k = (n: number) => Math.max(-1, Math.min(1, n * 2 - 1)).toFixed(3)
    card.style.setProperty('--hx', k((at[0] - r.left) / r.width))
    card.style.setProperty('--hy', k((at[1] - r.top) / r.height))
  }
  const move = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse') return
    /* the open card follows its own tilt instead */
    const el = (e.target as Element).closest?.('.mv-cf') as HTMLElement | null
    const next = el && !el.closest('.hc-layer') && el.querySelector('.hd') ? el : null
    if (next !== card) clear(card), (card = next)
    at = [e.clientX, e.clientY]
    if (card && !frame) frame = requestAnimationFrame(paint)
  }
  const leave = () => (clear(card), (card = null))
  addEventListener('pointermove', move, { passive: true })
  document.documentElement.addEventListener('pointerleave', leave)
  return () => {
    removeEventListener('pointermove', move)
    document.documentElement.removeEventListener('pointerleave', leave)
    cancelAnimationFrame(frame)
    leave()
  }
}
