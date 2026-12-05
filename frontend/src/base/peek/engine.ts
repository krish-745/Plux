/**
 * The pull-up "next place" card's engine: agentiquette.dev's end-of-chapter peek (its mountPeek, read 5 Dec), ported
 * line for line and moved onto our shell. At the very end of a page a card shows 96px of the next place; a push past
 * the end (a wheel flick that is still rising, not a trackpad's momentum tail) pulls it up through a rubber band, the
 * page behind recedes and dims, and once the pull has gathered 560px the card flies up on a spring, carrying the
 * push's speed, and opens the place. Letting go early (or scrolling back) drains the spring home.
 *
 * Differences from the original, all on purpose: touch is left out (Funda is desktop only), "go" is ours (a place
 * change, not a route push), and the page can scroll in the window or in the agent sidebar's inner scroller.
 * Physics and constants live in physics.ts, unchanged.
 */
import { PEEK, clamp01, ease, pullSpring, ride, slope, springRun, trend, type Tick } from './physics'

export type PeekStage = 'rest' | 'pull' | 'going'

export interface PeekParts {
  /** the footer: the card's home, at the end of the page */
  root: HTMLElement
  /** a spacer that keeps a short page tall enough for the card to rise from the bottom of the screen (end only) */
  cap?: HTMLElement
  mat?: HTMLElement
  veil: HTMLElement
  card: HTMLElement
  /** the card's content: slid up so the next place's title sits on the seat line */
  inner: HTMLElement
  /** things that ride up with the card (the pill) */
  chrome: HTMLElement[]
  /** the pill's progress fill: scaleX(0..1) */
  fill: HTMLElement
}

export interface Scroller {
  /** what scrolls: the window's scrolling element, or the agent sidebar's inner scroller */
  el: HTMLElement
  /** where its wheel and scroll events come from */
  events: HTMLElement | Window
  /** its box on screen (the viewport for the window) */
  rect: () => { left: number; top: number; width: number; height: number }
}

export interface PeekOptions {
  /** 'end': the card rises from under the page's end; 'start': it comes down from above the page's top */
  side?: 'end' | 'start'
  parts: PeekParts
  scroller: Scroller
  /** the page's own element: it and its siblings recede while the card rises */
  page: HTMLElement
  /** open the place. `flew`: the card has flown and now covers the screen (false: a key press, reduced motion) */
  go: (flew: boolean) => void
  /** true while something else owns the screen (a sheet, a dialog): the pull stays asleep */
  blocked?: () => boolean
  reducedMotion?: () => boolean
  onStage?: (stage: PeekStage) => void
  /** the pull's share of the commit, 0..1, every frame (the nav tile's ring follows it) */
  onProgress?: (p: number) => void
}

export interface PeekHandle {
  /** a click on the pill or the card's link: commit now (`byKey` skips the flight) */
  go: (byKey?: boolean) => void
  /** line the preview's title up on the seat line again (its content changed) */
  seat: () => void
  /** re-read how near the end the page is */
  sync: () => void
  destroy: () => void
}

const SCROLL_KEYS = new Set([' ', 'Spacebar', 'PageDown', 'PageUp', 'End', 'Home', 'ArrowDown', 'ArrowUp'])

export function mountPeek(opt: PeekOptions): PeekHandle {
  const { root, cap, mat, veil, card, inner, chrome, fill } = opt.parts
  const sc = opt.scroller
  const k = sc.el
  const start = opt.side === 'start'
  /** which way the card travels on screen: up from the end, down from the start */
  const dir = start ? 1 : -1
  const reduced = opt.reducedMotion ?? (() => false)
  const blocked = opt.blocked ?? (() => false)

  const setProgress = (p: number) => {
    opt.onProgress?.(p)
    fill.style.transform = `scaleX(${p})`
    fill.parentElement?.style.setProperty('--peek-progress', String(p))
  }

  /* the page, and everything beside it that has to recede with it */
  const holder = root.parentElement
  const siblings: HTMLElement[] = []
  if (holder) for (const c of holder.children) if (c !== root && c instanceof HTMLElement) siblings.push(c)
  const pageEl = opt.page

  /* ── state (names kept short on purpose; each is the original's) ── */
  let T = 0 // how far the push has gathered (px of raw pull)
  let R = 0 // how far the card has come (the spring's position)
  let j = 0 // the spring's speed
  let mode: 'idle' | 'follow' | 'drain' = 'idle'
  let raf = 0
  let lastFrame = 0
  let heldAt = 0 // when the push last grew
  let hold = PEEK.HOLD_FINE_MS // how long a push is held before it drains
  let staged = false // will-change and origins are set
  let approach = 0 // 0..1: how near the end the page is
  let going = false
  let flew = false
  let stage: PeekStage = 'rest'
  let launch: number | undefined
  let waitTimer: number | undefined
  let giveUp: number | undefined
  let anims: Animation[] = []
  let seatY = 0
  let cardScale = 1
  let capped = false // a resize wants a re-seat once the stage is dropped

  const view = () => k.clientHeight
  const toEnd = () => (start ? k.scrollTop : k.scrollHeight - k.clientHeight - k.scrollTop)
  const travel = (e: number) => ease(e, view(), reduced())
  const setStage = (s: PeekStage) => {
    if (s !== stage) (stage = s), opt.onStage?.(s)
  }

  /** the card's rest scale (--peek-rest), read with the transform cleared */
  const readScale = () => {
    const had = card.style.transform
    card.style.transform = ''
    const a = new DOMMatrix(getComputedStyle(card).transform).a || 1
    card.style.transform = had
    return a
  }
  cardScale = readScale()

  /** the preview's title sits on the seat line: slide the content up by the difference */
  const seat = () => {
    if (going || start) return
    if (staged) return void (capped = true)
    capped = false
    const h = inner.querySelector('h1')
    if (!h) return
    cardScale = readScale()
    const want = parseFloat(getComputedStyle(root).getPropertyValue('--peek-seat')) || 0
    const n = Math.max(0, Math.round((h.getBoundingClientRect().top - inner.getBoundingClientRect().top) / cardScale - (want - 20 - h.offsetHeight)))
    if (n === seatY && inner.style.transform) return
    seatY = n
    inner.style.transform = `translate3d(0, ${-seatY}px, 0)`
  }

  /** put the page's top edge where the footer's bottom edge says it is, so a short page still fills a screen */
  const fit = () => {
    root.style.setProperty('--peek-w', `${k.clientWidth}px`)
    if (!cap) return
    const capH = cap.offsetHeight
    const sr = sc.rect()
    const pageTop = pageEl.getBoundingClientRect().top - sr.top + k.scrollTop
    const total = root.getBoundingClientRect().bottom - pageEl.getBoundingClientRect().top + pageTop
    const want = Math.max(0, Math.round(k.clientHeight - (total - capH)))
    if (Math.abs(want - capH) >= 1) cap.style.height = `${want}px`
  }

  /* ── staging: what moves while the card rises ── */
  let moving: HTMLElement[] = []
  const stageUp = () => {
    if (staged) return
    staged = true
    const sr = sc.rect()
    const cx = sr.left + k.clientWidth / 2
    const cy = start ? sr.top : mat ? mat.getBoundingClientRect().bottom : sr.top + sr.height
    const origin = (el: HTMLElement) => {
      const b = el.getBoundingClientRect()
      el.style.transformOrigin = `${(cx - b.left).toFixed(1)}px ${(cy - b.top).toFixed(1)}px`
      el.style.willChange = 'transform, opacity'
      return b
    }
    moving = []
    for (const el of [pageEl, ...siblings.filter((s) => s !== pageEl)]) {
      const b = el.getBoundingClientRect()
      if (b.height === 0 || b.bottom < sr.top - 300 || b.top > sr.top + sr.height + 300) continue
      origin(el)
      moving.push(el)
    }
    if (mat) origin(mat)
    origin(veil)
    card.style.willChange = 'transform'
    if (start) root.style.visibility = 'visible'
  }
  const stageDown = () => {
    if (!staged) return
    staged = false
    for (const el of moving) {
      el.style.transformOrigin = ''
      el.style.willChange = ''
      el.style.translate = ''
      el.style.scale = ''
    }
    moving = []
    if (start) root.style.visibility = ''
    for (const el of [mat, veil, card]) {
      if (!el) continue
      el.style.transformOrigin = ''
      el.style.willChange = ''
      el.style.transform = ''
    }
    veil.style.opacity = ''
    for (const el of chrome) el.style.translate = ''
    if (capped) seat()
  }

  /** draw one frame of the pull */
  const paint = () => {
    setProgress(Number(clamp01(travel(R) / (travel(PEEK.COMMIT) || 1)).toFixed(4)))
    const e = travel(R)
    if (e > 0.05 || approach > 0.001) stageUp()
    if (staged) {
      const full = travel(PEEK.COMMIT)
      const share = full > 0 ? e / full : 0
      const n = (dir * e).toFixed(2)
      const s = ((1 - 0.04 * approach) * (1 - PEEK.RECEDE * share)).toFixed(5)
      const t = `translate3d(0, ${n}px, 0) scale(${s})`
      if (mat) mat.style.transform = t
      veil.style.transform = t
      veil.style.opacity = (PEEK.DIM * share).toFixed(4)
      for (const el of moving) (el.style.translate = `0 ${n}px`), (el.style.scale = s)
      card.style.transform = `translate3d(0, ${n}px, 0) scale(${(cardScale + (1 - cardScale) * 0.45 * share).toFixed(5)})`
      for (const el of chrome) el.style.translate = ride(dir * e)
    }
    /* the pill shows near the end, or once the card is coming (a page that never scrolls, as Arena, has no scroll to
       show it by) */
    for (const el of chrome) el.toggleAttribute('data-shown', (!start && approach > 0.92) || R > 0.5)
    if (!going) setStage(R > 0.5 ? 'pull' : 'rest')
  }

  /* ── the loop: the spring follows the gathered push, or drains home ── */
  const frame = (now: number) => {
    raf = 0
    const dt = Math.min(0.05, Math.max(0.001, (now - lastFrame) / 1000))
    lastFrame = now
    if (mode === 'follow' && performance.now() - heldAt > hold) mode = 'drain'
    const s = pullSpring(R, j, mode === 'drain' ? 0 : T, dt)
    R = Math.max(0, s.x)
    j = R === 0 ? Math.max(0, s.v) : s.v
    if (mode === 'drain') {
      T = R
      if (R < 0.3 && Math.abs(j) < 8) (R = T = 0), (j = 0), (mode = 'idle')
    }
    paint()
    if (mode !== 'idle') raf = requestAnimationFrame(frame)
    else if (R === 0 && approach === 0 && !going) stageDown()
  }
  const run = () => {
    if (raf) return
    lastFrame = performance.now()
    raf = requestAnimationFrame(frame)
  }
  const stop = () => {
    cancelAnimationFrame(raf)
    raf = 0
    mode = 'idle'
  }
  const drain = () => {
    if (going || mode === 'idle') return
    mode = 'drain'
    run()
  }

  /* ── locking the page while the card flies ── */
  const swallow = (e: Event) => void (e.cancelable && e.preventDefault())
  const swallowKey = (e: KeyboardEvent) => {
    const t = e.target
    if (t instanceof HTMLElement && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable)) return
    if (SCROLL_KEYS.has(e.key)) e.preventDefault()
  }
  let lockTop = 0
  const holdTop = () => void (k.scrollTop !== lockTop && (k.scrollTop = lockTop))
  const lock = (on: boolean) => {
    if (on) {
      lockTop = k.scrollTop
      sc.events.addEventListener('scroll', holdTop, { passive: true })
      sc.events.addEventListener('wheel', swallow, { passive: false })
      addEventListener('keydown', swallowKey)
    } else {
      sc.events.removeEventListener('scroll', holdTop)
      sc.events.removeEventListener('wheel', swallow)
      removeEventListener('keydown', swallowKey)
    }
  }

  const fly = (el: Element, frames: Keyframe[], ms: number, easing = 'linear') => {
    anims.push(el.animate(frames, { duration: ms, easing, fill: 'forwards' }))
  }
  const cancelFlight = () => {
    for (const a of anims) a.cancel()
    anims = []
    window.clearTimeout(launch)
    window.clearTimeout(waitTimer)
    delete root.dataset.waiting
    card.style.zIndex = ''
  }

  /** the card has covered the screen: open the place, and wait for it */
  const arrive = () => {
    if (!going) return
    opt.go(flew)
    waitTimer = window.setTimeout(() => void (root.dataset.waiting = ''), 500)
    giveUp = window.setTimeout(() => {
      going = false
      lock(false)
      cancelFlight()
      T = R = j = 0
      paint()
      stageDown()
      setStage('rest')
    }, PEEK.GIVE_UP_MS)
  }

  /** commit: fly the card up over the page (`animated`), carrying `speed` (px/s) from the push */
  const commit = (animated: boolean, speed = 0) => {
    if (going || blocked()) return
    going = true
    stop()
    const from = R
    T = R = PEEK.COMMIT
    setProgress(1)
    const fancy = animated && !reduced()
    flew = fancy
    setStage('going')
    lock(true)
    if (!fancy) {
      R = 0
      paint()
      stageDown()
      R = PEEK.COMMIT
      setProgress(1)
      return arrive()
    }
    stageUp()
    const e = travel(from)
    const full = travel(PEEK.COMMIT)
    const share = full > 0 ? e / full : 0
    const sr = sc.rect()
    const scale0 = cardScale + (1 - cardScale) * 0.45 * share
    card.style.transform = `translate3d(0, ${(dir * e).toFixed(2)}px, 0) scale(${scale0.toFixed(5)})`
    /* how far the card still has to go: its top edge to 28px over the screen's top (end), its bottom edge to 28px under the screen's bottom (start) */
    const dist = start ? sr.top + sr.height + 28 - card.getBoundingClientRect().bottom : card.getBoundingClientRect().top - (sr.top - 28)
    const land = 28
    const spring = springRun(dist, speed, PEEK.RISE_RATE)
    const last = spring.steps.length - 1
    const keys = (f: (p: number) => Keyframe): Keyframe[] => spring.steps.map((p, i) => ({ offset: i / last, ...f(p) }))
    fly(card, keys((p) => ({ transform: `translate3d(0, ${(dir * (e + dist * p)).toFixed(2)}px, 0) scale(${(scale0 + (1 - scale0) * p).toFixed(5)})` })), spring.ms)
    if (!start) fly(inner, keys((p) => ({ transform: `translate3d(0, ${(-seatY + (land + seatY) * p).toFixed(2)}px, 0)` })), spring.ms)
    const base = (1 - 0.04 * approach) * (1 - PEEK.RECEDE * share)
    const back = (p: number) => ({ y: dir * (e + PEEK.LEAVE_RISE * p), s: base - PEEK.LEAVE_RECEDE * p })
    for (const el of [mat, veil]) if (el) fly(el, keys((p) => ({ transform: `translate3d(0, ${back(p).y.toFixed(2)}px, 0) scale(${back(p).s.toFixed(5)})` })), spring.ms)
    for (const el of moving) fly(el, keys((p) => ({ translate: `0 ${back(p).y.toFixed(2)}px`, scale: back(p).s.toFixed(5) })), spring.ms)
    fly(veil, [{ opacity: PEEK.DIM * share }, { opacity: 1 }], PEEK.VEIL_MS, 'ease-out')
    card.style.zIndex = '2'
    for (const el of chrome) {
      fly(el, keys((p) => ({ translate: ride(back(p).y) })), spring.ms)
      fly(el, [{ opacity: 1 }, { opacity: 0 }], 320, 'ease-in')
    }
    launch = window.setTimeout(arrive, spring.within(0.5))
  }

  /* ── the wheel ── */
  let lastWheel = performance.now()
  let lastDir = 0
  /* when the page came to rest at this edge (0: it isn't there) */
  /* a page that opens at this edge (one that never scrolls, as Arena) has rested there since it opened */
  let edgeSince = toEnd() <= 2 ? performance.now() : 0
  let atEnd = false
  let ticks: Tick[] = []
  const armedAt = performance.now() + PEEK.ARM_MS
  const onWheel = (e: Event) => {
    const w = e as WheelEvent
    if (going || w.ctrlKey || blocked()) return
    let d = w.deltaY
    if (w.deltaMode === 1) d *= 16
    else if (w.deltaMode === 2) d *= k.clientHeight
    if (d === 0 || Math.abs(w.deltaX) > Math.abs(d)) return
    const now = w.timeStamp
    const a = Math.abs(d)
    /* +1: pushing towards the edge this card lives on, -1: away from it */
    const sign = (d > 0 ? 1 : -1) * (start ? -1 : 1)
    const fresh = now - lastWheel > PEEK.CHAIN_GAP_MS || sign !== lastDir
    lastWheel = now
    lastDir = sign
    const left = toEnd()
    if (left > 2) edgeSince = 0
    else if (!edgeSince) edgeSince = now
    if (fresh) {
      ticks = []
      atEnd = sign > 0 && left <= PEEK.NEAR_END && now >= armedAt
    }
    ticks.push({ t: now, a })
    while (ticks[0]!.t < now - 200) ticks.shift()
    if (sign < 0) {
      /* scrolling back up eats the pull */
      if (T > 0) {
        const eat = Math.min(R, PEEK.BACK_OUT * a)
        T = R -= eat
        j = Math.min(j, -eat / 0.016)
        drain()
      }
      return
    }
    const { ratio, settled } = trend(ticks, now)
    if (!atEnd) {
      if (!(left <= 1) || !settled || !(ratio >= PEEK.REARM) || !(a >= 3) || !(now >= armedAt)) return
      atEnd = true
    }
    if (!(ratio >= (settled ? PEEK.DRIVEN : PEEK.DRIVEN_EARLY))) return
    /* intent: rested here a moment first, and (at the top) a hand's worth of events, not a notch */
    if (!edgeSince || now - edgeSince < (start ? PEEK.DWELL_START : PEEK.DWELL_END)) return
    if (start && ticks.length < PEEK.START_EVENTS) return
    const beyond = a - Math.max(0, left)
    if (beyond <= 0) return
    T = Math.min(PEEK.COMMIT, T + Math.min(beyond, PEEK.STEP_MAX) * (start ? PEEK.GAIN_START : PEEK.GAIN))
    hold = PEEK.HOLD_FINE_MS
    heldAt = performance.now()
    if (mode === 'drain') j = Math.max(0, j)
    mode = 'follow'
    if (T >= PEEK.COMMIT) commit(true, Math.max(0, j) * slope(R, view()))
    else run()
  }

  /* at the end when the page last scrolled, and where: a page that grows keeps you at its end, but only if nothing
     else has moved the scroll since (a page that swaps its content and scrolls itself to the top must stay there) */
  let stuck = false
  let stuckAt = -1
  const onScroll = () => {
    const left = toEnd()
    stuck = !start && left <= 2 && k.scrollTop > 0
    stuckAt = stuck ? k.scrollTop : -1
    if (left > 2) edgeSince = 0
    else if (!edgeSince) edgeSince = performance.now()
    if (!going && mode === 'follow' && left > 2) drain()
    near(left)
  }

  /* the gap + show distance (CSS custom properties): read once and again on resize, never on a scroll event */
  let reachCache = -1
  const reachPx = () => {
    if (reachCache < 0) {
      const cs = getComputedStyle(root)
      reachCache = (parseFloat(cs.getPropertyValue('--peek-gap')) || 0) + Math.max(0, parseFloat(cs.getPropertyValue('--peek-show')) || 0)
    }
    return reachCache
  }

  /** how near the end is the page: the card starts to lean in within the gap + show of it */
  const near = (left: number) => {
    if (going) return
    if (start) {
      for (const el of chrome) el.toggleAttribute('data-shown', R > 0.5)
      return
    }
    const reach = reachPx()
    const was = approach
    approach = k.scrollHeight > k.clientHeight + reach && reach > 0 ? clamp01(1 - left / reach) : 0
    for (const el of chrome) el.toggleAttribute('data-shown', approach > 0.92 || R > 0.5)
    if (approach !== was && mode === 'idle') {
      paint()
      if (approach === 0 && R === 0) stageDown()
    }
  }

  const onVisible = () => {
    if (document.hidden && !going) {
      stop()
      T = R = j = 0
      paint()
      stageDown()
    }
  }

  const ro = new ResizeObserver(() => {
    reachCache = -1
    if (going) return
    fit()
    seat()
    if (stuck && Math.abs(k.scrollTop - stuckAt) < 1 && toEnd() > 2) k.scrollTop = k.scrollHeight
  })
  ro.observe(pageEl)
  ro.observe(k)
  fit()
  seat()
  near(toEnd())

  /* capture: a card that stops the event's bubbling (or scrolls something of its own) must not cost the student the pull */
  sc.events.addEventListener('wheel', onWheel, { passive: true, capture: true })
  sc.events.addEventListener('scroll', onScroll, { passive: true })
  document.addEventListener('visibilitychange', onVisible)

  return {
    go: (byKey) => commit(!byKey),
    seat,
    sync: () => near(toEnd()),
    destroy: () => {
      sc.events.removeEventListener('wheel', onWheel, { capture: true })
      sc.events.removeEventListener('scroll', onScroll)
      document.removeEventListener('visibilitychange', onVisible)
      ro.disconnect()
      stop()
      window.clearTimeout(giveUp)
      lock(false)
      cancelFlight()
      stageDown()
      setProgress(0)
      going = false
    },
  }
}
