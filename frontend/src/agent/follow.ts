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
