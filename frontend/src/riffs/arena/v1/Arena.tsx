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
import TopBar from '@/base/TopBar'
import { useTrack } from '@/base/store'
import Icon from '@/base/Icon'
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
import { EnterKey, Record, Ring, Roster, Tape, hardest, type Bell, type Opponent, type PlayedMatch } from '@/base/arena'
import type { MoodId } from '@/base/moods'
import MockRoom from './Mock'
import TalkRoom from './Talk'
import PracticeRoom from './Practice'
import SprintRoom from './Sprint'
import SheetRoom from './studio/Sheet'
import CanvasRoom from './studio/Canvas'
import PadRoom from './studio/Pad'
import PitchRoom from './studio/Pitch'
import { GOALS, OFFERS, ROOMS, STUDIO, type GoalId } from './data'
import { axesLive, loadHome, playedOf, type ApiHome } from './api'
import { Loading, Notice, fresh } from './Wait'

/** where each room opens in /mvp; the three /mvp doesn't have yet say so */
const ROUTE: Record<string, string> = {
  oa: 'arena/mock', osmid: 'arena/mock/os-midsem', tech: 'arena/room/tech', viva: 'arena/room/viva', pitch: 'arena/room/pitch',
  prof: 'arena/room/prof', trees: 'arena/practice/trees', sprint: 'arena/studio/game',
  rapid: 'arena/rapid', gate: 'arena/gate', quanttest: 'arena/quant',
}
const STUDIO_ROUTE: Record<string, string> = { game: 'arena/studio/game', sheet: 'arena/studio/sheet', canvas: 'arena/studio/canvas', pad: 'arena/studio/pad', talk: 'arena/studio/talk' }

/** the bell, in ms: how long the ring is set (the slide waits on it) before Go */
const BELL = { set: 560 }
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

function Home({ goal, setGoal, onEnter, home }: { goal: GoalId; setGoal: (g: GoalId) => void; onEnter: (id: string, from: Element) => void; home: ApiHome }) {
  const offer = OFFERS[goal]
  const [pick, setPick] = useState(offer.next)
  const [more, setMore] = useState(false)
  const [bell, setBell] = useState<Bell>('idle')
  const [looked, setLooked] = useState(false)
  const [open, setOpen] = useState<PlayedMatch | null>(null)

  const o = ROOMS[pick] ?? ROOMS[offer.next]!
  const axes = axesLive(goal, o, home.levels)
  const up = home.upcoming
  const PLAYED = playedOf(home.played)
  const counted = PLAYED.filter((m) => m.state === 'counted').length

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
            <div className="ar1-sub">For <GoalMenu goal={goal} setGoal={setGoal} /> {up && <><span className="ar1-dot" aria-hidden="true">·</span> {up.name ? `your ${up.name} exam` : 'your next exam'} in {up.days} days</>}</div>
          </header>
          <div className="ar1-roster">
            <Roster groups={groups} sel={pick} onPick={pick_} axes={(r) => axesLive(goal, r, home.levels)} more={{ n: offer.ask.length, open: more, onToggle: fold }} />
          </div>
          {/* the Studio: five workspaces, one cell each, the line of what's in it a hover away */}
          <nav className="ar1-studio" aria-labelledby="ar1-studio">
            <span id="ar1-studio" className="ak-roster-word">Studio</span>
            <div className="ar1-tools">
              {STUDIO.map((t) => (
                <a key={t.id} className="ar1-tool" href={`#${STUDIO_ROUTE[t.id]}`} data-tip={t.what} style={{ '--ar1-tint': TINT(t.tint) } as CSSProperties}>
                  <span className="ar1-tool-ic"><Icon name={t.icon} size={18} /></span>
                  <b>{t.word}</b>
                </a>
              ))}
            </div>
          </nav>
        </div>

        <section className="ar1-stage" data-bell={bell} aria-label="The match">
          {/* the record, up top on the right: every match so far, one cell each */}
          <section className="ar1-played" aria-labelledby="ar1-played">
            <h2 id="ar1-played">Played <span>{PLAYED.length} · {counted} counted</span></h2>
            {PLAYED.length ? <Record matches={PLAYED} onOpen={setOpen} say /> : <p className="an-meta">Nothing played yet. Your record starts with your first match.</p>}
          </section>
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

export default function Arena() {
  useTrack(mvpDials)
  const hash = useHash()
  /* the record, read from the server each time the page is the home (and once on a direct link into a room) */
  const [home, setHome] = useState<ApiHome | null>(null)
  const [failed, setFailed] = useState(false)
  const [pickedGoal, setPickedGoal] = useState<GoalId | null>(null)
  const room = hash.startsWith('arena/')
  const read = () => {
    setFailed(false)
    loadHome().then((h) => { fresh.levels = null; setHome(h) }).catch(() => setFailed(true))
  }
  useEffect(read, [room])
  const goal: GoalId = pickedGoal ?? home?.goal ?? 'backend'
  const setGoal = setPickedGoal
  const levels = home?.levels ?? {}
  const mock = hash.startsWith('arena/mock')
  const talkId = hash.startsWith('arena/room/') ? hash.split('/')[2]! : null
  const talkOpp = talkId ? ROOMS[talkId] : undefined
  const talkAxes = talkOpp ? axesLive(goal, talkOpp, levels) : []
  const talkAxis = hardest(talkAxes) ?? talkAxes[0]
  const practiceOpp = hash.startsWith('arena/practice/') ? ROOMS[hash.split('/')[2]!] : undefined
  const game = hash === 'arena/studio/game'
  const ws = hash.startsWith('arena/studio/') ? hash.split('/')[2] : null
  const leave = () => (location.hash = '')
  /* rooms only /mvp draws (rapid fire, GATE, Quant, a report) don't read the record, so they open without waiting for it */
  const plain = room && !mock && !practiceOpp && !game && !ws && !(talkOpp && talkAxis)
  /* a studio is a workspace you sit in: full screen, no header, nav or dock (the lead's ask, 5 Dec) */
  const studio = !!ws
  useEffect(() => {
    const d = document.documentElement.dataset
    if (!studio) return void delete d.studio
    d.studio = ''
    agent.open = false
    return () => void delete d.studio
  }, [studio])
  const sprintAxes = axesLive(goal, ROOMS.sprint!, levels)
  const sprintAxis = hardest(sprintAxes) ?? sprintAxes[0]!
  const mockOpp = ROOMS[hash === 'arena/mock/os-midsem' ? 'osmid' : 'oa']!
  const mockAxes = axesLive(goal, mockOpp, levels)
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

  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={studio ? null : <TopBar screen="arena" />} look={mvpDials.surfaceLook}>
        {/* Arena is one view and its rooms are sessions: the place peeks (pull to the next place) hold off here */}
        <span data-peek-hold="start end" hidden />
        {plain ? (
          <ArenaScreen />
        ) : !home ? (
          failed
            ? <Notice title="Your record didn’t load." line="The server couldn’t be reached, so nothing here would be true. Nothing was lost." onRetry={read} onLeave={() => { location.hash = '' }} />
            : <Loading steps={[{ label: 'Reading your record', secs: 1 }]} />
        ) : mock ? (
          <MockRoom key={hash} o={mockOpp} goal={goal} levels={levels} paper={hash.split('/')[2]} axis={mockAxis} onLeave={() => (location.hash = '')} />
        ) : practiceOpp ? (
          <PracticeRoom key={hash} o={practiceOpp} room={hash.split('/')[2]!} onLeave={() => (location.hash = '')} />
        ) : game ? (
          <SprintRoom key={hash} o={ROOMS.sprint!} goal={goal} levels={levels} axis={sprintAxis} onLeave={() => (location.hash = '')} />
        ) : ws === 'sheet' ? (
          <SheetRoom key={hash} goal={goal} onLeave={leave} />
        ) : ws === 'canvas' ? (
          <CanvasRoom key={hash} goal={goal} onLeave={leave} />
        ) : ws === 'pad' ? (
          <PadRoom key={hash} goal={goal} upcoming={home.upcoming} onLeave={leave} />
        ) : ws === 'talk' ? (
          <PitchRoom key={hash} goal={goal} onLeave={leave} />
        ) : talkOpp && talkAxis ? (
          <TalkRoom key={hash} o={talkOpp} room={talkId!} goal={goal} levels={levels} axis={talkAxis} onLeave={() => (location.hash = '')} />
        ) : room ? <ArenaScreen /> : <Home key={goal} goal={goal} setGoal={setGoal} onEnter={enter} home={home} />}
      </Surface>
      {!studio && <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />}
      <GlassPills />
      <Toaster />
    </Mvp.Provider>
  )
}

