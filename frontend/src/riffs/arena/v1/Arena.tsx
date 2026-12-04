/**
 * Arena riff v1, in the real /mvp shell (TopBar, agent layer, glass pills, toaster, /mvp's own ground). Only the page
 * is new. Arena draws in cells, not cards (the lead: Today owns the cards). The header is Notebook's: the question,
 * then one line with the goal changed in place (the kit's dropdown). Under it:
 *
 *   the roster  every opponent as a quiet row: its icon in its tint, its name, a lean mark (the tape in miniature, amber
 *               where it pushes past you) and its minutes. Arrows move the pick.
 *   the stage   the tape, large: you and the opponent named over the two columns, the goal's axes between, the gap in
 *               amber. Under it the way in, with the terms as marks on it.
 *   below       the record (every match as a cell, the proof graph's grammar) and the Studio's five workspaces.
 *
 * The way in is the authored moment: a mock that counts starts on the glass slide; the tape's two sides close on the
 * spine, and the design system's ripple (gatherPage) takes the page into the room. Rooms are /mvp's (#arena/...).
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
import { useEffect, useState, type CSSProperties } from 'react'
import { subscribe } from 'valtio/vanilla'
import Sky from '@/base/Sky'
import TopBar from '@/base/TopBar'
import { useTrack } from '@/base/store'
import Icon from '@/base/Icon'
import { GlassDropdownMenu, GlassDropdownMenuContent, GlassDropdownMenuItem, GlassDropdownMenuTrigger, GlassPills, Toaster, toast } from '@/base/glass'
import { gatherPage, GATHER } from '@/base/glass/glass-gather'
import { SideSheet } from '@/base/Sheet'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import ArenaScreen from '@/mvp/ArenaScreen'
import { EnterKey, Record, Ring, Roster, Tape, hardest, type Bell, type Opponent, type PlayedMatch } from '@/base/arena'
import type { MoodId } from '@/base/moods'
import MockRoom from './Mock'
import TalkRoom from './Talk'
import PracticeRoom from './Practice'
import SprintRoom from './Sprint'
import { GOALS, OFFERS, PLAYED, ROOMS, STUDIO, UPCOMING, axesFor, type GoalId } from './data'

/** where each room opens in /mvp; the three /mvp doesn't have yet say so */
const ROUTE: Record<string, string> = {
  oa: 'arena/mock', osmid: 'arena/mock/os-midsem', tech: 'arena/room/tech', viva: 'arena/room/viva', pitch: 'arena/room/pitch',
  prof: 'arena/room/prof', trees: 'arena/practice/trees', sprint: 'arena/studio/game',
}
const STUDIO_ROUTE: Record<string, string> = { game: 'arena/studio/game', sheet: 'arena/studio/sheet', canvas: 'arena/studio/canvas', pad: 'arena/studio/pad', talk: 'arena/room/pitch' }

/** the bell, in ms: how long the ring is set before the clash, and how long the clash rings before the ripple */
const BELL = { set: 520, go: 620 }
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

function Home({ goal, setGoal, onEnter }: { goal: GoalId; setGoal: (g: GoalId) => void; onEnter: (id: string) => void }) {
  const offer = OFFERS[goal]
  const [pick, setPick] = useState(offer.next)
  const [more, setMore] = useState(false)
  const [bell, setBell] = useState<Bell>('idle')
  const [looked, setLooked] = useState(false)
  const [open, setOpen] = useState<PlayedMatch | null>(null)

  const o = ROOMS[pick] ?? ROOMS[offer.next]!
  const axes = axesFor(goal, o)
  const up = UPCOMING[goal]
  const counted = PLAYED.filter((m) => m.state === 'counted').length

  const groups = [
    { word: 'Up next', items: [ROOMS[offer.next]!] },
    { word: 'Picked for you', items: offer.first.map((id) => ROOMS[id]!) },
    { word: 'Also', items: offer.also.map((id) => ROOMS[id]!) },
    ...(more ? [{ word: 'On request', items: offer.ask.map((id) => ROOMS[id]!) }] : []),
  ]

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

  /* the bell: the light comes up and the corners lift, the two sides clash at the spine, the ripple takes the page */
  const go = () => {
    if (bell !== 'idle') return
    setBell('set')
    setTimeout(() => setBell('go'), BELL.set)
    setTimeout(() => onEnter(o.id), BELL.set + BELL.go)
  }

  return (
    <main className="ar1-page">
      <header className="ar1-head">
        <h1>Who do you want to face?</h1>
        <div className="ar1-sub">For <GoalMenu goal={goal} setGoal={setGoal} /> <span className="ar1-dot" aria-hidden="true">·</span> {up.t} in {up.days} days</div>
      </header>

      <div className="ar1-field">
        <Roster groups={groups} sel={pick} onPick={pick_} axes={(r) => axesFor(goal, r)} more={{ n: offer.ask.length, open: more, onToggle: () => setMore((m) => !m) }} />

        <section className="ar1-stage" data-bell={bell} aria-label="The match">
          <Ring
            bell={bell}
            referee={{ call, mood }}
            you={<><b>You</b><small>From your graded rounds</small></>}
            them={{ id: o.id, tint: TINT(o.tint), label: <><b>{o.title}</b><small>{o.who}</small></> }}
            foot={<EnterKey o={o} onEnter={go} disabled={bell !== 'idle'} rules={o.rules} />}
          >
            <Tape axes={axes} tint={o.tint} scan={`${goal}:${o.id}`} />
          </Ring>
        </section>
      </div>

      <div className="ar1-below">
        <section className="ar1-sec" aria-labelledby="ar1-played">
          <h2 id="ar1-played">Played <span>{PLAYED.length}, {counted} counted</span></h2>
          <Record matches={PLAYED} onOpen={setOpen} from="4 weeks ago" />
        </section>
        <section className="ar1-sec" aria-labelledby="ar1-studio">
          <h2 id="ar1-studio">Studio</h2>
          <div className="ar1-tools">
            {STUDIO.map((t) => (
              <a key={t.id} className="ar1-tool" href={`#${STUDIO_ROUTE[t.id]}`} style={{ '--ar1-tint': TINT(t.tint) } as CSSProperties}>
                <Icon name={t.icon} size={22} />
                <b>{t.word}</b>
                <span>{t.what}</span>
              </a>
            ))}
          </div>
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
  const [goal, setGoal] = useState<GoalId>('backend')
  const room = hash.startsWith('arena/')
  const mock = hash.startsWith('arena/mock')
  const talkId = hash.startsWith('arena/room/') ? hash.split('/')[2]! : null
  const talkOpp = talkId ? ROOMS[talkId] : undefined
  const talkAxes = talkOpp ? axesFor(goal, talkOpp) : []
  const talkAxis = hardest(talkAxes) ?? talkAxes[0]
  const practiceOpp = hash.startsWith('arena/practice/') ? ROOMS[hash.split('/')[2]!] : undefined
  const game = hash === 'arena/studio/game'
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

  /* the way in: the stage's middle gathers, and the room is under the page when it lets go */
  const enter = (id: string) => {
    const route = ROUTE[id]
    if (!route) {
      toast('This room opens in the next riff')
      return
    }
    const mid = document.querySelector('.ak-ring')?.getBoundingClientRect()
    const at = mid ? { x: mid.left + mid.width / 2, y: mid.top + mid.height / 3 } : { x: innerWidth / 2, y: innerHeight / 2 }
    const ran = gatherPage(at, { span: Math.max(innerWidth, innerHeight) })
    setTimeout(() => (location.hash = route), ran ? GATHER.in : 0)
  }

  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={<TopBar screen="arena" />} look={mvpDials.surfaceLook}>
        {mock ? (
          <MockRoom key={hash} o={mockOpp} paper={hash.split('/')[2]} axis={mockAxis} onLeave={() => (location.hash = '')} />
        ) : practiceOpp ? (
          <PracticeRoom key={hash} o={practiceOpp} onLeave={() => (location.hash = '')} />
        ) : game ? (
          <SprintRoom key={hash} o={ROOMS.sprint!} axis={sprintAxis} onLeave={() => (location.hash = '')} />
        ) : talkOpp && talkAxis ? (
          <TalkRoom key={hash} o={talkOpp} axis={talkAxis} onLeave={() => (location.hash = '')} />
        ) : room ? <ArenaScreen /> : <Home key={goal} goal={goal} setGoal={setGoal} onEnter={enter} />}
      </Surface>
      <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />
      <GlassPills />
      <Toaster />
    </Mvp.Provider>
  )
}

