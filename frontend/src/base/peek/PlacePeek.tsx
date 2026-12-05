'use client'
/**
 * The pull-up "next place" card at the end of every place (agentiquette.dev's end-of-chapter peek, engine.ts): 96px of
 * the next place shows under the page, a push past the end pulls it up, and a full pull opens it. Mounted once in the
 * root layout. It makes its own footer element and keeps it as the last child beside the page, so no place has to
 * know about it; the nav tile for the next place fills its ring as the pull grows (navPull).
 */
import { usePathname } from 'next/navigation'
import { useEffect, useLayoutEffect, useRef, useState, type MouseEvent } from 'react'
import { createPortal } from 'react-dom'
import Icon from '../Icon'
import { goPlace, prefetchPlace } from '../placeNav'
import { PLACES, placeHref, placeOf } from '../places'
import { MVP_TABS } from '../TabBar'
import { mountPeek, type PeekHandle, type Scroller } from './engine'
import { raiseCurtain } from './curtain'
import { useStops, type Stop } from './stops'
import './peek.css'
import './peek-places.css'

/** The place after this one in the nav's order, or null at the last. */
export function nextPlace(id: string | null) {
  if (!id) return null
  const i = PLACES.indexOf(id as (typeof PLACES)[number])
  const next = i >= 0 ? PLACES[i + 1] : undefined
  return next ? (MVP_TABS.find((t) => t.id === next) ?? null) : null
}

/** The place before this one in the nav's order (the pull-down at a page's top); none for the first. */
export function prevPlace(id: string | null) {
  if (!id) return null
  const i = PLACES.indexOf(id as (typeof PLACES)[number])
  const prev = i > 0 ? PLACES[i - 1] : undefined
  return prev ? (MVP_TABS.find((t) => t.id === prev) ?? null) : null
}

/** Is the student in a session (a lesson on the Board, an Arena room)? Then nothing pulls them out of it by accident. */
export function studying(url: URL) {
  if (url.pathname.replace(/\/$/, '') !== '/mvp') return false
  const [screen, sub] = url.hash.slice(1).split('/')
  return (screen === 'board' || screen === 'lessons' || screen === 'arena') && !!sub
}

/** A page that steps through parts of its own (Plan's Today, This week, Semester, Degree) marks which edges are still
    its own: data-peek-hold="end", "start" or "start end". The card waits for the last part's end and the first's start. */
const held = (side: 'end' | 'start') =>
  [...document.querySelectorAll(`[data-peek-hold~="${side}"]`)].some((el) => !el.closest('[data-keep]')?.matches('[style*="none"]'))

/** Whichever way the card went, what opens starts at its top (the lead, 5 Dec: a pull back up lands at the top of the
    page, not its end). Held there for a few frames: a canvas that measures itself late grows the page under it. */
function toTop() {
  return new Promise<void>((done) => {
    let n = 0
    const step = () => {
      const k = scrollerNow()?.el
      if (k && k.scrollTop !== 0) k.scrollTop = 0
      if (++n < 3) requestAnimationFrame(step)
      else done()
    }
    step()
  })
}

/** What scrolls now: the agent sidebar's frame when it is open, the window otherwise. */
function scrollerNow(): Scroller | null {
  const frame = document.documentElement.dataset.agent === 'open' ? document.querySelector<HTMLElement>('.ag-scroll') : null
  if (frame) {
    return { el: frame, events: frame, rect: () => frame.getBoundingClientRect() }
  }
  const el = document.scrollingElement as HTMLElement | null
  return el ? { el, events: window, rect: () => ({ left: 0, top: 0, width: innerWidth, height: innerHeight }) } : null
}

/** The element the page lives in, and the page itself (the last thing before the footer). */
function pageSlot() {
  const scroll = document.querySelector<HTMLElement>('.ag-scroll')
  if (!scroll) return null
  let holder = scroll
  /* the cards themselves are never the page: a place that swaps its page (Arena leaving a room) has React put the new
     one after them, and taking the card for the page pushed the place off screen under it */
  const lead = (h: Element) => [...h.children].find((c) => !c.classList.contains('pk-host')) ?? null
  let first = lead(holder)
  /* the shell sometimes wraps the page in a display: contents element */
  while (first instanceof HTMLElement && first.style.display === 'contents' && first.firstElementChild) {
    holder = first
    first = lead(holder)
  }
  return first instanceof HTMLElement ? { holder, page: first } : null
}

/** After the card commits, the rest of the flick (a trackpad's momentum runs on for a second) would scroll the page
    that opens: it landed at its end, or pulled straight on to the stop after. The wheel is swallowed until it has been
    quiet for a moment, never longer than the cap, so a new scroll is never lost. */
const HUSH = { quiet: 260, cap: 3000 }
function hushWheel() {
  const start = performance.now()
  let last = start
  /* quiet is judged by each event's own time: a trackpad's momentum that queued up while the next page was mounting
     arrives in a burst, close together, and is still the same flick */
  const eat = (e: WheelEvent) => {
    if (e.timeStamp - last > HUSH.quiet) return off()
    last = e.timeStamp
    if (e.cancelable) e.preventDefault()
    e.stopImmediatePropagation()
  }
  const off = () => {
    removeEventListener('wheel', eat, { capture: true })
    clearTimeout(cap)
  }
  const cap = window.setTimeout(off, HUSH.cap)
  addEventListener('wheel', eat, { passive: false, capture: true })
}

/** where a card goes: a place (by its nav tab), or a page's own stop (stops.ts) */
type Tab = { id: string; label: string; icon: string; href?: string; go?: Stop['go'] }

/** One card: `end` rises from under the page, `start` comes down from above it. Same engine, mirrored. */
function Peek({ side, target, deps }: { side: 'end' | 'start'; target: Tab | null; deps: unknown[] }) {
  const start = side === 'start'
  const [host, setHost] = useState<HTMLElement | null>(null)
  const [rev, setRev] = useState(0)
  const [stage, setStage] = useState('rest')
  const handle = useRef<PeekHandle | null>(null)
  const parts = useRef<Record<string, HTMLElement | null>>({})
  const chrome = useRef<HTMLDivElement>(null)

  /* the card's element: made here and kept beside the page (end: right after it; start: after that), so a place that
     swaps its page doesn't lose it. [page, end card, start card]: the page stays the first child. */
  useLayoutEffect(() => {
    if (!target) return setHost(null)
    const el = document.createElement(start ? 'div' : 'footer')
    el.className = start ? 'peek-top pk-host pk-top' : 'peek pk-host pk-end'
    el.dataset.stage = 'rest'
    let seated: Element | null = null
    const seat = () => {
      const slot = pageSlot()
      if (!slot) return
      const anchor = start ? (slot.holder.querySelector(':scope > .pk-end') ?? slot.page) : slot.page
      if (el.parentElement !== slot.holder || el.previousElementSibling !== anchor) anchor.after(el)
      if (seated !== slot.page) {
        seated = slot.page
        setRev((n) => n + 1)
      }
    }
    seat()
    /* the place's root mounts after this layout does (and a place may swap its page): watch the document, once a frame */
    let queued = 0
    const mo = new MutationObserver(() => {
      if (!queued) queued = requestAnimationFrame(() => ((queued = 0), seat()))
    })
    mo.observe(document.body, { childList: true, subtree: true })
    setHost(el)
    return () => {
      cancelAnimationFrame(queued)
      mo.disconnect()
      el.remove()
      setHost(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target?.id, start, ...deps])

  useEffect(() => {
    if (host) host.dataset.stage = stage
  }, [host, stage])

  /* the engine, once the card's parts are drawn */
  useEffect(() => {
    if (!host || !target || !host.isConnected) return
    const p = parts.current
    const scroller = scrollerNow()
    const page = pageSlot()?.page
    if (!scroller || !page || !p.veil || !p.card || !p.inner || !p.fill || !chrome.current || (!start && (!p.cap || !p.mat))) return
    const to = target.id
    const own = target.go
    /* a new card starts at rest: the stage the last one flew on outlives its engine */
    setStage('rest')
    handle.current = mountPeek({
      side,
      parts: { root: host, cap: p.cap ?? undefined, mat: p.mat ?? undefined, veil: p.veil, card: p.card, inner: p.inner, chrome: [chrome.current], fill: p.fill },
      scroller,
      page,
      go: (flew) => {
        /* the landed card stays over the screen while the place changes under it, and lifts once that place has drawn
           (and, coming down from the top, has been scrolled to its end) */
        const curtain = flew ? raiseCurtain(p.card!, p.inner ?? null, side) : null
        hushWheel()
        /* a page's own stop changes under the curtain without a place change; it has drawn two frames later */
        const changed = own
          ? new Promise<void>((done) => {
              own()
              requestAnimationFrame(() => requestAnimationFrame(() => done()))
            })
          : goPlace(placeHref(to), 'peek')
        void changed.then(async () => {
          await toTop()
          curtain?.lift()
        })
      },
      blocked: () => held(side) || !!document.querySelector('[role="dialog"], .ui-sheet'),
      reducedMotion: () => matchMedia('(prefers-reduced-motion: reduce)').matches,
      onStage: (s) => {
        /* the pull has started: warm the next place's route, so the change under the curtain is quick */
        if (s === 'pull' && !own) prefetchPlace(placeHref(to))
        setStage(s)
      },
    })
    return () => {
      handle.current?.destroy()
      handle.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [host, target?.id, rev, start, ...deps])

  if (!host || !target) return null
  const going = stage === 'going'
  const click = (e: MouseEvent) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    handle.current?.go(e.detail === 0)
  }
  const ref = (name: string) => (el: HTMLElement | null) => void (parts.current[name] = el)
  const way = (
    <a href={target.href ?? placeHref(target.id)} className={`peek-way${going ? ' pk-off' : ''}`} onClick={click} aria-disabled={going || undefined} tabIndex={going ? -1 : undefined}>
      <span className="sr-only">{`${start ? 'Previous' : 'Next'} place: ${target.label}`}</span>
    </a>
  )
  const pill = (
    <div ref={chrome} className="peek-grabber peek-pill-click" aria-hidden="true" onClick={() => !going && handle.current?.go(false)}>
      <div ref={ref('fill')} className="peek-fill" />
      <span className="peek-pill-label">
        <span className="peek-pill-icon">
          <Icon name={target.icon} bold size={16} />
          <svg className="peek-pill-ring" viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="11" />
          </svg>
        </span>
        <span>{target.label}</span>
        <svg className="peek-pill-arrow" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true" style={start ? { rotate: '180deg' } : undefined}>
          <path d="M6 2.5v7M3 6.5l3 3 3-3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    </div>
  )
  const title = (
    <div ref={ref('inner')} className="peek-page" inert aria-hidden="true">
      <div className="peek-title">
        <Icon name={target.icon} bold size={44} />
        <h1>{target.label}</h1>
      </div>
    </div>
  )
  const status = (
    <span role="status" className="sr-only">
      {going ? `Opening ${target.label}` : ''}
    </span>
  )
  return createPortal(
    start ? (
      <>
        <div ref={ref('veil')} className="peek-top-veil" aria-hidden="true" />
        <div ref={ref('card')} className="peek-top-card">
          {title}
          {way}
        </div>
        {pill}
        {status}
      </>
    ) : (
      <>
        <div ref={ref('cap')} aria-hidden="true" />
        <div className="peek-room" aria-hidden="true" />
        <div className="peek-window">
          <div ref={ref('mat')} className="peek-mat" aria-hidden="true" />
          <div ref={ref('veil')} className="peek-veil" aria-hidden="true" />
          <div ref={ref('card')} className="peek-card">
            {title}
            {way}
          </div>
          {pill}
        </div>
        {status}
      </>
    ),
    host
  )
}

export default function PlacePeek() {
  const path = usePathname()
  const [here, setHere] = useState<string | null>(null)
  const [agentOpen, setAgentOpen] = useState(false)
  const [busy, setBusy] = useState(false)

  /* which place this is: the path for a riff, the hash for /mvp */
  useEffect(() => {
    const read = () => {
      const url = new URL(location.href)
      setHere(placeOf(url))
      setBusy(studying(url))
    }
    read()
    addEventListener('hashchange', read)
    addEventListener('popstate', read)
    return () => {
      removeEventListener('hashchange', read)
      removeEventListener('popstate', read)
    }
  }, [path])

  /* the sidebar opening changes what scrolls */
  useEffect(() => {
    const read = () => setAgentOpen(document.documentElement.dataset.agent === 'open')
    read()
    const mo = new MutationObserver(read)
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-agent'] })
    return () => mo.disconnect()
  }, [])

  /* a page with stops of its own (Plan's distances) offers them first; past its last or first, the next place */
  const stops = useStops()
  const deps = [agentOpen]
  return (
    <>
      <Peek side="end" target={busy ? null : (stops.next ?? nextPlace(here))} deps={deps} />
      <Peek side="start" target={busy ? null : (stops.prev ?? prevPlace(here))} deps={deps} />
    </>
  )
}
