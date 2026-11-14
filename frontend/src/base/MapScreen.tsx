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
import { WeekHours, WeekView } from '@/mvp/Distance'
import History from '@/mvp/History'
import { useMvp } from '@/mvp/edition'
import { find, forecast, isOn, log, redo, undo } from '@/mvp/log'
import { exploring } from '@/mvp/next'
import { JOURNEY_NAME } from '@/mvp/readiness'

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
  week: 'The next seven days. Each card is one session; only today is fixed, the rest moves as you prove things.',
  tree: 'Your goal as branches of skill cards. A card turns Proven when you show it on the Board.',
  journey: 'The courses that teach your cards, term by term. Open a course to see its skills.',
  skills: 'The skills inside Data Structures and how they build on each other.',
  history: 'Every change to your plan, newest first, with why it happened.'
}
/** The goal's progress: a full faint track, the done part drawn over it, and the number in the middle (review W1). */
function Ring({ value }: { value: number }) {
  const r = 20
  const c = 2 * Math.PI * r
  return (
    <span className="mv-ring" aria-hidden="true">
      <svg viewBox="0 0 44 44" width="44" height="44">
        <circle cx="22" cy="22" r={r} />
        <circle cx="22" cy="22" r={r} strokeDasharray={`${(c * value) / 100} ${c}`} transform="rotate(-90 22 22)" />
      </svg>
      <b>
        {value}
        <small>%</small>
      </b>
    </span>
  )
}
const SKILL_MOOD: Record<State, MoodId> = { proven: 'proven', going: 'listening', shaky: 'notYet', new: 'notStarted' }

export default function MapScreen() {
  useTrack(journey, log)
  const mvp = useMvp()
  type Zoom = 'week' | 'tree' | 'journey' | 'skills' | 'history'
  const [zoom, setZoom] = useState<Zoom>('tree')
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
    ? [{ id: 'week', label: 'Week' }, { id: 'tree', label: 'Journey' }, ...(journey.personaId === 'sde' ? [{ id: 'journey', label: 'Degree' }] : []), { id: 'history', label: 'History' }]
    : base
  const ready = readiness()
  const f = forecast(ready)
  /* Review P4: one goal name everywhere on /mvp, the same one the journey tabs and Home use. */
  const name = goalName()
  /* P1: the tabs stay pinned on scroll; once the line above them has scrolled away they get a backing. */
  const nav = useRef<HTMLElement>(null)
  const [stuck, setStuck] = useState(false)
  useEffect(() => {
    const el = nav.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    const io = new IntersectionObserver(([e]) => setStuck(!!e && e.intersectionRatio < 1), { threshold: 1, rootMargin: '-73px 0px 0px 0px' })
    io.observe(el)
    return () => io.disconnect()
  }, [mvp])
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

  /** The note about the Databases move, with its undo. On / it floats as a toast; on /mvp it sits under the degree. */
  function moveNote(className: string, open: boolean) {
    return (
      <aside className={cx('diff', className)} role="status">
        <Dim name="book" size={34} />
        <Transition name="swap-text" mode="out-in">
          <div key={String(moved)}>
            <b>{moved ? 'I moved Databases up to Sem 5' : 'Databases is back in Sem 6'}</b>
            <small>{moved ? 'You said backend at a product company, so it now comes before electives.' : 'Tell me if you’d like it earlier again.'}</small>
          </div>
        </Transition>
        <button className="pill small dark" tabIndex={open ? 0 : -1} onClick={toggleMove}>
          <Icon name="undo" size={14} /> <SwapText text={moved ? 'Undo' : 'Move it back'} />
        </button>
      </aside>
    )
  }

  return (
    <main ref={page} className={cx('scene plan', { 'mv-plan': mvp })}>
      {mvp ? (
        /* /mvp header, four short lines on one left edge: the goal (a quiet switch when two journeys are open), the
           title with its ring, the forecast, then the tabs. Only the open tab says what it is, in one caption line. */
        <header className="plan-head mv-plan-head">
          <div className="mv-eyebrow" data-req="PLAN-01">
            {journeys ? (
              <label className="mv-goal-pick">
                <span className="mv-sr">Goal</span>
                <select value={journey.personaId} onChange={(e) => focus(e.target.value)}>
                  {journeys.map((id) => (
                    <option key={id} value={id}>
                      {JOURNEY_NAME[id]}
                    </option>
                  ))}
                </select>
                <Icon name="chev" size={14} />
              </label>
            ) : (
              <span>{name}</span>
            )}
          </div>
          <h1 className="mv-plan-title">
            <Ring value={ready} />
            {/* The eyebrow names the goal; the title names the milestone on the way to it (SDE-ready). */}
            <span>
              {p.goal}
              <span className="mv-sr">, {ready}% there</span>
            </span>
          </h1>
          <p className="mv-plan-sub" data-req="PLAN-05">
            Likely {f.lo}–{f.hi}% by {p.by} at 6 hours a week.
          </p>
          <nav ref={nav} className="mv-plan-nav" data-stuck={stuck ? 'true' : undefined} aria-label="Plan views">
            <Tabs label="Plan views" options={views} value={zoom === 'skills' ? 'journey' : zoom} quiet onChange={setView} />
          </nav>
          <div key={zoom} className="mv-tab-desc">
            {zoom === 'skills' && (
              /* Review P8: Skills is one course opened from the Degree, so the way back is a pill. */
              <button className="pill small mv-to-degree" onClick={() => setView('journey')}>
                <Icon name="chev" size={14} /> Degree
              </button>
            )}
            <p>
              {EXPLAIN[zoom]}{' '}
              {zoom === 'tree' && journey.personaId === 'sde' && (
                <button className="mv-inline" onClick={() => setView('journey')}>
                  Which courses teach these?
                </button>
              )}
              {zoom === 'journey' && (
                <button className="mv-inline" onClick={() => setView('skills')}>
                  Open the Data Structures skills
                </button>
              )}
            </p>
            {zoom === 'week' && <WeekHours />}
          </div>
        </header>
      ) : (
        <header className="plan-head">
          <div>
            <p className="h-goal">
              {p.aim}, by {p.by}
            </p>
            <h1>
              <SwapText text={zoom === 'tree' ? `${p.goal}, ${ready}% there` : zoom === 'journey' ? 'Your whole degree' : 'Data Structures, skill by skill'} />
            </h1>
          </div>
          <Tabs label="Plan view" options={views} value={zoom} onChange={setView} />
        </header>
      )}

      <Transition name="board-swap" mode="out-in">
        {zoom === 'week' ? (
          <WeekView key="w" />
        ) : zoom === 'history' ? (
          <History key="h" />
        ) : zoom === 'tree' ? (
          <JourneyTree key="t" />
        ) : zoom === 'journey' ? (
          <div key="j" className={cx({ 'mv-degree-wrap': mvp })}>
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
                <h2>{mvp ? name : 'SDE-ready'}</h2>
              </header>
              <small>August 2027</small>
              <Dim name="cap" size={88} />
            </section>
          </div>
          {/* Review P5: on /mvp the note about the move sits under the columns, in the page, not floating over them. */}
          {mvp && moveNote('mv-degree-note', true)}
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
            {mvp && (
              /* Review PP4: a phone is too narrow for the map, so the same skills read as a list, in learning order. */
              <ul className="mv-skill-list" aria-label="Data Structures skills">
                {SKILLS.map((s) => (
                  <li key={s.id}>
                    <button className={cx('mv-skill-row', { sel: sel?.id === s.id })} aria-pressed={sel?.id === s.id} onClick={(e) => choose(s, e)}>
                      <i className={cx('mv-skill-dot', s.state)} aria-hidden="true" />
                      <b>{s.label}</b>
                      <small>{WORD[s.state]}</small>
                    </button>
                  </li>
                ))}
              </ul>
            )}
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
                    <a href="#board" className="pill small paper">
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

      {!mvp && moveNote(cx('plan-diff t-toast', { 'is-open': zoom === 'journey' }), zoom === 'journey')}
    </main>
  )
}
