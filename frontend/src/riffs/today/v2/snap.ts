/**
 * Two resting places on Today: the hero (the wheel and the step) and the three columns. A scroll down from the hero, or
 * up from the top of the columns, glides to the other one and settles there; past the top of the columns the page
 * scrolls as usual. A trackpad's momentum after a glide is swallowed for a fixed moment, so one flick never lands twice
 * and the page never goes dead under a long one.
 * Reduced motion jumps. Only the window scrolls here (the agent sidebar's inner scroller is left alone).
 *
 * Nothing is measured on a scroll (5 Dec): where the columns rest is worked out when the page changes size, and a
 * scroll only does arithmetic. The hero's fade is written on the hero alone: a custom property on the page's wrapper
 * restyled every element under it on every scroll event, and Plux's cut then forced that style pass mid-frame.
 */
import { useEffect, type RefObject } from 'react'
import { inOverlay } from '@/base/overlay'

const GLIDE = 720
/* ease-in-out with a soft landing: quick through the middle, slow into the stop (cubic-bezier(0.65, 0, 0.35, 1)) */
const glideEase = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2)
/* the fixed header's height: the columns centre in the room under it */
const UNDER_BAR = 88
/* the room kept under the page for the prompt bar (the shell's bottom padding): the columns centre above it */
const OVER_DOCK = 120

export function useSnap(cols: RefObject<HTMLElement | null>, run: number) {
  useEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    let raf = 0
    let gliding = false
    let quietUntil = 0
    let lastWheel = 0
    /** the columns' resting place: their content centred in the room under the header (top-aligned when it's taller) */
    const measure = () => {
      const el = cols.current
      if (!el) return 0
      /* measure the content, not the section: the section is a screen tall and centres its columns itself */
      const kids = [...el.children].map((c) => c.getBoundingClientRect())
      if (!kids.length) return 0
      const top = Math.min(...kids.map((r) => r.top))
      const tall = Math.max(...kids.map((r) => r.bottom)) - top
      const room = innerHeight - UNDER_BAR - OVER_DOCK
      return Math.max(0, top + scrollY - UNDER_BAR - Math.max(0, (room - tall) / 2))
    }
    /* measured when something changes size (the page, the columns, the window), at most once a frame */
    let restY = 0
    let dirty = true
    const colsY = () => {
      if (dirty) (restY = measure()), (dirty = false)
      return restY
    }
    const ro = new ResizeObserver(() => {
      dirty = true
      onScroll()
    })
    if (cols.current) ro.observe(cols.current)
    if (cols.current?.parentElement) ro.observe(cols.current.parentElement)
    ro.observe(document.documentElement)
    const onResize = () => void (dirty = true)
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
      if (inOverlay(e)) return
      if (e.ctrlKey || Math.abs(e.deltaY) < Math.abs(e.deltaX) || e.deltaY === 0) return
      const now = performance.now()
      /* a gesture starts after a pause: only its first tick may glide, so a long scroll is never caught halfway */
      const fresh = now - lastWheel > 200
      lastWheel = now
      /* during a glide, and for a fixed moment after it, the flick that started it is swallowed. The moment never
         grows: extending it with every tick made a trackpad's momentum hold the page still for a second or two */
      if (gliding || now < quietUntil) return void e.preventDefault()
      if (!fresh) return
      const to = target(e.deltaY > 0)
      if (to === null) return
      e.preventDefault()
      quietUntil = now + GLIDE + 250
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
    /* the hero fades as the columns come to rest, so its tail never sits under the header beside them */
    let away = ''
    const onScroll = () => {
      const c = colsY()
      const k = c < 40 ? 0 : Math.min(1, Math.max(0, (scrollY - c * 0.35) / (c * 0.6)))
      const v = k.toFixed(3)
      if (v === away) return
      away = v
      const hero = cols.current?.parentElement?.querySelector<HTMLElement>('.td-hero')
      if (!hero) return
      hero.style.opacity = k ? String(1 - k) : ''
      hero.style.scale = k ? String(1 - k * 0.03) : ''
      hero.style.pointerEvents = k >= 1 ? 'none' : ''
    }
    onScroll()
    addEventListener('scroll', onScroll, { passive: true })
    addEventListener('resize', onResize)
    addEventListener('wheel', onWheel, { passive: false })
    addEventListener('keydown', onKey)
    return () => {
      cancelAnimationFrame(raf)
      ro.disconnect()
      removeEventListener('resize', onResize)
      removeEventListener('wheel', onWheel)
      removeEventListener('keydown', onKey)
      removeEventListener('scroll', onScroll)
    }
  }, [cols, run])
}
