'use client'
/**
 * One top bar for every kept place (app/PlaceKeep.tsx). Each place used to draw its own, so a change of place
 * crossfaded two different bars: the counts, the logo and Plux all looked as if they changed, and Plux woke up again.
 * Now PlaceKeep renders a single TopBar into `host`, and the place on screen adopts it: its Surface draws a TopSlot
 * where the bar goes, and the slot moves the host inside itself. The bar's DOM sits in the place's .ag-surface, so the
 * agent frame's rules (the header inside the moved frame, the dock hidden) work as before. Only the bar's element moves;
 * React keeps it mounted, so its state, Plux's mood and the numbers carry across.
 */
import { createContext, useContext, useLayoutEffect, useRef, useSyncExternalStore } from 'react'

/** true inside a kept place: its Surface takes the shared bar instead of drawing its own */
export const KeptPlace = createContext(false)

let host: HTMLDivElement | null = null
const subs = new Set<() => void>()
let homed = false

/** the element the shared bar renders into (created once, moved between places) */
export function topHost() {
  if (!host) {
    host = document.createElement('div')
    host.className = 'top-host'
    host.style.display = 'contents'
  }
  return host
}

/** has a place taken the bar yet? The bar mounts only then, so Plux measures itself on the page, not detached. */
export const useTopHomed = () =>
  useSyncExternalStore(
    (f) => (subs.add(f), () => void subs.delete(f)),
    () => homed,
    () => false
  )

/** where the shared bar goes in a kept place. `on` false (an Arena room, full screen) leaves it where it was, hidden. */
export function TopSlot({ on }: { on: boolean }) {
  const slot = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const s = slot.current
    if (!on || !s) return
    const h = topHost()
    if (h.parentNode !== s) {
      /* moving in from another place: no transition replays (the mascot's slide between corner and centre) */
      h.dataset.swap = ''
      s.appendChild(h)
      /* a moved element starts its CSS animations over (the counts' reels rising in, the lit tile's ring): the ones
         that end are put at their end, so the bar arrives as it left. Looping ones carry on. */
      for (const a of h.getAnimations({ subtree: true }))
        if (a instanceof CSSAnimation && Number.isFinite(a.effect?.getComputedTiming().endTime)) a.finish()
      requestAnimationFrame(() => requestAnimationFrame(() => delete h.dataset.swap))
    }
    if (!homed) {
      homed = true
      subs.forEach((f) => f())
    }
  }, [on])
  return <div ref={slot} className="top-slot" style={{ display: 'contents' }} />
}

export const useKeptPlace = () => useContext(KeptPlace)
