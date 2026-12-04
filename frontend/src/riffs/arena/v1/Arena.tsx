/**
 * Arena riff v1, in the real /mvp shell (TopBar, agent layer, glass pills, toaster, /mvp's own ground). Only the page
 * is new. Layout: the wires' Pre-match (round 3, arena-home.tsx), the lead's pick: you and the opponent in two corners,
 * the roster swapping the far corner. Built on Arena kit v2 (src/base/arena), not the wires' boxes:
 *
 *   the stage   two cards facing each other: the student's pass (onboarding's card) and the opponent, Today's own card
 *               with its live art. Between them the tape: the student's level and the opponent's push on the goal's
 *               own axes, the gap in amber. Under it Plux's one line on the match, the terms, and the way in.
 *   the rack    every opponent as a small card on a ledge; a pick deals it from the ledge onto the stage.
 *   below       the Studio (five workspaces) and the record (matches played, as played cards; a report in a side sheet).
 *
 * The way in is the authored moment: a mock that counts starts on the glass slide; the two cards turn square and close
 * in, and the design system's ripple (gatherPage) takes the page into the room. Rooms are /mvp's (#arena/...).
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
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { subscribe } from 'valtio/vanilla'
import Sky from '@/base/Sky'
import TopBar from '@/base/TopBar'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassPills, Toaster, toast } from '@/base/glass'
import { gatherPage, GATHER } from '@/base/glass/glass-gather'
import { SideSheet } from '@/base/Sheet'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import ArenaScreen from '@/mvp/ArenaScreen'
import { EnterKey, HouseRules, MiniCard, OpponentCard, Played, Rack, Tape, YouCard, hardest, type PlayedMatch } from '@/base/arena'
import MockRoom from './Mock'
import TalkRoom from './Talk'
import PracticeRoom from './Practice'
import SprintRoom from './Sprint'
import { FACE, GOALS, OFFERS, PASS_FACTS, PLAYED, ROOMS, STUDIO, UPCOMING, axesFor, scout, type GoalId } from './data'

/** where each room opens in /mvp; the three /mvp doesn't have yet say so */
const ROUTE: Record<string, string> = {
  oa: 'arena/mock', osmid: 'arena/mock/os-midsem', tech: 'arena/room/tech', viva: 'arena/room/viva', pitch: 'arena/room/pitch',
  prof: 'arena/room/prof', trees: 'arena/practice/trees', sprint: 'arena/studio/game',
}
const STUDIO_ROUTE: Record<string, string> = { game: 'arena/studio/game', sheet: 'arena/studio/sheet', canvas: 'arena/studio/canvas', pad: 'arena/studio/pad', talk: 'arena/room/pitch' }

const CARD_W = 216
/** how long the two cards take to turn square and close in before the ripple takes the page */
const SQUARE_MS = 380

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

/** deal: the stage card flies in from the rack slot it was picked from, leaning with its travel */
function deal(id: string, card: HTMLElement | null) {
  const from = document.querySelector<HTMLElement>(`.ak-slot[data-id="${id}"] .ak-slot-card`)?.getBoundingClientRect()
  if (!from || !card || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const to = card.getBoundingClientRect()
  const dx = from.left + from.width / 2 - (to.left + to.width / 2)
  const dy = from.top + from.height / 2 - (to.top + to.height / 2)
  const s = from.width / to.width
  card.animate(
    [
      { transform: `translate(${dx}px, ${dy}px) scale(${s}) rotate(${dx > 0 ? 8 : -8}deg)`, filter: 'brightness(1.15)' },
      { transform: `translate(${dx * 0.12}px, ${dy * 0.12 - 18}px) scale(1.03) rotate(${dx > 0 ? -2 : 2}deg)`, offset: 0.72 },
      { transform: 'none', filter: 'none' },
    ],
    { duration: 560, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
  )
}

function Home({ goal, setGoal, onEnter }: { goal: GoalId; setGoal: (g: GoalId) => void; onEnter: (id: string) => void }) {
  const offer = OFFERS[goal]
  const [pick, setPick] = useState(offer.next)
  const [more, setMore] = useState(false)
  const [going, setGoing] = useState(false)
  const [open, setOpen] = useState<PlayedMatch | null>(null)
  const them = useRef<HTMLDivElement>(null)
  const dealt = useRef<string | null>(null)

  const o = ROOMS[pick] ?? ROOMS[offer.next]!
  const axes = axesFor(goal, o)
  const hard = hardest(axes)
  const line = scout(axes, hard)
  const up = UPCOMING[goal]
  const rules = pick === offer.next ? [...o.rules, `${up.days} days before ${up.t}`] : o.rules

  useLayoutEffect(() => {
    if (dealt.current) deal(dealt.current, them.current)
    dealt.current = null
  }, [pick])

  const choose = (id: string) => {
    if (id === pick) return
    dealt.current = id
    setPick(id)
  }

  const groups = [
    { word: 'Up next', items: [ROOMS[offer.next]!] },
    { word: `Picked for ${GOALS.find((g) => g.id === goal)!.word.toLowerCase()}`, items: offer.first.map((id) => ROOMS[id]!) },
    { word: 'Also', items: offer.also.map((id) => ROOMS[id]!) },
    ...(more ? [{ word: 'On request', items: offer.ask.map((id) => ROOMS[id]!) }] : []),
  ]

  const go = () => {
    if (going) return
    setGoing(true)
    setTimeout(() => onEnter(o.id), SQUARE_MS)
  }

  return (
    <main className="ar1-page">
      <header className="ar1-head">
        <h1>Who do you want to face?</h1>
        <SegmentedControl className="ui-seg ar1-goal" aria-label="Goal" value={goal} onValueChange={(v) => v && setGoal(v as GoalId)}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {GOALS.map((g) => <SegmentedControlItem key={g.id} value={g.id} className="ui-seg-item">{g.word}</SegmentedControlItem>)}
        </SegmentedControl>
      </header>

      <section className={cx('ar1-stage', going && 'is-going')} aria-label="The match">
        <figure className="ar1-corner is-you">
          <YouCard face={FACE} facts={PASS_FACTS} w={CARD_W} lean={going ? 0 : 9} />
          <figcaption><b>You</b><span>{FACE.heading}, from your graded rounds</span></figcaption>
        </figure>

        <div className="ar1-mid">
          <Tape axes={axes} tint={o.tint} scan={`${goal}:${o.id}`} />
          <p className="ar1-scout" key={o.id}>{line.lead}{line.mark && <b>{line.mark}</b>}{line.tail}</p>
          <div className="ar1-way">
            <HouseRules rules={rules} />
            <EnterKey o={o} onEnter={go} disabled={going} />
          </div>
        </div>

        <figure className="ar1-corner is-them">
          <div ref={them} className="ar1-dealt">
            <OpponentCard key={o.id} o={o} w={CARD_W} lean={going ? 0 : -9} />
          </div>
          <figcaption key={o.id}><b>{o.title}</b><span>{o.who}</span></figcaption>
        </figure>
      </section>

      <Rack groups={groups} sel={pick} onPick={choose} more={{ n: offer.ask.length, open: more, onToggle: () => setMore((m) => !m) }} />

      <div className="ar1-below">
        <section className="ar1-sec" aria-labelledby="ar1-studio">
          <h2 id="ar1-studio">Studio</h2>
          <div className="ar1-studio">
            {STUDIO.map((s) => (
              <a key={s.id} className="ar1-ws" href={`#${STUDIO_ROUTE[s.id]}`}>
                <span className="ar1-ws-card"><MiniCard o={s} w={56} /></span>
                <b>{s.word}</b>
                <span>{s.what}</span>
              </a>
            ))}
          </div>
        </section>
        <section className="ar1-sec" aria-labelledby="ar1-played">
          <h2 id="ar1-played">Played</h2>
          <Played matches={PLAYED} onOpen={setOpen} />
        </section>
      </div>
      <p className="ar1-foot">Interviews count as practice until graders agree with people.</p>

      <SideSheet open={!!open} onOpenChange={(v) => !v && setOpen(null)} title={open?.o.title ?? ''} icon="flag">
        {open && (
          <div className="ar1-report">
            <MiniCard o={open.o} w={96} />
            <p className="ar1-report-head">{open.headline}</p>
            <p className="ar1-report-when">{open.when}</p>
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
    const mid = document.querySelector('.ar1-mid')?.getBoundingClientRect()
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

