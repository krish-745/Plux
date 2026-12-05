/**
 * Arena riff v1, in the real /mvp shell (TopBar, agent layer, glass pills, toaster, /mvp's own ground). Only the page
 * is new. Arena draws in cells, not cards (the lead: Today owns the cards). The header is Notebook's: the question,
 * then one line with the goal changed in place (the kit's dropdown). Under it:
 *
 *   the roster  every opponent as a quiet row: its icon in its tint, its name, a lean mark (the tape in miniature, amber
 *               where it pushes past you) and its minutes. Arrows move the pick.
 *   the stage   the tape, large: you and the opponent named over the two columns, the goal's axes between, the gap in
 *               amber. Under it the way in, with the terms as marks on it.
 *   played      up top on the right, over the ring: the record, every match as a cell (the proof graph's grammar).
 *   studio      under the roster: the five workspaces as one row of cells. The whole page is one view, no scroll.
 *
 * The way in is the authored moment, the bell. The slide is pulled: the spotlight comes up, the page around the ring
 * dims, Plux says Touch gloves. Then Go: the tape's two sides lunge at the spine and recoil, the ropes twang, the slide's
 * check glides to the middle, and the design system's page turn (sweepInto) rings out of it into the room. Rooms are
 * /mvp's (#arena/...).
 */
import '@/funda/register'
import '@/funda/tokens.css'
import '@fontsource-variable/gabarito'
import '@fontsource-variable/geist'
import '@fontsource-variable/onest'
import '@/base/transitions.css'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import '@/base/assets.css'
import '@/base/glass/glass.tw.css'
import '@/base/glass/glass.css'
import '@/base/look'
import '@/base/theme'
import '@/mvp/mvp.css'
import '@/mvp/holo/holo.css'
import '@/mvp/holo/pack.css'
import './arena.css'
import './studio/full.css'
import { useEffect, useState, type CSSProperties } from 'react'
import { subscribe } from 'valtio/vanilla'
import Sky from '@/base/Sky'
import { goPlace, placeSeen } from '@/base/placeNav'
import { placeHref } from '@/base/places'
import { hushWheel, nextPlace, prevPlace } from '@/base/peek/PlacePeek'
import TopBar from '@/base/TopBar'
import { useTrack } from '@/base/store'
import Icon from '@/base/Icon'
import { ENTER, Entering, type EnteringPhase } from '@/base/Entering'
import { GlassDropdownMenu, GlassDropdownMenuContent, GlassDropdownMenuItem, GlassDropdownMenuTrigger, GlassPills, Toaster, sweepInto, toast } from '@/base/glass'
import { SideSheet } from '@/base/Sheet'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import { agent } from '@/agent/agent'
import ArenaScreen from '@/mvp/ArenaScreen'
import { EnterKey, Ring, Roster, Tape, hardest, type Bell, type Opponent, type PlayedMatch } from '@/base/arena'
import type { MoodId } from '@/base/moods'
import MockRoom from './Mock'
import TalkRoom from './Talk'
import PracticeRoom from './Practice'
import SprintRoom from './Sprint'
import SheetRoom from './studio/Sheet'
import CanvasRoom from './studio/Canvas'
import PadRoom from './studio/Pad'
import PitchRoom from './studio/Pitch'
import { GOALS, OFFERS, PLAYED, ROOMS, STUDIO, UPCOMING, axesFor, type GoalId } from './data'

/** where each room opens in /mvp; the three /mvp doesn't have yet say so */
const ROUTE: Record<string, string> = {
  oa: 'arena/mock', osmid: 'arena/mock/os-midsem', tech: 'arena/room/tech', viva: 'arena/room/viva', pitch: 'arena/room/pitch',
  prof: 'arena/room/prof', trees: 'arena/practice/trees', sprint: 'arena/studio/game',
}
const STUDIO_ROUTE: Record<string, string> = { game: 'arena/studio/game', sheet: 'arena/studio/sheet', canvas: 'arena/studio/canvas', pad: 'arena/studio/pad', talk: 'arena/studio/talk' }

/** the bell, in ms: how long the ring is set (the slide waits on it) before Go */
const BELL = { set: 560 }
/** What each workspace is doing while it is made ready: three steps, in its own words. */
const STUDIO_STEPS: Record<string, readonly string[]> = {
  game: ['Shuffling 80 sums', 'Setting your ghost', 'Starting the clock'],
  sheet: ['Filling in the numbers', 'Linking the formulas', 'Checking the totals'],
  canvas: ['Laying out the sign-up screen', 'Marking what’s broken', 'Setting out your pens'],
  pad: ['Opening a clean page', 'Setting the 150-word line', 'Writing both prompts'],
  talk: ['Finding your angel investor', 'Reading your pitch notes', 'Warming up the mic'],
}

const TINT = (t: Opponent['tint']) => (t === 'paper' ? 'var(--note)' : `var(--c-${t})`)

function useHash() {
  const read = () => (typeof location === 'undefined' ? '' : location.hash.slice(1))
  const [h, setH] = useState(read)
  useEffect(() => {
    const on = () => setH(read())
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  return h
}

/** the goal, said in the subtitle and changed right there: the kit's dropdown on a quiet key */
function GoalMenu({ goal, setGoal }: { goal: GoalId; setGoal: (g: GoalId) => void }) {
  const word = GOALS.find((g) => g.id === goal)!.word
  return (
    <GlassDropdownMenu>
      <GlassDropdownMenuTrigger className="ar1-goal">
        {word} <Icon name="chev" size={14} style={{ rotate: '90deg' }} />
      </GlassDropdownMenuTrigger>
      <GlassDropdownMenuContent align="start">
        {GOALS.map((g) => (
          <GlassDropdownMenuItem key={g.id} onClick={() => setGoal(g.id)}>
            <span className="ar1-goal-tick">{g.id === goal && <Icon name="check" size={14} />}</span>
            {g.word}
          </GlassDropdownMenuItem>
        ))}
      </GlassDropdownMenuContent>
    </GlassDropdownMenu>
  )
}

/**
 * One Plux (taste.md: the mascot lives once, in the header). Plux's home is the top-right of the header; on Arena it
 * walks out of there and onto the ring to referee, and the header spot stands empty until it goes back (when the
 * student leaves the ring). First visit: it flies the path (a FLIP from the header face to the ring's), then its call
 * appears. A revisit or reduced motion: it's simply on the ring. Tapping the referee is tapping the header Plux.
 */
function usePluxToRing() {
  const [at, setAt] = useState<'home' | 'ring'>(() => (placeSeen('arena') ? 'ring' : 'home'))
  useEffect(() => {
    const root = document.documentElement
    const ref = document.querySelector<HTMLElement>('.ar1-stage .ak-ring-ref')
    const ask = () => document.querySelector<HTMLElement>('.mascot')?.click()
    const key = (e: KeyboardEvent) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), ask())
    if (ref) {
      ref.setAttribute('role', 'button')
      ref.tabIndex = 0
      ref.setAttribute('aria-label', 'Ask Plux')
      ref.addEventListener('click', ask)
      ref.addEventListener('keydown', key)
    }
    let anim: Animation | null = null
    const quiet = placeSeen('arena') || matchMedia('(prefers-reduced-motion: reduce)').matches
    const t = setTimeout(() => {
      root.dataset.pluxOut = ''
      const from = document.querySelector('.mascot')?.getBoundingClientRect()
      const to = ref?.getBoundingClientRect()
      if (!quiet && ref && from && to && from.width && to.width) {
        const dx = from.left + from.width / 2 - (to.left + to.width / 2)
        const dy = from.top + from.height / 2 - (to.top + to.height / 2)
        const s = from.width / to.width
        /* out of the header and down in an arc: it lifts a little first, then drops onto the back ropes */
        anim = ref.animate(
          [
            { transform: `translate(${dx}px, ${dy}px) scale(${s})`, opacity: 1 },
            { transform: `translate(${dx * 0.55}px, ${dy * 0.7 - 36}px) scale(${(s + 1) / 2})`, offset: 0.45 },
            { transform: 'none', opacity: 1 }
          ],
          { duration: 640, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
        )
        anim.onfinish = () => setAt('ring')
      } else setAt('ring')
    }, quiet ? 0 : 420)
    return () => {
      clearTimeout(t)
      anim?.cancel()
      delete root.dataset.pluxOut
      ref?.removeEventListener('click', ask)
      ref?.removeEventListener('keydown', key)
    }
  }, [])
  return at
}

const TICK_WORD: Record<PlayedMatch['state'], string> = { counted: 'Counted', practice: 'Practice', split: 'Split', grading: 'Grading' }

function Jumbotron({ o, onOpen }: { o: Opponent; onOpen: (m: PlayedMatch) => void }) {
  const counted = PLAYED.filter((m) => m.state === 'counted').length
  const ticks = [...PLAYED].reverse()
  const line = (copy: boolean) => (
    <span className="ar1-tron-run" aria-hidden={copy || undefined}>
      {ticks.map((m) => (
        <span key={m.id} className="ar1-tron-tick" data-state={m.state}>
          <b>{TICK_WORD[m.state]}</b> {m.o.title}, {m.when.toLowerCase()}. {m.headline}
        </span>
      ))}
    </span>
  )
  return (
    <section className="ar1-tron" aria-label="The arena's screens">
      <div className="ar1-tron-cube">
        {/* left screen: the record, a cell a match, each opening its report */}
        <div className="ar1-tron-face ar1-tron-l">
          <div className="ar1-tron-screen">
            <small>Played</small>
            <b className="ar1-tron-num">{PLAYED.length}</b>
            <ol className="ar1-tron-cells" aria-label={`${PLAYED.length} matches played`}>
              {PLAYED.map((m) => (
                <li key={m.id}>
                  <button type="button" data-state={m.state} aria-label={`${m.o.title}, ${m.when}: ${TICK_WORD[m.state]}. ${m.headline}`} data-tip={`${m.o.title}, ${m.when.toLowerCase()}`} onClick={() => onOpen(m)} />
                </li>
              ))}
            </ol>
          </div>
        </div>
        {/* the main screen: who you face next, loud */}
        <div className="ar1-tron-face ar1-tron-main">
          <div className="ar1-tron-screen" key={o.id}>
            <small>Next opponent</small>
            <span className="ar1-tron-opp">
              <span className="ar1-tron-ic"><Icon name={o.icon} size={22} /></span>
              <b>{o.title}</b>
            </span>
            <span className="ar1-tron-meta">{o.who} · {o.mins} min{o.timed ? ' · timed' : ''}</span>
          </div>
        </div>
        {/* right screen: what counted */}
        <div className="ar1-tron-face ar1-tron-r">
          <div className="ar1-tron-screen">
            <small>Counted</small>
            <b className="ar1-tron-num is-amber">{counted}</b>
            <span className="ar1-tron-meta">of {PLAYED.length} toward proof</span>
          </div>
        </div>
      </div>
      {/* the ring of LEDs under it: every match, newest first */}
      <div className="ar1-tron-band">
        <div className="ar1-tron-roll">
          {line(false)}
          {line(true)}
        </div>
      </div>
    </section>
  )
}

function Home({ goal, setGoal, onEnter, onStudio }: { goal: GoalId; setGoal: (g: GoalId) => void; onEnter: (id: string, from: Element) => void; onStudio: (id: string) => void }) {
  const offer = OFFERS[goal]
  const [pick, setPick] = useState(offer.next)
  const [more, setMore] = useState(false)
  const [bell, setBell] = useState<Bell>('idle')
  const [looked, setLooked] = useState(false)
  const [open, setOpen] = useState<PlayedMatch | null>(null)

  const o = ROOMS[pick] ?? ROOMS[offer.next]!
  const axes = axesFor(goal, o)
  const up = UPCOMING[goal]

  const groups = [
    { word: 'Up next', items: [ROOMS[offer.next]!] },
    { word: 'Picked for you', items: offer.first.map((id) => ROOMS[id]!) },
    { word: 'Also', items: offer.also.map((id) => ROOMS[id]!) },
    ...(more ? [{ word: 'On request', items: offer.ask.map((id) => ROOMS[id]!) }] : []),
  ]

  /* the fold opens in place: the roster scrolls (the page never does), down to the rooms it just showed */
  const fold = () => {
    setMore((m) => !m)
    requestAnimationFrame(() => {
      const list = document.querySelector('.ar1-roster')
      list?.scrollTo({ top: more ? 0 : list.scrollHeight, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
    })
  }

  const hard = hardest(axes)
  /* the referee's call: the one thing to watch, then the bell's two words */
  const call = bell === 'set' ? 'Touch gloves.' : bell === 'go' ? 'Go!' : hard ? `${hard.k}. Keep your guard up.` : 'Even match. Your call.'
  const mood: MoodId = bell === 'go' ? 'almost' : bell === 'set' || looked ? 'looking' : 'listening'
  const pick_ = (id: string) => {
    if (id === pick || bell !== 'idle') return
    setPick(id)
    setLooked(true)
  }
  useEffect(() => {
    if (!looked) return
    const t = setTimeout(() => setLooked(false), 900)
    return () => clearTimeout(t)
  }, [looked, pick])

  const plux = usePluxToRing()

  /* the bell: the slide waits on Touch gloves, then Go (the clash); the page turns once its check rests in the middle */
  const go = () => new Promise<void>((done) => {
    setBell('set')
    setTimeout(() => { setBell('go'); done() }, BELL.set)
  })

  return (
    <main className="ar1-page" data-bell={bell}>
      <div className="ar1-field">
        <div className="ar1-side">
          <header className="ar1-head">
            <h1>Who do you want to face?</h1>
            <div className="ar1-sub">For <GoalMenu goal={goal} setGoal={setGoal} /> <span className="ar1-dot" aria-hidden="true">·</span> {up.t} in {up.days} days</div>
          </header>
          <div className="ar1-roster">
            <Roster groups={groups} sel={pick} onPick={pick_} axes={(r) => axesFor(goal, r)} more={{ n: offer.ask.length, open: more, onToggle: fold }} />
          </div>
          {/* the Studio: five workspaces, one cell each, the line of what's in it a hover away */}
          <nav className="ar1-studio" aria-labelledby="ar1-studio">
            <span id="ar1-studio" className="ak-roster-word">Studio</span>
            <div className="ar1-tools">
              {STUDIO.map((t) => (
                <a
                  key={t.id}
                  className="ar1-tool"
                  href={`#${STUDIO_ROUTE[t.id]}`}
                  data-tip={t.what}
                  style={{ '--ar1-tint': TINT(t.tint) } as CSSProperties}
                  onClick={(e) => {
                    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return
                    e.preventDefault()
                    onStudio(t.id)
                  }}
                >
                  <span className="ar1-tool-ic"><Icon name={t.icon} size={18} /></span>
                  <b>{t.word}</b>
                </a>
              ))}
            </div>
          </nav>
        </div>

        <section className="ar1-stage" data-bell={bell} data-plux={plux} aria-label="The match">
          {/* the record hangs over the ring like an arena's screen cube (lead, 5 Dec: WWE's big screens): played on the
              left face, the cells in the middle, counted on the right, and every match running on the band under it */}
          <Jumbotron o={o} onOpen={setOpen} />
          <Ring
            bell={bell}
            referee={{ call, mood }}
            you={{ label: 'You', tip: 'Your levels, from your graded rounds' }}
            them={{ id: o.id, tint: TINT(o.tint), label: o.title, tip: o.who }}
            foot={<EnterKey o={o} onEnter={go} onSettled={(el) => onEnter(o.id, el)} disabled={bell !== 'idle'} rules={o.rules} />}
          >
            <Tape axes={axes} tint={o.tint} scan={`${goal}:${o.id}`} />
          </Ring>
        </section>
      </div>

      <SideSheet open={!!open} onOpenChange={(v) => !v && setOpen(null)} title={open?.o.title ?? ''} icon="flag">
        {open && (
          <div className="ar1-report">
            <span className="ui-status" data-state={open.state === 'counted' ? 'done' : 'idle'}>{open.when}</span>
            <p className="ar1-report-head">{open.headline}</p>
          </div>
        )}
      </SideSheet>
    </main>
  )
}

/** Can this element, or one it sits in, still scroll that way? Then the wheel is its own (the roster, a sheet). */
function scrollsWithin(el: Element | null, dy: number) {
  for (let n = el; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
    const oy = getComputedStyle(n).overflowY
    if ((oy === 'auto' || oy === 'scroll') && n.scrollHeight > n.clientHeight + 1) {
      if (dy > 0 ? n.scrollTop + n.clientHeight < n.scrollHeight - 1 : n.scrollTop > 0) return true
    }
  }
  return false
}

/** Arena's view never scrolls: a scroll down on it opens the next place (Notebook), a scroll up the one before (the
    Board), at once, with no pull card first (lead, 5 Dec). One mouse notch or a short trackpad flick is enough; the
    rest of the flick is swallowed so it doesn't scroll the place that opens. Off in a room, while a studio opens, over
    an open sheet, and in anything that still scrolls itself. */
function useScrollOn(on: boolean) {
  useEffect(() => {
    if (!on) return
    let sum = 0
    let last = 0
    let gone = false
    const onWheel = (e: WheelEvent) => {
      if (gone || e.ctrlKey) return
      const dy = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1)
      if (!dy || Math.abs(dy) < Math.abs(e.deltaX)) return
      const at = e.target as Element | null
      if (at?.closest?.('[role="dialog"], [data-entering]') || document.querySelector('[role="dialog"]') || scrollsWithin(at, dy)) return
      if (e.timeStamp - last > 240 || Math.sign(dy) !== Math.sign(sum)) sum = 0
      last = e.timeStamp
      sum += dy
      if (Math.abs(sum) < 60) return
      const to = sum > 0 ? nextPlace('arena') : prevPlace('arena')
      if (!to) return
      gone = true
      hushWheel()
      void goPlace(placeHref(to.id))
    }
    addEventListener('wheel', onWheel, { passive: true })
    return () => removeEventListener('wheel', onWheel)
  }, [on])
}

export default function Arena() {
  useTrack(mvpDials)
  const hash = useHash()
  const [goal, setGoal] = useState<GoalId>('backend')
  const room = hash.startsWith('arena/')
  const mock = hash.startsWith('arena/mock')
  const talkId = hash.startsWith('arena/room/') ? hash.split('/')[2]! : null
  const talkOpp = talkId ? ROOMS[talkId] : undefined
  const talkAxes = talkOpp ? axesFor(goal, talkOpp) : []
  const talkAxis = hardest(talkAxes) ?? talkAxes[0]
  const practiceOpp = hash.startsWith('arena/practice/') ? ROOMS[hash.split('/')[2]!] : undefined
  const game = hash === 'arena/studio/game'
  const ws = hash.startsWith('arena/studio/') ? hash.split('/')[2] : null
  const leave = () => (location.hash = '')
  /* a studio is a workspace you sit in: full screen, no header, nav or dock (the lead's ask, 5 Dec) */
  const studio = !!ws
  useEffect(() => {
    const d = document.documentElement.dataset
    if (!studio) return void delete d.studio
    d.studio = ''
    agent.open = false
    return () => void delete d.studio
  }, [studio])
  const sprintAxes = axesFor(goal, ROOMS.sprint!)
  const sprintAxis = hardest(sprintAxes) ?? sprintAxes[0]!
  const mockOpp = ROOMS[hash === 'arena/mock/os-midsem' ? 'osmid' : 'oa']!
  const mockAxes = axesFor(goal, mockOpp)
  const mockAxis = hardest(mockAxes) ?? mockAxes[0]!
  useDials(true)
  useEffect(() => {
    const d = document.documentElement.dataset
    d.edition = 'mvp'
    d.screen = 'arena'
  }, [])
  useEffect(() => {
    const brace = () => { if (logo.override === 'auto') logo.override = 'braced' }
    brace()
    return subscribe(logo, brace)
  }, [])
  useEffect(() => { scrollTo(0, 0) }, [room])

  /* the way in: the design system's page turn, a ring out of the slide's Go (resting in the middle), the room behind it */
  const enter = (id: string, from: Element) => {
    const route = ROUTE[id]
    if (!route) {
      toast('This room opens in the next riff')
      return
    }
    sweepInto(() => (location.hash = route), { from })
  }

  /* a studio is made ready in front of you (Entering): the page goes behind the scrim, the frame runs its steps under
     the border beam, then opens out to the edges and you are in (lead, 5 Dec: "it should feel like an experience").
     No lean or ripple on the way in. */
  const [opening, setOpening] = useState<{ id: string; at: number; phase: EnteringPhase } | null>(null)
  useScrollOn(!room && !opening)
  const openStudio = (id: string) => {
    const route = STUDIO_ROUTE[id]
    if (!route || opening) return
    const steps = STUDIO_STEPS[id] ?? ['Setting up']
    const at = (ms: number, f: () => void) => setTimeout(f, ms)
    setOpening({ id, at: 0, phase: 'work' })
    const lead = 600
    steps.forEach((_, i) => i && at(lead + i * ENTER.step, () => setOpening((o) => o && { ...o, at: i })))
    const ready = lead + steps.length * ENTER.step
    at(ready, () => setOpening((o) => o && { ...o, at: steps.length }))
    at(ready + 380, () => setOpening((o) => o && { ...o, phase: 'open' }))
    at(ready + 380 + ENTER.open, () => {
      location.hash = route
      setOpening((o) => o && { ...o, phase: 'out' })
    })
    at(ready + 380 + ENTER.open + ENTER.out, () => setOpening(null))
  }

  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={studio ? null : <TopBar screen="arena" />} look={mvpDials.surfaceLook}>
        {mock ? (
          <MockRoom key={hash} o={mockOpp} paper={hash.split('/')[2]} axis={mockAxis} onLeave={() => (location.hash = '')} />
        ) : practiceOpp ? (
          <PracticeRoom key={hash} o={practiceOpp} onLeave={() => (location.hash = '')} />
        ) : game ? (
          <SprintRoom key={hash} o={ROOMS.sprint!} axis={sprintAxis} onLeave={() => (location.hash = '')} />
        ) : ws === 'sheet' ? (
          <SheetRoom key={hash} goal={goal} onLeave={leave} />
        ) : ws === 'canvas' ? (
          <CanvasRoom key={hash} goal={goal} onLeave={leave} />
        ) : ws === 'pad' ? (
          <PadRoom key={hash} goal={goal} onLeave={leave} />
        ) : ws === 'talk' ? (
          <PitchRoom key={hash} goal={goal} onLeave={leave} />
        ) : talkOpp && talkAxis ? (
          <TalkRoom key={hash} o={talkOpp} axis={talkAxis} onLeave={() => (location.hash = '')} />
        ) : room ? <ArenaScreen /> : <Home key={goal} goal={goal} setGoal={setGoal} onEnter={enter} onStudio={openStudio} />}
        {/* Arena is one screen that never scrolls (lead, 5 Dec): no pull cards, a scroll on its view changes place
            straight away (useScrollOn, below). The marker goes after the page: first, it was taken for the page and
            the pull cards were seated above a room. */}
        <span data-peek-hold="start end" hidden />
      </Surface>
      {!studio && <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />}
      {opening && (() => {
        const t = STUDIO.find((x) => x.id === opening.id)!
        return <Entering art={<Icon name={t.icon} size={28} />} title={t.what} steps={STUDIO_STEPS[t.id] ?? ['Setting up']} at={opening.at} phase={opening.phase} tint={TINT(t.tint)} />
      })()}
      <GlassPills />
      <Toaster />
    </Mvp.Provider>
  )
}

