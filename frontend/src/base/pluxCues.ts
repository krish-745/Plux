'use client'
/**
 * The bar's Plux reacting to what the student does on a place (lead, 5 Dec: use all of its states, not one resting
 * face). A place names the moments; moods.ts says what each looks like; TopBar's one mascot plays it (theme.cue).
 * Everything here runs in effects, so a kept place that is hidden (React's Activity) stops cueing until it is shown.
 */
import { useEffect } from 'react'
import { subscribe } from 'valtio/vanilla'
import type { MoodId } from './moods'
import { feel, rest } from './theme'

type Op = [op: string, path: (string | symbol)[], value: unknown, prev: unknown]

/** react to a valtio store's changes: `cue` reads one change and names the mood it earns, or nothing */
export function usePluxCues(store: object, cue: (path: string[], value: unknown, prev: unknown) => MoodId | null | undefined) {
  useEffect(
    () =>
      subscribe(store, (ops) => {
        for (const [, path, value, prev] of ops as unknown as Op[]) {
          const m = cue(path.map(String), value, prev)
          if (m) return feel(m)
        }
      }),
    // the cue is the place's own table; it never changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [store]
  )
}

/** while the place is on screen Plux rests in `mood`; it goes back to plain rest when the place is left */
export function usePluxRest(mood: MoodId | null) {
  useEffect(() => {
    rest(mood)
    return () => rest(null)
  }, [mood])
}

const greeted = new Set<string>()
/** a passing reaction the first time a place is shown in this page load (an exam close, new notes waiting) */
export function usePluxArrive(place: string, mood: MoodId | null | undefined, delay = 900) {
  useEffect(() => {
    if (!mood || greeted.has(place)) return
    const t = window.setTimeout(() => (greeted.add(place), feel(mood)), delay)
    return () => clearTimeout(t)
  }, [place, mood, delay])
}
