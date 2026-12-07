'use client'
/**
 * Develop: the Night desk's one signature move. When something becomes true (today's card arrives, a card is
 * proven), it develops out of the desk like toner settling on a copy: a grid of ASCII cells covers it, and each
 * cell thins from dense to light and clears in an ordered-dither sequence that runs outward from the centre.
 * A little toner dust drifts off the top edge as it lands.
 *
 * One authored moment, not decoration: use it on the moment that matters on a screen, not on every card.
 * It runs only in the desk look, only once per `id`, and reduced motion shows the content at once.
 * Timing: 620 ms on an exponential ease-out, so the content is readable from about 300 ms.
 */
import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { look } from './look'

const RAMP = '@%#*+=-:·. '
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => v / 16)
const CW = 9
const CH = 13
const MS = 620
const ran = new Set<string>()

const easeOut = (u: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, u)), 4)

export default function Develop({ id, children, className, bg = '#15110d', ink = '#f6f0e4', force }: { id: string; children: ReactNode; className?: string; bg?: string; ink?: string; force?: boolean }) {
  const host = useRef<HTMLDivElement>(null)
  const cv = useRef<HTMLCanvasElement>(null)

  /* Layout effect: the canvas must cover the content before the first paint, or it flashes. */
  useLayoutEffect(() => {
    const el = host.current
    const c = cv.current
    if (!el || !c) return
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    if ((!force && (look.look !== 'desk' || ran.has(id))) || reduced) {
      c.style.display = 'none'
      return
    }
    ran.add(id)
    c.style.display = ''
    const r = el.getBoundingClientRect()
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const W = Math.ceil(r.width)
    const H = Math.ceil(r.height)
    c.width = W * dpr
    c.height = H * dpr
    const g = c.getContext('2d')
    if (!g) return
    g.scale(dpr, dpr)
    g.font = `700 11px Allo, ui-sans-serif, sans-serif`
    g.textAlign = 'center'
    g.textBaseline = 'middle'

    /* Each cell's moment: mostly distance from the centre, broken up by a 4x4 Bayer matrix so it reads as dither. */
    const cols = Math.ceil(W / CW)
    const rows = Math.ceil(H / CH)
    const at: number[] = []
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++) {
        const dx = (i + 0.5) / cols - 0.5
        const dy = (j + 0.5) / rows - 0.5
        const radial = Math.min(1, Math.hypot(dx, dy * 0.8) * 1.6)
        at.push(radial * 0.62 + BAYER[(j % 4) * 4 + (i % 4)]! * 0.38)
      }
    const dust = Array.from({ length: 16 }, (_, k) => ({ x: ((k * 37) % 100) / 100, v: 0.6 + ((k * 13) % 7) / 10, ch: k % 3 ? '·' : '.' }))

    const t0 = performance.now()
    let raf = 0
    const frame = (now: number) => {
      const u = (now - t0) / MS
      const p = easeOut(u) * 1.15 // runs a touch past 1 so the last cells clear before the end
      g.clearRect(0, 0, W, H)
      for (let j = 0; j < rows; j++)
        for (let i = 0; i < cols; i++) {
          const left = at[j * cols + i]! - p // >0: not developed yet
          if (left <= 0) continue
          g.globalAlpha = 1
          g.fillStyle = bg
          g.fillRect(i * CW, j * CH, CW, CH)
          const ch = RAMP[Math.min(RAMP.length - 1, Math.floor((1 - Math.min(1, left * 2.2)) * (RAMP.length - 1)))]!
          g.fillStyle = ink
          g.globalAlpha = 0.25 + Math.min(1, left * 2) * 0.55
          g.fillText(ch, i * CW + CW / 2, j * CH + CH / 2)
        }
      /* Toner dust: lifts off the top edge in the last half, fading as it rises. */
      if (u > 0.45) {
        const d = Math.min(1, (u - 0.45) / 0.55)
        g.fillStyle = ink
        for (const s of dust) {
          g.globalAlpha = (1 - d) * 0.5
          g.fillText(s.ch, s.x * W, 12 - d * 10 * s.v)
        }
      }
      if (u < 1) raf = requestAnimationFrame(frame)
      else c.style.display = 'none'
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [id, bg, ink, force])

  return (
    <div ref={host} className={`develop${className ? ` ${className}` : ''}`}>
      {children}
      <canvas ref={cv} className="develop-c" aria-hidden="true" style={{ display: 'none' }} />
    </div>
  )
}
