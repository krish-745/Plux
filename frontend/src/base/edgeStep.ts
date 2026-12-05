/**
 * Scroll a page all the way, then step (the lead's ask, 4 Dec: "make sure I can scroll through fully THEN it goes to
 * the next"). The wires' Trail stepped a distance on every wheel flick, so a long distance could never be read. Here a
 * page scrolls as usual; only a flick past its very end (or above its very top), after it has rested there a moment,
 * steps to the next place. Nothing is pulled or watched: the step itself is the motion (the screen zooms out or in).
 *
 * After a step the wheel's leftover (the tail of the flick, a trackpad's momentum) is swallowed until it goes quiet,
 * so it never scrolls the page you just landed on. The hush is module-level: it outlives the remount a step causes.
 */
import { useEffect, useRef } from 'react'

export const STEP = { armMs: 300, edge: 4, need: 160, decay: 240, hush: 700, hushCap: 1600, letGo: 320 }
export type StepDir = 'next' | 'prev'

/** Which end of the page the reader is at: the end wins on a page too short to scroll. */
export function edgeOf(scrollY: number, viewH: number, docH: number): StepDir | null {
  if (scrollY + viewH >= docH - STEP.edge) return 'next'
  if (scrollY <= STEP.edge) return 'prev'
  return null
}

let hushUntil = 0
let hushCap = 0
/** true while a step's leftover wheel should be swallowed; each wheel inside it extends it, up to the cap */
export function hushed(now: number) {
  if (now >= hushUntil) return false
  hushUntil = Math.min(hushCap, Math.max(hushUntil, now + STEP.letGo))
  return true
}
export function hush(now: number) {
  hushUntil = now + STEP.hush
  hushCap = now + STEP.hushCap
}

/** Gather a flick past the edge: deltas add up while they keep coming, and reset after a pause. */
export function gather(acc: number, last: number, now: number, dy: number) {
  return (now - last > STEP.decay ? 0 : acc) + Math.abs(dy)
}

export interface EdgeStepOptions {
  enabled?: boolean
  hasNext: boolean
  hasPrev: boolean
  step: (dir: StepDir) => void
  /** re-arm when the place changes */
  key?: unknown
}

export function useEdgeStep({ enabled = true, hasNext, hasPrev, step, key }: EdgeStepOptions) {
  const cb = useRef({ step, hasNext, hasPrev, enabled })
  cb.current = { step, hasNext, hasPrev, enabled }
  useEffect(() => {
    let acc = 0
    let last = 0
    let since = 0
    let sinceAt: StepDir | null = null
    const at = () => edgeOf(scrollY, innerHeight, document.documentElement.scrollHeight)
    const onWheel = (e: WheelEvent) => {
      const now = performance.now()
      if (hushed(now)) return e.preventDefault()
      if (!cb.current.enabled || e.ctrlKey || Math.abs(e.deltaY) < Math.abs(e.deltaX) || e.deltaY === 0) return
      if ((e.target as HTMLElement | null)?.closest?.('[role="dialog"], .ui-sheet')) return
      const want: StepDir = e.deltaY > 0 ? 'next' : 'prev'
      const here = at()
      if (here !== sinceAt) (sinceAt = here), (since = here ? now : 0)
      if (here !== want || !(want === 'next' ? cb.current.hasNext : cb.current.hasPrev)) return void (acc = 0)
      if (now - since < STEP.armMs) return void (acc = 0)
      e.preventDefault()
      acc = gather(acc, last, now, e.deltaY)
      last = now
      if (acc < STEP.need) return
      acc = 0
      hush(now)
      cb.current.step(want)
    }
    const onScroll = () => {
      const here = at()
      if (here !== sinceAt) (sinceAt = here), (since = here ? performance.now() : 0)
    }
    onScroll()
    addEventListener('wheel', onWheel, { passive: false })
    addEventListener('scroll', onScroll, { passive: true })
    return () => {
      removeEventListener('wheel', onWheel)
      removeEventListener('scroll', onScroll)
    }
  }, [key])
}
