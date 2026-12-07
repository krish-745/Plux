/**
 * A page's own stops for the pull card. Plan steps through Today, This week, Semester and Degree inside one place: it
 * hands the card its next and previous stop here, and the card at the page's end (or top) pulls to that stop the same
 * way it pulls to the next place (PlacePeek.tsx). A side with no stop falls back to the place before or after.
 */
import { useSyncExternalStore } from 'react'

export interface Stop {
  /** unique across places, so the card remounts when the stop changes */
  id: string
  label: string
  icon: string
  href: string
  /** change to the stop; the card's curtain covers the screen while it does */
  go: () => void
}

type Stops = { next: Stop | null; prev: Stop | null }
const NONE: Stops = { next: null, prev: null }
let now: Stops = NONE
const subs = new Set<() => void>()

export function setStops(s: Stops | null) {
  now = s ?? NONE
  subs.forEach((f) => f())
}

export function useStops(): Stops {
  return useSyncExternalStore(
    (f) => (subs.add(f), () => void subs.delete(f)),
    () => now,
    () => NONE
  )
}
