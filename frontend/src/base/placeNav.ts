/**
 * Changing place without a reload. Every place is its own route (a riff, or /mvp by its hash), and a plain link reloads
 * the whole document: a blank frame, then the sky, the bar and the page popping in one by one. Here the route changes
 * in place (Next's router) inside a view transition that holds the old frame until the new page has drawn, so the
 * student never sees the gap. transitions.css ("Changing place") draws the move: the sky, the bar, the dock and the
 * agent sidebar stay put, the lit square slides to the new tile, Plux glides, and the page comes in from the side its
 * place sits on in the nav. From the keyboard (1–6) it cuts. Browsers with no view transitions just change route.
 */
import { live, renewPlace } from './placeKeep'
import { PLACES, placeOf } from './places'

type Router = { push: (href: string, opts?: { scroll?: boolean }) => void; prefetch: (href: string) => void }
let router: Router | null = null
/** The root layout hands over Next's router once it mounts (app/PlaceNav.tsx). */
export function bindRouter(r: Router | null) {
  router = r
}
export function prefetchPlace(href: string) {
  const to = new URL(href, location.href)
  if (router && to.origin === location.origin && to.pathname !== location.pathname) router.prefetch(to.pathname + to.search)
}

/** How long the old frame may be held while the next page loads; past it the swap goes ahead anyway. */
const HOLD_MS = 3000
let seq = 0

/* Places seen since this page load. A place opens with its full entrance only the first time; come back to it (by the
   nav, a link or the browser's back) and it is just there: no openings, no staggers, a plain crossfade. A reload
   starts over.
   A place change that does load a new document (a plain link, /mvp#today forwarding to its riff) keeps the list in
   sessionStorage, so only a real reload, or a new tab, plays the openings again. */
const SEEN_KEY = 'funda.placesSeen'
const seen = new Set<string>(readSeen())
function readSeen(): string[] {
  try {
    if (typeof window === 'undefined') return []
    const nav = performance.getEntriesByType?.('navigation')[0] as PerformanceNavigationTiming | undefined
    if (nav?.type === 'reload') return (sessionStorage.removeItem(SEEN_KEY), [])
    return JSON.parse(sessionStorage.getItem(SEEN_KEY) || '[]') as string[]
  } catch {
    return []
  }
}
let here: string | null = null
/** The student is now at `url`: the place they left counts as seen. */
export function notePlace(url: URL) {
  const p = placeOf(url)
  if (p === here) return
  if (here) {
    seen.add(here)
    try {
      sessionStorage.setItem(SEEN_KEY, JSON.stringify([...seen]))
    } catch {
      /* private mode: this page load still remembers */
    }
  }
  here = p
}
/** Has the student been to this place since the page loaded (and left it)? Screens skip their openings when so. */
export const placeSeen = (id: string) => seen.has(id)

/** Finishes the entrances on the page (CSS keyframes and transitions still running or waiting on their delay), so a
    place the student has seen is drawn in its end state. Loops (a bob, a pulse) keep going. */
function settle() {
  for (const an of document.getAnimations()) {
    const el = (an.effect as KeyframeEffect | null)?.target
    if (!el || !el.closest('.ag-scroll') || an.effect?.getTiming().iterations === Infinity) continue
    try {
      an.finish()
    } catch {
      /* an animation with no end can't finish; leave it */
    }
  }
}

const pathOf = (u: URL | Location) => u.pathname.replace(/\/$/, '') || '/'

/** Resolves once the page at `to` has mounted and laid out (its own bar lit on its tile, or /mvp on its screen). */
function arrived(to: URL, again: boolean) {
  const want = pathOf(to)
  const screen = to.hash.slice(1).split('/')[0] || ''
  const ready = () => {
    if (pathOf(location) !== want || !live('.ag-surface') || document.querySelector('.page-leave-active')) return false
    if (want === '/mvp') return document.documentElement.dataset.screen === screen
    const on = live<HTMLAnchorElement>('.mv-topnav a.on')
    return !!on && pathOf(new URL(on.href)) === want
  }
  return new Promise<void>((done) => {
    const start = performance.now()
    const tick = () => {
      if (ready()) {
        if (again) settle()
        // two frames: the new sky's first draw and the page's own layout; a seen place settles once more for what its
        // effects started in them
        return void setTimeout(() => (again && settle(), done()), 32)
      }
      if (performance.now() - start > HOLD_MS) return done()
      setTimeout(tick, 16)
    }
    tick()
  })
}

/** Open the place at `href`. `how: 'key'` (1–6) cuts instead of moving. `'peek'` is the end-of-page pull: its card has
    flown over the whole screen and stays there as a curtain (peek/curtain.ts, named place-curtain), so the swap happens
    out of sight: the page under it does not animate, the place's own entrances are finished, and only the nav's lit
    square and Plux move. `'sweep'` is onboarding's way out: its glow has risen over the whole screen, the place changes
    under it in place (no reload, no blank frame), then the glow carries on up and off the top to show the place, whose
    own opening plays. Resolves once the next place has drawn (a pull or a sweep: once the transition is over). */
export function goPlace(href: string, how: 'tap' | 'key' | 'peek' | 'sweep' = 'tap'): Promise<void> {
  const to = new URL(href, location.href)
  const from = new URL(location.href)
  if (to.href === from.href) return Promise.resolve()
  const sameDoc = pathOf(to) === pathOf(from) && to.search === from.search
  /* the sweep opens a place fresh, opening and all, even if it was kept mounted from an earlier visit (PlaceKeep) */
  if (how === 'sweep') renewPlace(pathOf(to))
  const commit = () => {
    if (sameDoc) location.hash = to.hash
    else if (router) router.push(to.pathname + to.search + to.hash)
    else location.assign(to.href)
  }
  const p = placeOf(from)
  const q = placeOf(to)
  const again = !!q && q !== p && seen.has(q)
  const doc2 = document as Document & { startViewTransition?: (update: () => Promise<void>) => { finished: Promise<void>; updateCallbackDone: Promise<void> } }
  if (!doc2.startViewTransition || (!sameDoc && !router)) {
    notePlace(to)
    commit()
    return arrived(to, how === 'peek')
  }
  notePlace(to)
  const a = PLACES.indexOf((p ?? 'today') as never)
  const b = PLACES.indexOf((q ?? 'today') as never)
  const html = document.documentElement
  const n = ++seq
  html.dataset.placeNav = how === 'key' ? 'cut' : how === 'peek' || how === 'sweep' ? how : again ? 'plain' : b >= a ? 'r' : 'l'
  delete html.dataset.placePhase
  const vt = doc2.startViewTransition(async () => {
    html.dataset.placePhase = 'new' // the old frame is captured: from here the page that comes takes its own name
    commit()
    await arrived(to, again || how === 'peek')
  })
  vt.finished
    .catch(() => {})
    .finally(() => {
      if (seq !== n) return
      delete html.dataset.placeNav
      delete html.dataset.placePhase
    })
  /* A pull's curtain lifts once the transition is over: lifting it inside one ties its fade to the main thread (a live
     element is repainted into the transition's image), and a place's first effects there made it stutter. */
  return (how === 'peek' || how === 'sweep' ? vt.finished : vt.updateCallbackDone).catch(() => {})
}

/** Should this click change place here? Plain left clicks on a same-origin link from one place to another. */
export function placeClick(e: MouseEvent): string | null {
  if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return null
  const a = (e.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null
  if (!a || (a.target && a.target !== '_self') || a.hasAttribute('download')) return null
  const to = new URL(a.href, location.href)
  if (to.origin !== location.origin) return null
  const from = new URL(location.href)
  const p = placeOf(from)
  const q = placeOf(to)
  if (!p || !q) return null
  /* A room inside the same place (#arena/mock from #arena) is the place's own business. */
  if (p === q && pathOf(to) === pathOf(from)) return null
  return to.href
}
