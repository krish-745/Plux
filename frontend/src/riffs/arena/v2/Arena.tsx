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
 * check glides to the middle, and the room is made ready in front of you as a studio is (Entering: three steps under
 * the border beam, then it opens out to the edges). Every room is full screen, no bar, nav or dock (lead, 5 Dec).
 */
import LoadError from '@/api/LoadError'
import { noteHit, noteMiss } from '@/api/client'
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
import { lockNotebook, unlockNotebook } from '@/mvp/notebook-lock'
import { NotebookPane } from '@/riffs/notebook/v2/Pane'
import { subscribe } from 'valtio/vanilla'
import Sky from '@/base/Sky'
import { placeSeen } from '@/base/placeNav'
import TopBar from '@/base/TopBar'
import { useTrack } from '@/base/store'
import Icon from '@/base/Icon'
import { ENTER, Entering, type EnteringPhase } from '@/base/Entering'
import { GlassDropdownMenu, GlassDropdownMenuContent, GlassDropdownMenuItem, GlassDropdownMenuTrigger, GlassPills, Toaster, toast } from '@/base/glass'
import { SideSheet } from '@/base/Sheet'
import { SkillCoin, skill } from '@/base/cards'
import { SET } from '@/base/cards/set'
import { live } from '@/base/placeKeep'
import { hideUnbuilt } from '@/base/demoFlags'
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
import MarketRoom from './Market'
import SheetRoom from './studio/Sheet'
import CanvasRoom from './studio/Canvas'
import PadRoom from './studio/Pad'
import PitchRoom from './studio/Pitch'
import { GOALS, OFFERS, ROOMS, STUDIO, type GoalId } from './data'
import { studentClock } from '@/api/student-clock'
import { axesLive, loadCards, loadHome, loadSemester, playedOf, roomSkills, roomWhy, type ApiHome, type CardEv } from './api'
import { Loading, Notice, fresh } from './Wait'

/** where each room opens in /mvp; the three /mvp doesn't have yet say so */
const ROUTE: Record<string, string> = {
  oa: 'arena/mock', osmid: 'arena/mock/os-midsem', tech: 'arena/room/tech', viva: 'arena/room/viva', pitch: 'arena/room/pitch',
  prof: 'arena/room/prof', trees: 'arena/practice/trees', plan: 'arena/practice/plan', sprint: 'arena/studio/game',
  rapid: 'arena/rapid', gate: 'arena/gate', quanttest: 'arena/quant',
  market: 'arena/market', customer: 'arena/room/customer', quantpath: 'arena/practice/quantpath',
}
/** "a", "a and b", "a, b and c" */
const words = (xs: string[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`)
const builtOffer = (o: (typeof OFFERS)[GoalId]): (typeof OFFERS)[GoalId] => {
  const ok = (id: string) => !!ROUTE[id]
  const first = o.first.filter(ok), also = o.also.filter(ok), ask = o.ask.filter(ok)
  const next = ok(o.next) ? o.next : first[0] ?? also[0] ?? ask[0] ?? o.next
  return { next, first: first.filter((x) => x !== next), also: also.filter((x) => x !== next), ask: ask.filter((x) => x !== next) }
}
/** The track's own rooms (GET /arena `rooms`, in the server's order) as the roster: the first is up next, two are picked
 *  for you, two more also, the rest on request. Rooms this build can't open are left off in the demo build. */
const trackOffer = (rooms: NonNullable<ApiHome['rooms']>, cards: Record<string, CardEv>): (typeof OFFERS)[GoalId] | null => {
  const ids = rooms.map((r) => r.id).filter((id) => ROOMS[id] && (!hideUnbuilt || ROUTE[id]))
  if (!ids.length) return null
  /* picked: the rooms that work the student's own cards, the most of their topics first; the rest of the track is "also",
     then on request */
  const weight = (id: string) => roomSkills({ rooms }, id).reduce((n, c) => n + (cards[c]?.n ?? 0), 0)
  const rest = ids.slice(1)
  const mine = rest.filter((id) => weight(id) > 0).sort((a, b) => weight(b) - weight(a))
  const other = rest.filter((id) => weight(id) === 0)
  const first = mine.slice(0, 2)
  const also = [...mine.slice(2), ...other].slice(0, 2)
  return { next: ids[0]!, first, also, ask: rest.filter((id) => !first.includes(id) && !also.includes(id)) }
}
/** the course a past-paper room is from, matched against the student's own semester by name */
const PAPER_COURSE: Record<string, RegExp> = { osmid: /operating system/i }
const cardName = (id: string) => SET.find((k) => k.id === id)?.name ?? id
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
/** The rooms are made ready the same way (lead, 5 Dec: every room opens like the Studio's workspaces). */
const ROOM_STEPS: Record<string, readonly string[]> = {
  oa: ['Picking five questions', 'Loading the test cases', 'Starting the clock'],
  osmid: ['Opening the past paper', 'Setting its format', 'Starting the clock'],
  tech: ['Finding your interviewer', 'Reading your backend notes', 'Choosing the first question'],
  plan: ['Reading this week’s plan', 'Picking five questions', 'Setting out the board'],
  trees: ['Pulling trees from past papers', 'Ordering them easy to hard', 'Setting out the board'],
  viva: ['Reading your chat app', 'Writing the examiner’s questions', 'Warming up the mic'],
  pitch: ['Finding your angel investor', 'Reading your pitch notes', 'Warming up the mic'],
  prof: ['Reading the lab’s papers', 'Writing your questions', 'Warming up the mic'],
  sprint: ['Shuffling 80 sums', 'Setting your ghost', 'Starting the clock'],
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
function GoalMenu({ goal, setGoal, own }: { goal: GoalId; setGoal: (g: GoalId) => void; own?: string | null }) {
  /* on the student's own track the chip says their goal as the engine names it; the menu lists the tracks */
  const word = own ?? GOALS.find((g) => g.id === goal)!.word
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
      const from = live('.mascot')?.getBoundingClientRect()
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

function Jumbotron({ o, played: PLAYED, track, skills, onOpen }: { o: Opponent; played: PlayedMatch[]; track: Opponent[]; skills: string[]; onOpen: (m: PlayedMatch) => void }) {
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
              {/* nothing played yet: a hollow cell for each room on the track, waiting for its first match */}
              {!PLAYED.length && track.map((r) => <li key={r.id}><span className="ar1-tron-open" data-tip={`${r.title}: not played yet`} /></li>)}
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
            <span className="ar1-tron-meta ar2-tron-meta">
              {skills.length > 0 && <span className="ar2-coins">{skills.map((id) => <SkillCoin key={id} c={skill(id)} s={22} title />)}</span>}
              {o.who} · {o.mins} min{o.timed ? ' · timed' : ''}
            </span>
          </div>
        </div>
        {/* right screen: what counted */}
        <div className="ar1-tron-face ar1-tron-r">
          <div className="ar1-tron-screen">
            <small>Counted</small>
            <b className="ar1-tron-num is-amber">{counted}</b>
            <span className="ar1-tron-meta">{PLAYED.length ? `of ${PLAYED.length} toward proof` : 'Win a round to count it'}</span>
          </div>
        </div>
      </div>
      {/* the ring of LEDs under it: every match, newest first */}
      <div className="ar1-tron-band">
        {PLAYED.length ? (
          <div className="ar1-tron-roll">
            {line(false)}
            {line(true)}
          </div>
        ) : (
          /* nothing played yet: the band runs the student's own track, room by room, until the first match is on it */
          <div className="ar1-tron-roll">
            {[false, true].map((copy) => (
              <span key={String(copy)} className="ar1-tron-run" aria-hidden={copy || undefined}>
                <span className="ar1-tron-tick"><b>Your record</b> Starts with your first match.</span>
                {track.map((r) => <span key={r.id} className="ar1-tron-tick" data-state="practice"><b>On your track</b> {r.title}, {r.mins} min{r.timed ? ', timed' : ''}. {r.who}.</span>)}
              </span>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}

function Home({ goal, setGoal, onEnter, onStudio, home }: { goal: GoalId; setGoal: (g: GoalId) => void; onEnter: (id: string, from: Element) => void; onStudio: (id: string) => void; home: ApiHome }) {
  /* NEXT_PUBLIC_DEMO_HIDE_UNBUILT=1: rooms with no backend (no route) are left off the roster */
  /* live: the student's own track from the server; another goal picked from the menu shows that track's usual rooms */
  const offer = (goal === home.goal && home.rooms?.length ? trackOffer(home.rooms, home.cards ?? {}) : null) ?? (hideUnbuilt ? builtOffer(OFFERS[goal]) : OFFERS[goal])
  /* the plan desk leads when the plan has open topics: what to solve now follows the plan, the goal's rooms come after */
  const planRoom: Opponent | null = home.plan?.n ? { ...ROOMS.plan!, brief: `Five questions on ${words(home.plan.topics)}${home.plan.n > home.plan.topics.length ? ' and more' : ''}, from your plan this week.` } : null
  /* a course's past paper the student isn't taking this semester is goal practice, and says so */
  const ROOM = (id: string): Opponent => {
    if (id === 'plan' && planRoom) return planRoom
    const r = ROOMS[id]!
    const course = PAPER_COURSE[id]
    return course && home.courses && !home.courses.some((c) => course.test(c)) ? { ...r, title: `Goal practice · ${r.title.replace(/ mid-sem paper$/, ' paper')}` } : r
  }
  const track = [...(planRoom ? ['plan'] : []), offer.next, ...offer.first, ...offer.also, ...offer.ask].filter((id) => ROOMS[id]).map(ROOM)
  const [pick, setPick] = useState(planRoom ? 'plan' : offer.next)
  const [more, setMore] = useState(false)
  const [bell, setBell] = useState<Bell>('idle')
  const [looked, setLooked] = useState(false)
  const [open, setOpen] = useState<PlayedMatch | null>(null)

  const o = ROOMS[pick] ? ROOM(pick) : ROOM(offer.next)
  const axes = axesLive(goal, o, home.levels)
  /* the picked room's own next exam (rooms[].upcoming), else the track's; nothing said when there's none */
  const up = home.rooms?.find((r) => r.id === o.id)?.upcoming ?? home.upcoming
  const PLAYED = playedOf(home.played, home.clock)

  const groups = [
    ...(planRoom ? [{ word: 'Up next', items: [planRoom] }, { word: 'Picked for you', items: [offer.next, ...offer.first].map(ROOM) }]
      : [{ word: 'Up next', items: [ROOM(offer.next)] }, { word: 'Picked for you', items: offer.first.map(ROOM) }]),
    { word: 'Also', items: offer.also.map(ROOM) },
    ...(more ? [{ word: 'On request', items: offer.ask.map(ROOM) }] : []),
  ].filter((g) => g.items.length)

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

  /* the bell: the slide waits on Touch gloves, then Go (the clash); the room is made ready once its check rests in the middle */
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
            <div className="ar1-sub">For <GoalMenu goal={goal} setGoal={setGoal} own={goal === home.goal ? home.goalName : null} /> {home.goal === null && home.goal_id && <><span className="ar1-dot" aria-hidden="true">·</span> Arena has no track for your goal yet, so this is the backend one </>}{up && <><span className="ar1-dot" aria-hidden="true">·</span> {up.name ? `your ${up.name} exam` : 'your next exam'} in {up.days} days</>}</div>
          </header>
          <div className="ar1-roster">
            <Roster groups={groups} sel={pick} onPick={pick_} why={(r) => (goal === home.goal ? home.rooms?.find((x) => x.id === r.id)?.why ?? roomWhy(r.id, home.cards ?? {}, cardName) ?? r.who : undefined)} axes={(r) => axesLive(goal, r, home.levels)} more={offer.ask.length ? { n: offer.ask.length, open: more, onToggle: fold } : undefined} />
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
          <Jumbotron o={o} played={PLAYED} track={track} skills={roomSkills(home, o.id)} onOpen={setOpen} />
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
  /* NB-06: the notebook is closed during rapid fire and the GATE and Quant checks */
  useEffect(() => { const r = hash === 'arena/rapid' ? 'rapid-fire' : /^arena\/(gate|quant)/.test(hash) ? 'check' : null; if (r) { lockNotebook(r); return unlockNotebook } }, [hash])
  /* the record, read from the server each time the page is the home (and once on a direct link into a room) */
  const [home, setHome] = useState<ApiHome | null>(null)
  const [failed, setFailed] = useState(false)
  const [pickedGoal, setPickedGoal] = useState<GoalId | null>(null)
  const room = hash.startsWith('arena/')
  const read = () => {
    setFailed(false)
    Promise.all([loadHome(), loadCards().catch(() => ({})), loadSemester().catch(() => ({ goalName: null, courses: [] })), studentClock().catch(() => undefined)])
      .then(([h, cards, sem, clock]) => { noteHit('arena record'); fresh.levels = null; setHome({ ...h, cards, ...sem, clock }) }).catch(() => { noteMiss('arena record'); setFailed(true) })
  }
  useEffect(read, [room])
  const goal: GoalId = pickedGoal ?? home?.goal ?? 'backend'
  const setGoal = setPickedGoal
  const levels = home?.levels ?? {}
  const mock = hash.startsWith('arena/mock') || hash === 'arena/paper/oa' || hash === 'arena/practice/oa'
  const talkId = hash.startsWith('arena/room/') ? hash.split('/')[2]! : null
  const talkOpp = talkId ? ROOMS[talkId] : undefined
  const talkAxes = talkOpp ? axesLive(goal, talkOpp, levels) : []
  const talkAxis = hardest(talkAxes) ?? talkAxes[0]
  const practiceOpp = hash.startsWith('arena/practice/') && hash !== 'arena/practice/oa' ? ROOMS[hash.split('/')[2]!] : undefined
  const game = hash === 'arena/studio/game'
  const market = hash === 'arena/market'
  const ws = hash.startsWith('arena/studio/') ? hash.split('/')[2] : null
  const leave = () => (location.hash = '')
  /* rooms only /mvp draws (rapid fire, GATE, Quant, a report) don't read the record, so they open without waiting for it */
  const plain = room && !mock && !practiceOpp && !game && !market && !ws && !(talkOpp && talkAxis)
  /* a room is a workspace you sit in, a match as much as a studio: full screen, no header, nav or dock (the lead's
     ask, 5 Dec) */
  const studio = !!room
  useEffect(() => {
    const d = document.documentElement.dataset
    if (!studio) return void delete d.studio
    d.studio = ''
    agent.open = false
    return () => void delete d.studio
  }, [studio])
  const sprintAxes = axesLive(goal, ROOMS.sprint!, levels)
  const sprintAxis = hardest(sprintAxes) ?? sprintAxes[0]!
  const mockOpp = ROOMS[hash === 'arena/mock/os-midsem' || hash === 'arena/paper/osmid' ? 'osmid' : 'oa']!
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

  /* the way in, once the slide's Go has settled: the room is made ready in front of you, as a studio is (below) */
  const enter = (id: string) => {
    const route = ROUTE[id]
    const o = ROOMS[id]
    if (!route || !o) {
      toast('This room isn’t open yet. The others are.')
      return
    }
    open({ route, title: o.title, icon: o.icon, tint: o.tint, steps: ROOM_STEPS[id] ?? ['Setting up'] })
  }

  /* a studio is made ready in front of you (Entering): the page goes behind the scrim, the frame runs its steps under
     the border beam, then opens out to the edges and you are in (lead, 5 Dec: "it should feel like an experience").
     No lean or ripple on the way in. */
  type Way = { route: string; title: string; icon: string; tint: Opponent['tint']; steps: readonly string[] }
  const [opening, setOpening] = useState<(Way & { at: number; phase: EnteringPhase }) | null>(null)
  const openStudio = (id: string) => {
    const route = STUDIO_ROUTE[id]
    const t = STUDIO.find((x) => x.id === id)
    if (route && t) open({ route, title: t.what, icon: t.icon, tint: t.tint, steps: STUDIO_STEPS[id] ?? ['Setting up'] })
  }
  function open(way: Way) {
    if (opening) return
    const { route, steps } = way
    const at = (ms: number, f: () => void) => setTimeout(f, ms)
    setOpening({ ...way, at: 0, phase: 'work' })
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
      <LoadError what="your Arena record" onRetry={read} />
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={studio ? null : <TopBar screen="arena" />} look={mvpDials.surfaceLook}>
        {plain ? (
          <ArenaScreen />
        ) : !home ? (
          failed
            ? <Notice title="Your record didn’t load." line="The server couldn’t be reached, so nothing here would be true. Nothing was lost." onRetry={read} onLeave={() => { location.hash = '' }} />
            : <Loading steps={[{ label: 'Reading your record', secs: 1 }]} />
        ) : mock ? (
          <MockRoom key={hash} o={mockOpp} goal={goal} levels={levels} paper={hash === 'arena/mock/os-midsem' || hash === 'arena/paper/osmid' ? 'os-midsem' : undefined} axis={mockAxis} onLeave={() => (location.hash = '')} />
        ) : practiceOpp ? (
          <PracticeRoom key={hash} o={practiceOpp} room={hash.split('/')[2]!} onLeave={() => (location.hash = '')} />
        ) : game ? (
          <SprintRoom key={hash} o={ROOMS.sprint!} goal={goal} levels={levels} axis={sprintAxis} onLeave={() => (location.hash = '')} />
        ) : market ? (
          <MarketRoom key={hash} goal={goal} levels={levels} onLeave={() => (location.hash = '')} />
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
        ) : room ? <ArenaScreen /> : <Home key={goal} goal={goal} setGoal={setGoal} onEnter={enter} onStudio={openStudio} home={home} />}
        {/* Arena's view never scrolls (lead, 5 Dec): the next place's card waits just under the screen and the first
            scroll pulls it up (peek-places.css). A room is a session: the pulls hold off there. The
            marker goes after the page: first, it was taken for the page and the cards were seated above the room. */}
        {room && <span data-peek-hold="start end" hidden />}
      </Surface>
      {!studio && <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />}
      {opening && <Entering art={<Icon name={opening.icon} size={28} />} title={opening.title} steps={opening.steps} at={opening.at} phase={opening.phase} tint={TINT(opening.tint)} />}
      <NotebookPane />
      <GlassPills />
      <Toaster />
    </Mvp.Provider>
  )
}

