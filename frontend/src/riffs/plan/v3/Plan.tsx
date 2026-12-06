/**
 * Plan riff v3 (card-centric: every skill shows as its card, and any card picks up to its full face). Built on v1, inside the real /mvp shell (as Today v2): the TopBar, the agent sidebar, the glass pills and the
 * toaster. Only the page is new.
 *
 * The structure is the wires' Trail (the approved main view), not Today's column: a rail at the left that is the
 * trail itself, small (Today, This week, Semester, Degree as stops down a line; Goals, Exams, Every card and History
 * off the trail below it, in side sheets), and each distance as its own canvas: the trail down the page through the
 * cards around you, across the page through seven days, through course lanes and weeks, then through every term to
 * the cup. The finish is Today v2's: our design system's parts only, on /mvp's own ground.
 *
 * The scroll (the lead's asks, 4 and 5 Dec): each distance is a page that scrolls as usual, all the way through. At its
 * end the same pull card that leads from Today to Plan shows the next distance, and a push past the end pulls it up
 * (src/base/peek, its stops.ts); at the top, the card comes down with the distance before. Either way the distance
 * opens at its top. Past Degree, and above Today, the card leads to the next and previous place as on every page.
 * A click on the rail steps with the wires' zoom.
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
import './plan.css'
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import Sky from '@/base/Sky'
import Icon from '@/base/Icon'
import TopBar from '@/base/TopBar'
import { usePluxArrive, usePluxCues } from '@/base/pluxCues'
import { nextExam } from '@/mvp/rhythm'
import { log as dayLog } from '@/mvp/log'
import { PROBE } from './data'
import { liveSetDeck } from './live'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassPills, Toaster } from '@/base/glass'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { subscribe } from 'valtio/vanilla'
import type { StepDir } from '@/base/edgeStep'
import { setStops } from '@/base/peek/stops'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import { PackLayers } from '@/base/cards'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import { DISTS as ALL_DISTS, EXAMS, FORECAST, SCENARIOS, STOPS, type Dist, type Scenario } from './data'
import { hideUnbuilt } from '@/base/demoFlags'
import { act, applyLive, plan } from './state'
/* demo build: the Semester view is a labelled sample layout, so it is left off the trail */
/** the demo build hides the semester only while its live term has not loaded (the live term draws in Semester.tsx) */
const dists = () => (hideUnbuilt && !plan.live?.semester.semesters?.length ? ALL_DISTS.filter((d) => d.id !== 'semester') : ALL_DISTS)
import TodayDist from './Today'
import WeekDist from './Week'
import SemesterDist from './Semester'
import DegreeDist from './Degree'
import Sheets from './Sheets'
import { loadPlan } from './api'
import { live } from '@/base/placeKeep'
import OfflineNotice from '@/api/OfflineNotice'
import LoadError from '@/api/LoadError'
import { strictLive } from '@/api/client'
import { onPlanChanged } from '@/api/planChanged'

/** the rail's row pitch: one distance per row */
const ROW = 58
/** leaving is faster than arriving (--m-exit 150, --m-enter 300; a zoom earns a little more) */
const LEAVE = 190
const OFF = [
  { k: 'goals', word: 'Goals', icon: 'flag' },
  { k: 'exams', word: 'Exams', icon: 'checked-doc' },
  { k: 'cards', word: 'Every card', icon: 'card-pair' },
  { k: 'history', word: 'History', icon: 'cycle' },
] as const

/** each off-trail item carries its one live fact, so the rail reads before you open anything */
function offFact(k: (typeof OFF)[number]['k']) {
  const lv = plan.live
  if (k === 'goals') {
    const lead = lv?.goals.live ? lv.goals.goals?.find((g) => g.lead) : null
    return lv?.goals.live ? (lead ? <span className="pl-offb-n amber">{lead.ready}%</span> : null) : <span className="pl-offb-n amber">{FORECAST.ready}%</span>
  }
  if (k === 'exams') {
    if (lv?.exams.live) {
      const t0 = new Date(`${lv.exams.today ?? new Date().toISOString().slice(0, 10)}T12:00:00`).getTime()
      const soon = lv.exams.list.map((e) => Math.round((new Date(`${e.exam_date}T12:00:00`).getTime() - t0) / 86400000)).filter((n) => n >= 0).sort((x, y) => x - y)[0]
      return soon != null ? <span className="pl-offb-n lav">{soon}d</span> : null
    }
    const next = EXAMS.find((e) => e.inDays != null)
    return next ? <span className="pl-offb-n lav">{next.inDays}d</span> : null
  }
  if (k === 'cards') {
    if (lv?.model.live) { const s = liveSetDeck(lv.model.topics); return <span className="pl-offb-n" title={`${s.proven} of ${s.cards} cards proven`}>{s.proven}/{s.cards}</span> }
    return <span className="pl-offb-n">{STOPS.filter((c) => c.state === 'proven').length}/{STOPS.length}</span>
  }
  const waiting = lv?.proposals.live ? lv.proposals.list.length > 0 : plan.proposal === 'proposed'
  return waiting ? <span className="pl-offb-n dot" aria-label="1 change waiting" /> : null
}

const SHORT_DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const SHORT_MONTH = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
/** The small date under each distance: the calendar's own days when the planner answered, else the sample's. */
function whenOf(d: (typeof ALL_DISTS)[number]): string {
  const days = plan.live?.days.live ? plan.live.days.days : null
  if (!days?.length) return d.when
  const at = (iso: string) => new Date(`${iso}T12:00:00`)
  const today = at(plan.live!.days.today ?? days[0]!.on)
  const sem = plan.live!.degree.current_semester
  if (d.id === 'today') return `${SHORT_DAY[today.getDay()]} ${today.getDate()} ${SHORT_MONTH[today.getMonth()]}`
  if (d.id === 'week') return `${SHORT_DAY[at(days[0]!.on).getDay()]} ${at(days[0]!.on).getDate()} to ${SHORT_DAY[at(days.at(-1)!.on).getDay()]} ${at(days.at(-1)!.on).getDate()}`
  if (d.id === 'semester') return sem ? `Sem ${sem}` : d.when
  return sem && plan.live!.degree.live ? `Sem 1 to ${plan.live!.degree.terms!.length}` : d.when
}

function useUrl() {
  const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search)
  const set = (k: string, v: string) => {
    const u = new URL(location.href)
    u.searchParams.set(k, v)
    history.replaceState(null, '', u)
  }
  return { sc: q.get('sc') as Scenario | null, d: q.get('d') as Dist | null, set }
}

/** step to a distance: the page you leave falls back (out) or comes closer (in) and fades, then the next one settles */
let leaving = false
function stepTo(body: HTMLElement | null, to: Dist) {
  const from = dists().findIndex((d) => d.id === plan.dist)
  const k = dists().findIndex((d) => d.id === to)
  if (k === from || leaving) return
  const dir: StepDir = k > from ? 'next' : 'prev'
  if (!body || matchMedia('(prefers-reduced-motion: reduce)').matches) return act.go(to, dir)
  leaving = true
  body.style.transformOrigin = `50% ${scrollY + innerHeight * 0.42 - (body.getBoundingClientRect().top + scrollY)}px`
  const a = body.animate(
    /* opacity and scale only: a blur on a page-sized layer repainted it every frame (a 667 ms frame on the step) */
    [{ opacity: 1, scale: '1' }, { opacity: 0, scale: dir === 'next' ? '0.9' : '1.07' }],
    { duration: LEAVE, easing: 'cubic-bezier(0.5, 0, 0.75, 0)', fill: 'forwards' },
  )
  a.onfinish = () => { leaving = false; act.go(to, dir) }
}

/**
 * The rail: the four distances under the design system's rail indicator (.lu-rail: a paper slab whose leading edge
 * goes first and the other follows), then what sits off the trail, on the header's own tiles.
 */
function Rail({ go }: { go: (to: Dist) => void }) {
  useTrack(plan)
  const i = dists().findIndex((d) => d.id === plan.dist)
  const was = useRef(i)
  const dir = i < was.current ? 'up' : 'down'
  useEffect(() => { was.current = i }, [i])
  return (
    <nav className="pl-rail" aria-label="Plan">
      <ul className="lu-rail pl-dists" style={{ '--at': i, '--n': dists().length, '--rail-row': `${ROW}px` } as CSSProperties} data-dir={dir}>
        {dists().map((d, k) => (
          <li key={d.id}>
            <button type="button" className={cx('pl-dist', k === i && 'on', k < i && 'past')} aria-current={k === i ? 'page' : undefined} onClick={() => go(d.id)}>
              <b>{d.word}</b><span>{whenOf(d)}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="pl-off" aria-label="Off the trail">
        {OFF.filter((o) => !(hideUnbuilt && o.k === 'cards' && !plan.live?.model.live)).map((o) => (
          <button key={o.k} type="button" className={cx('pl-offb', plan.sheet?.k === o.k && 'on')} onClick={() => act.open({ k: o.k })}>
            <Icon name={o.icon} size={17} />{o.word}{offFact(o.k)}
          </button>
        ))}
      </div>
    </nav>
  )
}

/** each distance's mark on the pull card */
const DIST_ICON: Record<Dist, string> = { today: 'clock', week: 'list', semester: 'book', degree: 'flag' }
const stopOf = (d: (typeof ALL_DISTS)[number] | undefined, came: 'next' | 'prev') =>
  d ? { id: `plan:${d.id}`, label: d.word, icon: DIST_ICON[d.id], href: `?d=${d.id}`, go: () => act.go(d.id, came, true) } : null

function Page() {
  useTrack(plan)
  const body = useRef<HTMLDivElement>(null)
  const i = dists().findIndex((d) => d.id === plan.dist)
  const next = dists()[i + 1]
  const prev = dists()[i - 1]
  const go = useCallback((to: Dist) => stepTo(body.current, to), [])

  /* every distance opens at its top, whichever way you came (the lead, 5 Dec) */
  useLayoutEffect(() => {
    scrollTo(0, 0)
    live('.ag-scroll')?.scrollTo(0, 0)
  }, [plan.dist])

  /* the pull card at the end and the top leads to the next and previous distance */
  useEffect(() => {
    setStops({ next: stopOf(next, 'next'), prev: stopOf(prev, 'prev') })
  }, [next, prev])
  useEffect(() => () => setStops(null), [])

  return (
    <main className="pl-page" data-dist={plan.dist}>
      <Rail go={go} />
      <div className="pl-stage">
        <div key={plan.dist} ref={body} className={cx('pl-body', !plan.pulled && (plan.came === 'prev' ? 'in-prev' : 'in-next'))}>
          {plan.dist === 'today' && <TodayDist />}
          {plan.dist === 'week' && <WeekDist />}
          {plan.dist === 'semester' && <SemesterDist />}
          {plan.dist === 'degree' && <DegreeDist />}
          <div className="pl-foot" />
        </div>
      </div>
      <Sheets />
    </main>
  )
}

/** A live build never draws the sample while the student's plan loads: the page's own shape in soft blocks (the rail,
    the title, the distance's body), so nothing jumps when the plan arrives; a failed load gets <LoadError>'s retry. */
const Skel = ({ w, h, r, style }: { w?: number | string; h: number; r?: number; style?: CSSProperties }) => (
  <span className="ui-skeleton" style={{ width: w ?? '100%', height: h, borderRadius: r, ...style }} />
)
function PlanWait() {
  const dist = plan.dist
  return (
    <main className="pl-page pl-skel" role="status" aria-live="polite" aria-busy="true">
      <span className="sr-only">Loading your plan</span>
      <nav className="pl-rail" aria-hidden="true">
        <div className="pl-skel-col">{[0, 1, 2, 3].map((k) => <span key={k} className="pl-skel-dist"><Skel w={k ? 92 : 120} h={16} /><Skel w={k ? 70 : 84} h={11} /></span>)}</div>
        <div className="pl-skel-col">{[0, 1, 2, 3].map((k) => <Skel key={k} w={116} h={14} />)}</div>
      </nav>
      <div className="pl-stage" aria-hidden="true">
        <div className="pl-body">
          <div className="pl-skel-head"><Skel w="min(420px, 70%)" h={44} r={12} /><Skel w="min(560px, 90%)" h={16} /></div>
          {dist === 'today' ? (
            <div className="pl-today">
              <div className="pl-skel-col pl-skel-trail">
                <Skel w={150} h={36} r={999} />
                {[0, 1, 2].map((k) => (
                  <span key={k} className="pl-skel-stop" style={{ marginLeft: k % 2 ? 160 : 40 } as CSSProperties}>
                    <Skel w={124} h={168} r={14} />
                    <span className="pl-skel-col"><Skel w={140} h={16} /><Skel w={200} h={12} /></span>
                  </span>
                ))}
              </div>
              <div className="pl-tonight pl-skel-tonight">
                <Skel w={180} h={28} /><Skel h={28} r={999} /><Skel w="80%" h={20} /><Skel w="50%" h={14} />
                <span className="pl-skel-row"><Skel w={200} h={40} r={999} /><Skel w={120} h={40} r={999} /></span>
              </div>
            </div>
          ) : (
            <div className="pl-skel-col pl-skel-wide">
              <Skel h={dist === 'week' ? 320 : 260} r={20} />
              <span className="pl-skel-row">{[0, 1, 2, 3].map((k) => <Skel key={k} w={140} h={44} r={999} />)}</span>
            </div>
          )}
        </div>
      </div>
    </main>
  )
}

export default function Plan() {
  useTrack(plan, mvpDials)
  const url = useUrl()
  const first = useRef(true)
  /* the distance a deep link asked for (?d=semester); Semester joins the trail only once the live term has loaded */
  const want = useRef<Dist | null>(url.d)
  if (first.current) {
    first.current = false
    if (url.sc) act.scenario(url.sc)
    if (url.d && dists().some((d) => d.id === url.d)) plan.dist = url.d
  }
  useDials(true)
  const [tries, setTries] = useState(0)
  useEffect(() => {
    let alive = true
    /* strict live mode: loadPlan rejects (api/client.ts), and <LoadError> below speaks for it */
    void loadPlan().then((live) => {
      if (!alive) return
      applyLive(live)
      if (want.current && dists().some((d) => d.id === want.current)) plan.dist = want.current
      want.current = null
    }).catch(() => {})
    return () => { alive = false }
  }, [tries])
  /* a change approved in the sidebar (agent/Proposal): read the plan again so the week shows the move */
  useEffect(() => onPlanChanged(() => setTries((n) => n + 1)), [])
  useEffect(() => {
    const d = document.documentElement.dataset
    d.edition = 'mvp'
    d.screen = 'map'
  }, [])
  /* The braced wordmark, as on Today: Plux itself sits at the top right, not beside the name. The dials reset the logo
   * to 'auto' whenever they apply, so hold it here. */
  useEffect(() => {
    const brace = () => { if (logo.override === 'auto') logo.override = 'braced' }
    brace()
    return subscribe(logo, brace)
  }, [])
  useEffect(() => url.set('d', plan.dist), [plan.dist])
  /* the bar's Plux answers the student's moves on the plan (src/base/pluxCues.ts) */
  usePluxCues(plan, (path, v, was) => {
    const [k, id] = path
    if (k === 'probe' && id) {
      const a = (v as { ans?: number; pred?: number } | undefined)?.ans
      if (a == null) return 'asking'
      return a === PROBE.skills.find((x) => x.id === id)?.a ? 'right' : 'notYet'
    }
    if (k === 'sheet') {
      const sh = v as { k: string } | null
      return sh?.k === 'exams' ? 'deadline' : sh?.k === 'probe' ? 'asking' : sh?.k === 'history' ? 'looking' : null
    }
    if (k === 'added' || k === 'letter' || k === 'electivePick') return v == null ? 'sheepish' : 'saved'
    if (k === 'cgpa' && v != null && was !== v) return 'right'
    if (k === 'lead' || k === 'clashMoved' || k === 'putBack' || k === 'scenario') return 'replan'
    if (k === 'proposal') return v === 'accepted' ? 'replan' : v === 'declined' ? 'sheepish' : null
    if (k === 'objected') return 'listening'
    if (k === 'examDate') return 'deadline'
    return null
  })
  /* an exam inside three weeks: Plux flags it the first time the plan is opened */
  const exam = nextExam()
  usePluxArrive('map', exam && exam.day! - dayLog.today <= 21 ? 'deadline' : null)
  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={<TopBar screen="map" />} look={mvpDials.surfaceLook}>
        {strictLive() && !plan.live ? <PlanWait /> : <Page />}
      </Surface>
      <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />
      <PackLayers />
      <GlassPills />
      <Toaster />
      <OfflineNotice />
      <LoadError what="your plan" onRetry={() => setTries((n) => n + 1)} />
      {!hideUnbuilt && <div className="pl-dev" aria-label="Riff controls">
        {SCENARIOS.map((s) => <button key={s.id} className={cx('pill small ghosted', plan.scenario === s.id && 'picked')} onClick={() => (act.scenario(s.id), url.set('sc', s.id))}>{s.word}</button>)}
      </div>}
    </Mvp.Provider>
  )
}
