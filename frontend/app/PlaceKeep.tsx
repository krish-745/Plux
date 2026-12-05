'use client'
import dynamic from 'next/dynamic'
import { usePathname } from 'next/navigation'
import { Activity, useEffect, useRef, useState, useSyncExternalStore, type ComponentType, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { placeHref, placeOf } from '@/base/places'
import { KeptPlace, topHost, useTopHomed } from '@/base/sharedTop'
import { Mvp } from '@/mvp/edition'
import { keepVersion, onKeep, placeGen } from '@/base/placeKeep'

/* Places stay mounted once visited, the way a game keeps its levels loaded: leaving one hides it (React's Activity:
   display none, its effects cleaned up, its state and DOM kept) and coming back shows it again, so a change of place
   costs a reveal, not a fresh mount of the whole page (157 to 254 ms on a production build, more in dev).
   Each place's route page still renders it on its own (app/riffs/…/page.tsx); here the route's own page is dropped
   for a kept place and drawn from this list instead. Places keep the order they were first visited in: moving one would
   move the <style> elements inside it (border-beam's), and Chrome restyles the whole page for every one, which made a
   revisit slower than a fresh mount. A lookup for the shell (.ag-scroll, #ag-input) uses live() (src/base/placeKeep.ts)
   to skip the hidden copies. */
/* the shared bar: browser only, as the places are (theme.ts reads the document when it loads) */
const TopBar = dynamic(() => import('@/base/TopBar'), { ssr: false })
const hold = () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} />
const KEPT: Record<string, ComponentType> = {
  '/riffs/today/v2': dynamic(() => import('@/riffs/today/v2/Today'), { ssr: false, loading: hold }),
  '/riffs/plan/v1': dynamic(() => import('@/riffs/plan/v1/Plan'), { ssr: false, loading: hold }),
  '/riffs/arena/v1': dynamic(() => import('@/riffs/arena/v1/Arena'), { ssr: false, loading: hold }),
  '/riffs/notebook/v2': dynamic(() => import('@/riffs/notebook/v2/Notebook'), { ssr: false, loading: hold }),
  '/riffs/you/v1': dynamic(() => import('@/riffs/you/v1/You'), { ssr: false, loading: hold })
}
if (process.env.NODE_ENV === 'development')
  for (const id of ['today', 'map', 'arena', 'notebook', 'you'])
    if (!KEPT[placeHref(id)]) console.warn(`PlaceKeep: ${placeHref(id)} is not kept; add it to app/PlaceKeep.tsx`)

/* One element per place for the life of the page: the same element each render lets React skip a kept place that has
   nothing new (a fresh <Place /> each time would re-render the whole page on every change of place). */
const els = new Map<string, ReactNode>()
const elOf = (p: string) => {
  let el = els.get(p)
  if (!el) {
    const Place = KEPT[p]!
    els.set(p, (el = <Place />))
  }
  return el
}

/* The places loaded ahead, hidden, once the page is idle, so a first visit is a reveal too: the way a game loads the
   next level behind the one you're playing. In the nav's order. Today is not among them: it starts its opening's clock
   while it renders (stage.ts), so it must render when it is shown. The first waits out the opening of the place you
   landed on (Today's runs about 7 s), and each one waits for an idle moment. */
const AHEAD = ['/riffs/plan/v1', '/riffs/arena/v1', '/riffs/notebook/v2', '/riffs/you/v1']
const AHEAD_FIRST_MS = 8000
const AHEAD_GAP_MS = 1500

const strip = (p: string | null) => (p ?? '/').replace(/\/$/, '') || '/'

export default function PlaceKeep({ children }: { children: ReactNode }) {
  const path = strip(usePathname())
  const live = !!KEPT[path]
  const [kept, setKept] = useState<string[]>([])
  /* a renewed place (onboarding's sweep into Today, whose opening must play) mounts anew under a new key */
  useSyncExternalStore(onKeep, keepVersion, keepVersion)
  /* One top bar for all of them, moved into the place on screen (src/base/sharedTop.tsx): a change of place no longer
     swaps the bar, so the counts, the mark and Plux stay as they are. It names the last kept place while elsewhere. */
  const homed = useTopHomed()
  const screen = useRef('today')
  if (live) screen.current = placeOf(new URL(path, 'http://x')) ?? screen.current
  let list = kept
  if (live && !list.includes(path)) setKept((list = [...list, path]))
  const next = live ? AHEAD.find((p) => !list.includes(p)) : undefined
  useEffect(() => {
    if (!next || typeof requestIdleCallback !== 'function') return
    let idle = 0
    const t = window.setTimeout(
      () => (idle = requestIdleCallback(() => setKept((l) => (l.includes(next) ? l : [...l, next])), { timeout: 3000 })),
      list.length > 1 ? AHEAD_GAP_MS : AHEAD_FIRST_MS
    )
    return () => {
      clearTimeout(t)
      cancelIdleCallback(idle)
    }
  }, [next, list.length])
  return (
    <>
      {!live && children}
      <KeptPlace value={true}>
        {list.map((p) => (
          <Activity key={`${p}#${placeGen(p)}`} mode={p === path ? 'visible' : 'hidden'}>
            <div data-keep={p} style={{ display: 'contents' }}>
              {elOf(p)}
            </div>
          </Activity>
        ))}
      </KeptPlace>
      {homed && createPortal(
          <Mvp.Provider value>
            <TopBar screen={screen.current} />
          </Mvp.Provider>,
          topHost()
        )}
    </>
  )
}
