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
const held = (side: 'end' | 'start') => !!document.querySelector(`[data-peek-hold~="${side}"]`)

/** Set when the card came down from the top: the place that opens lands at its end, as if you had scrolled back up through it. */
let landAtEnd = false

/** Puts the place that just opened at its end and keeps it there for a few frames (the shell scrolls a new place to its
    top once it mounts), so the curtain lifts on the end, not on a jump to it. */
function toEnd() {
  return new Promise<void>((done) => {
    let n = 0
    const step = () => {
      const k = scrollerNow()?.el
      if (k) k.scrollTop = k.scrollHeight
      if (++n < 6) requestAnimationFrame(step)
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
  let first = holder.firstElementChild
  /* the shell sometimes wraps the page in a display: contents element */
  while (first instanceof HTMLElement && first.style.display === 'contents' && first.firstElementChild) {
    holder = first
    first = holder.firstElementChild
  }
  return first instanceof HTMLElement ? { holder, page: first } : null
}

type Tab = NonNullable<ReturnType<typeof nextPlace>>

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
    handle.current = mountPeek({
      side,
      parts: { root: host, cap: p.cap ?? undefined, mat: p.mat ?? undefined, veil: p.veil, card: p.card, inner: p.inner, chrome: [chrome.current], fill: p.fill },
      scroller,
      page,
      go: (flew) => {
        /* the landed card stays over the screen while the place changes under it, and lifts once that place has drawn
           (and, coming down from the top, has been scrolled to its end) */
        const curtain = flew ? raiseCurtain(p.card!, p.inner ?? null, side) : null
        landAtEnd = start
        void goPlace(placeHref(to), 'peek').then(async () => {
          if (start) await toEnd()
          curtain?.lift()
        })
      },
      blocked: () => held(side) || !!document.querySelector('[role="dialog"], .ui-sheet'),
      reducedMotion: () => matchMedia('(prefers-reduced-motion: reduce)').matches,
      onStage: (s) => {
        /* the pull has started: warm the next place's route, so the change under the curtain is quick */
        if (s === 'pull') prefetchPlace(placeHref(to))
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
    <a href={placeHref(target.id)} className={`peek-way${going ? ' pk-off' : ''}`} onClick={click} aria-disabled={going || undefined} tabIndex={going ? -1 : undefined}>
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

  /* a place opened from the top card lands at its end; the shell scrolls a new place to its top, so wait for that */
  useEffect(() => {
    if (!here || !landAtEnd) return
    const ends = () => {
      const k = scrollerNow()?.el
      if (k) k.scrollTop = k.scrollHeight
    }
    const timers = [0, 80, 250, 600].map((ms) => window.setTimeout(ends, ms))
    const done = window.setTimeout(() => (landAtEnd = false), 900)
    return () => [...timers, done].forEach(clearTimeout)
  }, [here])

  const deps = [agentOpen]
  return (
    <>
      <Peek side="end" target={busy ? null : nextPlace(here)} deps={deps} />
      <Peek side="start" target={busy ? null : prevPlace(here)} deps={deps} />
    </>
  )
}
