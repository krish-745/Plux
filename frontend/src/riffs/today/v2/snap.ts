/**
 * Two resting places on Today: the hero (the wheel and the step) and the three columns. A scroll down from the hero, or
 * up from the top of the columns, glides to the other one and settles there; past the top of the columns the page
 * scrolls as usual. A trackpad's momentum after a glide is swallowed until it stops, so one flick never lands twice.
 * Reduced motion jumps. Only the window scrolls here (the agent sidebar's inner scroller is left alone).
 */
import { useEffect, type RefObject } from 'react'

const GLIDE = 720
/* ease-in-out with a soft landing: quick through the middle, slow into the stop (cubic-bezier(0.65, 0, 0.35, 1)) */
const glideEase = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2)
/* the fixed header's height: the columns stop just under it */
const UNDER_BAR = 88

export function useSnap(cols: RefObject<HTMLElement | null>, run: number) {
  useEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    let raf = 0
    let gliding = false
    let quietUntil = 0
    let lastWheel = 0
    const colsY = () => (cols.current ? Math.max(0, cols.current.getBoundingClientRect().top + scrollY - UNDER_BAR) : 0)
    const glide = (to: number) => {
      cancelAnimationFrame(raf)
      if (reduce) return void scrollTo(0, to)
      const from = scrollY
      const t0 = performance.now()
      gliding = true
      const step = (now: number) => {
        const k = Math.min(1, (now - t0) / GLIDE)
        scrollTo(0, from + (to - from) * glideEase(k))
        if (k < 1) raf = requestAnimationFrame(step)
        else gliding = false
      }
      raf = requestAnimationFrame(step)
    }
    /** Where a push in this direction should go, or null to let the page scroll on its own. */
    const target = (down: boolean) => {
      const c = colsY()
      if (c < 40) return null
      const y = scrollY
      if (down && y < c - 4) return c
      if (!down && y > 4 && y <= c + 4) return 0
      return null
    }
    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || Math.abs(e.deltaY) < Math.abs(e.deltaX) || e.deltaY === 0) return
      const now = performance.now()
      const gap = now - lastWheel
      lastWheel = now
      /* swallow the rest of a flick: anything during a glide, and the momentum tail after it until a 160 ms pause */
      if (gliding || (now < quietUntil && gap < 160)) {
        e.preventDefault()
        quietUntil = now + 160
        return
      }
      const to = target(e.deltaY > 0)
      if (to === null) return
      e.preventDefault()
      quietUntil = now + GLIDE + 160
      glide(to)
    }
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select, [contenteditable]')) return
      const down = e.key === 'PageDown' || e.key === 'ArrowDown' || (e.key === ' ' && !e.shiftKey)
      const up = e.key === 'PageUp' || e.key === 'ArrowUp' || (e.key === ' ' && e.shiftKey)
      if (!down && !up) return
      if ((e.target as HTMLElement).closest('button, [role="tab"]') && e.key === ' ') return
      const to = target(down)
      if (to === null) return
      e.preventDefault()
      glide(to)
    }
    addEventListener('wheel', onWheel, { passive: false })
    addEventListener('keydown', onKey)
    return () => {
      cancelAnimationFrame(raf)
      removeEventListener('wheel', onWheel)
      removeEventListener('keydown', onKey)
    }
  }, [cols, run])
}
