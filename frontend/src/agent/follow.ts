import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
/**
 * Who owns the sidebar's scroll (after "Designing the scroll", Chloé Maillot). The log follows new content until the
 * reader makes a real gesture upward; it follows again once they are back within one line of the end. A `scroll`
 * event is only ever a measurement: our own glide fires it too, so it can reattach but never detach.
 *
 *   DETACH_ON   wheel up, touch, PageUp / ArrowUp / Home / Shift+Space, a press on the scrollbar
 *   BOTTOM_BAND one line of the log's text
 *   REATTACH_ON entering the band
 *   FOLLOW      a glide that re-aims at the current end on every frame
 *   JUMP_PILL   only when something landed out of view
 */

/** Keys that move a scroller up. Space only with Shift: plain Space reads on, down. */
const UP_KEYS = new Set(['PageUp', 'ArrowUp', 'Home'])

export type Gesture = { type: 'wheel'; deltaY: number } | { type: 'touchmove' } | { type: 'keydown'; key: string; shiftKey?: boolean } | { type: 'scrollbar' }

/** Whether a human gesture takes the scroll from the follow. Leaving is decided by intent, never by distance. */
export function detaches(g: Gesture): boolean {
  if (g.type === 'wheel') return g.deltaY < 0
  if (g.type === 'touchmove' || g.type === 'scrollbar') return true
  return UP_KEYS.has(g.key) || (g.key === ' ' && !!g.shiftKey)
}

/** Within `band` px of the end counts as the end (scrollTop is fractional on dense screens, so never 0 px). */
export function atBottom(m: { scrollTop: number; scrollHeight: number; clientHeight: number }, band: number): boolean {
  return m.scrollHeight - m.clientHeight - m.scrollTop <= band
}

/** One frame of the follow: a share of the way to wherever the end is now. Lands exactly once it is under a pixel. */
export function glide(pos: number, end: number, k = 0.28): number {
  const d = end - pos
  return Math.abs(d) < 1 ? end : pos + d * k
}

/** "Designing the wait": below 4 s the step's name is enough; from there the honest number is how long it has been. */
export const ELAPSED_AFTER = 4000
export function elapsedLabel(ms: number): string {
  return ms < ELAPSED_AFTER ? '' : `${Math.floor(ms / 1000)} s`
}

/**
 * The same rules for a plain scroller that isn't an assistant-ui thread (a call's transcript, a room's stage). Put
 * `ref` on the scroller; every direct child is watched for growth. While following, a glide re-aims at the end each
 * frame; a gesture up hands the scroll to the reader; back within one line of the end, it follows again. `behind`
 * is true only when something landed below the reader since they left, for a jump pill that says what arrived.
 */
export function useFollowEnd<T extends HTMLElement>(dep?: unknown) {
  const [el, setEl] = useState<T | null>(null)
  const [behind, setBehind] = useState(false)
  const following = useRef(true)
  const raf = useRef(0)

  const follow = useCallback(() => {
    if (!el) return
    cancelAnimationFrame(raf.current)
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    const step = () => {
      if (!following.current) return
      const end = el.scrollHeight - el.clientHeight
      const next = reduced ? end : glide(el.scrollTop, end)
      el.scrollTop = next
      if (Math.abs(end - el.scrollTop) >= 1) raf.current = requestAnimationFrame(step)
    }
    step()
  }, [el])

  const grew = useCallback(() => {
    if (following.current) follow()
    else if (el && !atBottom(el, band(el))) setBehind(true)
  }, [el, follow])

  useEffect(() => {
    if (!el) return
    const take = (g: Gesture) => {
      if (!detaches(g)) return
      following.current = false
      cancelAnimationFrame(raf.current)
    }
    const wheel = (e: WheelEvent) => take({ type: 'wheel', deltaY: e.deltaY })
    const touch = () => take({ type: 'touchmove' })
    const key = (e: KeyboardEvent) => take({ type: 'keydown', key: e.key, shiftKey: e.shiftKey })
    const press = (e: PointerEvent) => e.target === el && take({ type: 'scrollbar' })
    /* A measurement only: it can bring the follow back, never take it away. */
    const scroll = () => {
      if (following.current || !atBottom(el, band(el))) return
      following.current = true
      setBehind(false)
    }
    el.addEventListener('wheel', wheel, { passive: true })
    el.addEventListener('touchmove', touch, { passive: true })
    el.addEventListener('keydown', key)
    el.addEventListener('pointerdown', press)
    el.addEventListener('scroll', scroll, { passive: true })
    return () => {
      el.removeEventListener('wheel', wheel)
      el.removeEventListener('touchmove', touch)
      el.removeEventListener('keydown', key)
      el.removeEventListener('pointerdown', press)
      el.removeEventListener('scroll', scroll)
      cancelAnimationFrame(raf.current)
    }
  }, [el])

  /* Growth from anywhere (a streamed word, a new line), not only when `dep` changes. */
  useEffect(() => {
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(grew)
    for (const c of Array.from(el.children)) ro.observe(c)
    return () => ro.disconnect()
  }, [el, grew, dep])

  useLayoutEffect(grew, [dep]) // eslint-disable-line react-hooks/exhaustive-deps

  const jump = useCallback(() => {
    following.current = true
    setBehind(false)
    follow()
  }, [follow])

  return { ref: setEl, behind, jump }
}

/** One line of the scroller's own text. */
function band(el: HTMLElement): number {
  return parseFloat(getComputedStyle(el).lineHeight) || 22
}
