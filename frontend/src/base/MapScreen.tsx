/** Plan: the degree as one object, a term per column, or one course as a map of skills. */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import Dim from './Dim'
import Icon from './Icon'
import JourneyTree from './JourneyTree'
import SwapText from './SwapText'
import Tabs from './Tabs'
import { Transition } from './Transition'
import { cx } from './cx'
import { goalName, journey, persona, readiness } from './journey'
import type { MoodId } from './moods'
import { useTrack } from './store'
import { feel, rest } from './theme'
import { TodayView, WeekView } from '@/mvp/Distance'
import History from '@/mvp/History'
import { useMvp } from '@/mvp/edition'
import { find, forecast, isOn, log, redo, undo } from '@/mvp/log'
import { exploring } from '@/mvp/next'
import PlanRail from '@/mvp/PlanRail'
import Trail from '@/mvp/Trail'
import { ExamPaper, GoalsView, Runway } from '@/mvp/PlanMore'
import { JOURNEY_NAME } from '@/mvp/readiness'
import { boardHref } from '@/live/href'

type State = 'proven' | 'going' | 'new' | 'shaky'
interface Skill { id: string; label: string; x: number; y: number; state: State; ev: string }
interface Course { t: string; s: string; open?: boolean; moved?: boolean }

const WORDS: Record<string, string> = { proven: 'Proven', going: 'In progress', new: 'Not started' }
const sems = (moved: boolean): { n: string; tag: string; c: string; done: string; list: Course[] }[] => [
  { n: 'Sem 4', tag: 'Done', c: 'past', done: '2 of 2 proven', list: [{ t: 'Discrete Maths', s: 'proven' }, { t: 'Programming', s: 'proven' }] },
  { n: 'Sem 5', tag: 'You’re here', c: 'now', done: '2 under way', list: [{ t: 'Data Structures', s: 'going', open: true }, { t: 'Operating Systems', s: 'going' }, ...(moved ? [{ t: 'Databases', s: 'new', moved: true }] : [])] },
  { n: 'Sem 6', tag: 'Planned', c: 'next', done: 'Starts in January', list: [{ t: 'Networks', s: 'new' }, ...(moved ? [] : [{ t: 'Databases', s: 'new', moved: true }]), { t: 'System Design', s: 'new' }] },
  { n: 'Sem 7', tag: 'Planned', c: 'next', done: 'Before placements', list: [{ t: 'Interview sprint', s: 'new' }] }
]

/* PLAN-02, MVP only: which cards each course token feeds. */
const FEEDS: Record<string, string> = { 'Discrete Maths': 'Proofs', Programming: 'Arrays', 'Data Structures': 'Recursion, Search trees', 'Operating Systems': 'Scheduling', Databases: 'Databases', Networks: 'Networks', 'System Design': 'System design', 'Interview sprint': 'Timed sets, Mock rounds' }

const SKILLS: Skill[] = [
  { id: 'a', label: 'Arrays', x: 80, y: 70, state: 'proven', ev: '5 of 5 without hints. Strong evidence.' },
  { id: 'b', label: 'Linked lists', x: 80, y: 210, state: 'proven', ev: '4 of 5 without hints. Strong evidence.' },
  { id: 'c', label: 'Recursion', x: 260, y: 140, state: 'shaky', ev: '2 of 4 right, one with a hint. Medium evidence.' },
  { id: 'd', label: 'Trees', x: 440, y: 70, state: 'proven', ev: '3 of 4 without hints. Medium evidence.' },
  { id: 'e', label: 'Search trees', x: 625, y: 70, state: 'going', ev: 'You’re on this one. One right placement after a walk-through.' },
  { id: 'f', label: 'Heaps', x: 440, y: 210, state: 'new', ev: 'Not tested yet.' },
  { id: 'g', label: 'Graphs', x: 625, y: 210, state: 'new', ev: 'Not tested yet.' },
  { id: 'h', label: 'Balancing', x: 815, y: 140, state: 'new', ev: 'Not tested yet.' }
]
const LINKS = [['a', 'c'], ['b', 'c'], ['c', 'd'], ['c', 'f'], ['d', 'e'], ['f', 'g'], ['e', 'h'], ['g', 'h']] as const
const at = (id: string) => SKILLS.find((s) => s.id === id)!
const WORD: Record<State, string> = { proven: 'Proven', going: 'In progress', shaky: 'Shaky', new: 'Not started' }
const link = (a: string, b: string) => {
  const p = at(a)
  const q = at(b)
  return `M${p.x} ${p.y}C${(p.x + q.x) / 2} ${p.y} ${(p.x + q.x) / 2} ${q.y} ${q.x} ${q.y}`
}
/* /mvp: one line per view saying what it is and how it joins the others, so a first visit needs no tour. */
const EXPLAIN: Record<string, string> = {
  trail: 'Top to bottom, every card on the way to your goal.',
  today: 'One step for each slot of time you have today.',
  week: 'Only today is fixed. The rest moves as you prove things.',
  tree: 'A card turns Proven only when you show it on the Board.',
  journey: 'Your courses, term by term, and the cards each one feeds.',
  skills: 'How the skills in this course build on each other.',
  history: 'Every change, newest first, with a way to undo it.',
  goals: 'Each goal shows your target and progress separately.',
  exam: 'What past papers asked, most often first, and where you stand on each.'
}
const SKILL_MOOD: Record<State, MoodId> = { proven: 'proven', going: 'listening', shaky: 'notYet', new: 'notStarted' }

export default function MapScreen() {
  useTrack(journey, log)
  const mvp = useMvp()
  type Zoom = 'trail' | 'today' | 'week' | 'tree' | 'journey' | 'skills' | 'history' | 'goals' | 'exam'
  /* The trail is Plan's first view on /mvp (product lead, 2026-11-30: "Yes I want the trail!"); `/` keeps the journey.
     A sub-hash opens a view directly (`#map/exam` from the exam tile, `#map/goals`). */
  const subZoom = (): Zoom | null => {
    const v = location.hash.slice(1).split('/')[1]
    return mvp && (v === 'exam' || v === 'goals' || v === 'journey' || v === 'tree' || v === 'history') ? v : null
  }
  const [zoom, setZoom] = useState<Zoom>(() => subZoom() ?? (mvp ? 'trail' : 'tree'))
  useEffect(() => {
    const on = () => {
      const v = subZoom()
      if (v) setZoom(v)
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  const [mine, setMoved] = useState(true)
  /* On /mvp the Databases move is a real entry in the change log, so Undo on Home moves it here too. */
  const moved = mvp ? isOn('db-move') : mine
  const [sel, setSel] = useState<Skill | null>(null)
  const page = useRef<HTMLElement>(null)
  const p = persona()

  /* The degree and skill maps are only written out for the software path so far. */
  const base = journey.personaId === 'sde' ? [{ id: 'tree', label: 'Journey' }, { id: 'journey', label: 'Degree' }, { id: 'skills', label: 'Skills' }] : [{ id: 'tree', label: 'Journey' }]
  /* PLAN-04 on /mvp: four reading distances, nearest first (today, this week, this semester, the degree), then the
     change history. The skill map stays one tap away from its course. */
  const views = mvp
    ? [{ id: 'trail', label: 'Trail' }, { id: 'tree', label: 'Cards' }, { id: 'today', label: 'Today' }, { id: 'week', label: 'This week' }, ...(journey.personaId === 'sde' ? [{ id: 'journey', label: 'Degree' }] : []), { id: 'goals', label: 'Goals' }]
    : base
  const ready = readiness()
  const f = forecast(ready)
  function setView(v: string) {
    setZoom(v as Zoom)
    if (v !== 'skills') setSel(null)
    feel(v === 'skills' ? 'solid' : 'replan')
  }

  /** Moves Databases between semesters, and animates it from where it was. */
  const flip = useRef<DOMRect | null>(null)
  const q = () => page.current?.querySelector<HTMLElement>('[data-c="Databases"]')
  function toggleMove() {
    flip.current = q()?.getBoundingClientRect() ?? null
    if (mvp) {
      if (moved) undo('db-move')
      else if (find('db-move')) redo('db-move')
    } else setMoved((m) => !m)
  }
  useLayoutEffect(() => {
    const a = flip.current
    flip.current = null
    const el = q()
    if (!el || !a) return
    const b = el.getBoundingClientRect()
    el.style.transition = 'none'
    el.style.transform = `translate(${a.left - b.left}px, ${a.top - b.top}px)`
    el.style.zIndex = '5'
    void el.offsetWidth
    el.style.transition = 'transform 620ms cubic-bezier(0.34, 1.36, 0.64, 1)'
    el.style.transform = ''
    el.addEventListener('transitionend', () => (el.style.cssText = ''), { once: true })
    feel('replan', el)
  }, [moved])

  function choose(s: Skill, e: React.MouseEvent) {
    setSel(s)
    feel(SKILL_MOOD[s.state], e.currentTarget)
  }
  useEffect(() => () => rest(null), [])

  /* PLAN-01: one tab per open journey. It moves the focus everywhere, since Home and Plan read the same journey. */
  const journeys = mvp && exploring() ? (['sde', 'pm'] as const) : null
  function focus(id: string) {
    if (id === journey.personaId) return
    journey.personaId = id as 'sde' | 'pm'
    if (id !== 'sde' && zoom === 'journey') setZoom('tree')
    feel('replan')
  }

  return (
    <main ref={page} className={cx('scene plan', { 'mv-plan': mvp })}>
      {mvp && (
        <PlanRail
          onJourney={focus}
          onBranch={(id) => {
            if (zoom !== 'tree') setView('tree')
            window.setTimeout(() => document.getElementById(`br-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), zoom === 'tree' ? 0 : 360)
          }}
        />
      )}
      {journeys && !mvp && (
        <div className="mv-journeys" data-req="PLAN-01">
          <Tabs label="Journey" options={journeys.map((id) => ({ id, label: JOURNEY_NAME[id] }))} value={journey.personaId} quiet onChange={focus} />
        </div>
      )}
      <header className={cx('plan-head', { 'mv-plan-head': mvp })}>
        <div className={mvp ? 'mv-head-copy' : undefined}>
          {!mvp && <p className="h-goal">
            {p.aim}, by {p.by}
            {mvp && (
              <span className="mv-forecast" data-req="PLAN-05">
                {' '}
                · Likely {f.lo}–{f.hi}% by then, at 6 hours a week
              </span>
            )}
          </p>}
          <h1>
            <SwapText text={zoom === 'trail' ? 'Your trail' : zoom === 'today' ? (mvp ? 'By the time you have' : 'Today, by the time you have') : zoom === 'week' ? 'This week' : zoom === 'tree' ? (mvp ? 'Your branches' : `${goalName()}, ${ready}% there`) : zoom === 'journey' ? (mvp ? 'Your degree' : 'Your whole degree') : zoom === 'history' ? (mvp ? 'Plan history' : 'How your plan has changed') : zoom === 'goals' ? 'Your goals, side by side' : zoom === 'exam' ? 'What this paper asks' : 'Data Structures, skill by skill'} />
          </h1>
          {mvp && zoom === 'skills' && (
            <nav className="mv-crumbs" aria-label="Where you are">
              {/* P8: the way back is a real pill, as on Today's subpages. */}
              <button className="pill small mv-crumb-back" onClick={() => setView('journey')}>
                <Icon name="chev" size={14} className="mv-back" /> Degree
              </button>
              <span aria-hidden="true">›</span>
              <span>Data Structures</span>
              <span aria-hidden="true">›</span>
              <b aria-current="page">Skills</b>
            </nav>
          )}
          {mvp && EXPLAIN[zoom] && (
            <p key={zoom} className="mv-explain">
              {EXPLAIN[zoom]}{' '}
              {zoom === 'tree' && journey.personaId === 'sde' && (
                <button className="mv-inline" onClick={() => setView('journey')}>
                  Which courses feed these?
                </button>
              )}
              {zoom === 'journey' && (
                <button className="mv-inline" onClick={() => setView('skills')}>
                  Open the Data Structures skills
                </button>
              )}
            </p>
          )}
        </div>
        {mvp ? (
          <div className="mv-plan-nav">
            {/* Near to far: what to do today, this week, the whole journey, the degree under it. History is the log of all four. */}
            <Tabs label="How far ahead" options={views} value={zoom === 'skills' ? 'journey' : zoom} onChange={setView} />
            <button className={cx('pill small mv-hist', { on: zoom === 'history' })} aria-pressed={zoom === 'history'} onClick={() => setView(zoom === 'history' ? 'tree' : 'history')}>
              <Icon name="clock" size={14} /> History
            </button>
          </div>
        ) : (
          <Tabs label="Plan view" options={views} value={zoom} onChange={setView} />
        )}
      </header>

      <Transition name="board-swap" mode="out-in">
        {zoom === 'trail' ? (
          <Trail key="r" />
        ) : zoom === 'today' ? (
          <TodayView key="d" />
        ) : zoom === 'week' ? (
          <WeekView key="w" />
        ) : zoom === 'history' ? (
          <History key="h" />
        ) : zoom === 'goals' ? (
          <GoalsView key="g" />
        ) : zoom === 'exam' ? (
          <ExamPaper key="x" />
        ) : zoom === 'tree' ? (
          <JourneyTree key="t" />
        ) : zoom === 'journey' ? (
          <div key="j" className="mv-degree-wrap">
          <div className="degree">
            {sems(moved).map((s) => (
              <section key={s.n} className={cx('term', s.c, { 'mv-provisional': mvp && s.c === 'next' && s.n !== 'Sem 6' })}>
                <header>
                  <h2>{s.n}</h2>
                  <small>{mvp && s.c === 'next' && s.n !== 'Sem 6' ? 'Provisional' : s.tag}</small>
                </header>
                {s.list.map((c) => (
                  <button key={c.t} className={cx('course', { moved: c.moved && moved, opens: 'open' in c })} data-c={c.t} onClick={c.open ? () => setZoom('skills') : undefined}>
                    <i className={cx('st', c.s)} />
                    <span>
                      <b>{c.t}</b>
                      <small>{WORDS[c.s]}</small>
                      {mvp && FEEDS[c.t] && <small className="mv-feeds">Feeds {FEEDS[c.t]}</small>}
                    </span>
                    {'open' in c && <Icon name="chev" size={16} />}
                  </button>
                ))}
                <p className="term-foot">{s.done}</p>
              </section>
            ))}
            <section className="term goal">
              <header>
                <h2>{goalName('sde')}</h2>
              </header>
              <small>August 2027</small>
              <Dim name="cap" size={88} />
            </section>
          </div>
          {mvp && <Runway />}
          </div>
        ) : (
          <div key="s" className="graph">
            <div className="graph-map">
              <svg viewBox="0 0 900 280" preserveAspectRatio="none" aria-hidden="true">
                {LINKS.map(([a, b], i) => (
                  <path key={a + b} className={cx('glink', { on: sel && (sel.id === a || sel.id === b) })} pathLength={1} style={{ '--i': i } as CSSProperties} d={link(a, b)} />
                ))}
              </svg>
              {SKILLS.map((s, i) => (
                <button key={s.id} className={cx('sk-node', s.state, { sel: sel?.id === s.id })} style={{ left: `${s.x / 9}%`, top: `${s.y / 2.8}%`, '--i': i } as CSSProperties} aria-label={`${s.label}: ${WORD[s.state]}`} onClick={(e) => choose(s, e)}>
                  {s.label}
                </button>
              ))}
            </div>
            <footer className="graph-foot">
              <div className="legend">
                {Object.entries(WORD).map(([k, w]) => (
                  <span key={k} className={k}>
                    {w}
                  </span>
                ))}
              </div>
              <Transition name="swap-text" mode="out-in">
                {sel ? (
                  <aside key={sel.id} className="diff ev">
                    <div>
                      <b>{sel.label}</b>
                      <small>
                        {WORD[sel.state]}. {sel.ev}
                      </small>
                    </div>
                    <a href={boardHref(sel.id)} className="pill small paper">
                      {sel.state === 'new' ? 'Start' : 'Practise'}
                    </a>
                  </aside>
                ) : (
                  <p key="none" className="muted">
                    Pick a skill to see the evidence behind it.
                  </p>
                )}
              </Transition>
            </footer>
          </div>
        )}
      </Transition>

      <aside className={cx('diff plan-diff t-toast', { 'is-open': zoom === 'journey' })} role="status">
        <Dim name="book" size={34} />
        <Transition name="swap-text" mode="out-in">
          <div key={String(moved)}>
            <b>{moved ? 'I moved Databases up to Sem 5' : 'Databases is back in Sem 6'}</b>
            <small>{moved ? 'You said backend at a product company, so it now comes before electives.' : 'Tell me if you’d like it earlier again.'}</small>
          </div>
        </Transition>
        <button className="pill small dark" tabIndex={zoom === 'journey' ? 0 : -1} onClick={toggleMove}>
          <Icon name="undo" size={14} /> <SwapText text={moved ? 'Undo' : 'Move it back'} />
        </button>
      </aside>
    </main>
  )
}
