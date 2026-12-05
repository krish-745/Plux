/**
 * Every side sheet Plan opens, on the design system's own parts. One sheet at a time, keyed by plan.sheet; every
 * change a sheet makes has an Undo. No boxes inside the sheet's box: things are separated by space and hairlines, and
 * the chosen thing sits on the header's own tile tint (--tile-on). Selections move with the Lustre rail indicator
 * (.lu-rail[data-axis='x']), grids deal in (.lu-deal), numbers roll (Count, .lu-num), a count with a goal is a
 * .ui-pill-meter, and secondary detail sits behind a one-line link in a popover.
 *
 *   Every card  real card faces by course, filtered by proof on a rail; the grid re-deals on each pick
 *   Exams       a rail of papers; the date and a countdown; what each topic was asked, as a count and a strip of years
 *   History     the plan's versions as a trail (applied solid, the proposal dotted on top), the detail as a diff
 *   Goals       three goals side by side, interest beside evidence; a lead switch shows its cost before it happens
 */
import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { proxy } from 'valtio/vanilla'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { SideSheet } from '@/base/Sheet'
import { DeckFace } from '@/mvp/PlainCard'
import { findSkill } from '@/base/journey'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import {
  BLOCKED, COURSE_ADDED, COURSES, DEEP, ELECTIVES, EXAMS, FACE, GOALS, INTEREST_STEP, NOT_PUBLISHED, PAPERS,
  PROBE, PROOF_WORD, RECORD, REGISTRATION, RULE, SHARED, SKIPS, STALE, STOPS, SWITCH_COST, holdsUp, stop,
  type By, type Move, type ProofState, type Version,
} from './data'
import { act, courseBy, days, decidePutBack, fmtMin, plan, runwayOf, setCgpa, terms, tintOf, versions, writeLog, type Sheet } from './state'
import { canObject, isLive, liveEntry, type LiveVersion } from './api'
import { TrailCard } from './parts'
import './sheets.css'

type K = NonNullable<Sheet>['k']

/* ── small shared parts ── */

/** the proof word with its mark (never colour alone) */
const DOT: Partial<Record<ProofState, string>> = { proven: 'green', review_due: 'amber', practising: 'lav' }
const Proof = ({ s }: { s: ProofState }) => <span className={cx('ui-dot pls-proof', DOT[s] ?? 'none')}>{PROOF_WORD[s]}{s === 'you_said_so' ? ', you said' : ''}</span>
const Cite = ({ children, held }: { children: ReactNode; held?: boolean }) => <span className={cx('pls-cite', held && 'held')}><Icon name="book" size={13} />{children}</span>
const Link = ({ children, onClick }: { children: ReactNode; onClick: () => void }) => <button type="button" className="pls-link" onClick={onClick}>{children}</button>
const H = ({ children, aside }: { children: ReactNode; aside?: ReactNode }) => <header className="pls-h"><h3>{children}</h3>{aside != null && <span className="pls-h-aside">{aside}</span>}</header>

/** a count against its goal: the design system's pill meter, a green stroke round the tag as far as it's come */
const PillMeter = ({ n, of, children, label }: { n: number; of: number; children: ReactNode; label?: string }) => (
  <span className="pill small ghosted ui-pill-meter pls-pm" style={{ '--v': of ? Math.min(1, n / of) : 0, '--pill-r': '15px' } as CSSProperties} aria-label={label}>
    {children}
    {n > 0 && <svg className="ui-pill-meter-ring" aria-hidden="true"><rect pathLength="1" /></svg>}
  </span>
)

/**
 * A choice along a row, on the Lustre rail indicator: a paper slab under the chosen tile that stretches toward the
 * next one and settles (.lu-rail[data-axis='x'], --at, --n, --rail-row = the tile pitch, data-dir='left' going left).
 */
function RailX<T extends string>({ label, items, value, onChange, pitch }: { label: string; items: { v: T; t: ReactNode; n?: number }[]; value: T; onChange: (v: T) => void; pitch: number }) {
  const at = Math.max(0, items.findIndex((i) => i.v === value))
  const [dir, setDir] = useState<'left' | 'right'>('right')
  return (
    <div role="tablist" aria-label={label} className="lu-rail pls-rail" data-axis="x" data-dir={dir} style={{ '--at': at, '--n': items.length, '--rail-row': `${pitch}px` } as CSSProperties}>
      {items.map((i, k) => (
        <button key={i.v} type="button" role="tab" aria-selected={k === at} className={cx('pls-rail-t', k === at && 'on')} style={{ width: pitch }} onClick={() => { setDir(k < at ? 'left' : 'right'); onChange(i.v) }}>
          <span>{i.t}</span>
          {i.n != null && <span className="pls-rail-n"><Count value={i.n} /></span>}
        </button>
      ))}
    </div>
  )
}

/** a small card in a row: a face, its name and proof word; opens its own sheet */
function CardChip({ id }: { id: string }) {
  const s = stop(id)
  const skill = findSkill(id)
  if (!s || !skill) return null
  return (
    <button type="button" className="pls-chip" onClick={() => act.open({ k: 'card', id })}>
      <span className="pls-chip-face" aria-hidden="true"><DeckFace skill={skill} proof={FACE[s.state]} as="div" /></span>
      <span className="pls-chip-t"><b>{s.t}</b><Proof s={s.state} /></span>
    </button>
  )
}

/* ── a card ── */
function CardSheet({ id }: { id: string }) {
  const s = stop(id)
  const skill = findSkill(id)
  if (!s || !skill) return null
  const course = COURSES.find((c) => c.code === s.course)
  const counts = id === 'recursion' ? SHARED.places : [s.course ?? 'Outside your courses', 'Backend engineer']
  const ups = holdsUp(id)
  return (
    <>
      <div className="pls-card">
        <span className="pls-card-face"><DeckFace skill={skill} proof={FACE[s.state]} as="div" /></span>
        <div className="pls-card-t">
          <Proof s={s.state} />
          <p className="pls-lead">{s.ev}</p>
          <p className="pls-note">{s.why}</p>
          <p className="pls-faint">{course ? `${course.code} ${course.t}` : 'Outside your courses'} · counts for {counts.join(' and ')}</p>
        </div>
      </div>
      {s.noCheck && <p className="pls-line"><Icon name="lock" size={15} />{id === 'project' ? 'A person checks this one. Code can’t tell if a project is live and used.' : 'No check exists for this yet, so it counts as told, not proven.'}</p>}
      {s.needs.length > 0 && <section className="pls-sec"><H>Stands on</H><div className="pls-chips">{s.needs.map((n) => <CardChip key={n} id={n} />)}</div></section>}
      {ups.length > 0 && <section className="pls-sec"><H>Holds up</H><div className="pls-chips">{ups.map((u) => <CardChip key={u.id} id={u.id} />)}</div></section>}
    </>
  )
}
function cardFoot(id: string) {
  const s = stop(id)
  if (!s) return null
  if (s.headStart) return <button type="button" className="pill ghosted" onClick={() => toast('Arrays is back on the trail', { description: 'A 5-minute review, Sunday', action: { label: 'Undo', onAction: () => toast('Arrays is off the trail again') } })}>Put it back on the trail</button>
  if (s.noCheck) return null
  return <>
    <button type="button" className="pill accent" onClick={() => toast(`Opens the Board: ${s.t}`, { description: '10 min' })}>Practise</button>
    {s.state !== 'not_started' && <button type="button" className="pill ghosted" onClick={() => toast(`A 3-question check on ${s.t}`, { description: '2 min' })}>Check it · 2 min</button>}
  </>
}

/* ── a course ── */
function CourseSheet({ code }: { code: string }) {
  useTrack(plan)
  if (code === COURSE_ADDED.code) return (
    <>
      <p className="pls-lead">Added by {COURSE_ADDED.by.toLowerCase()}, {COURSE_ADDED.when.toLowerCase()}.</p>
      <p className="pls-note">It isn’t mapped to cards yet, so the plan can’t place its topics. {COURSE_ADDED.moved[0]}</p>
      <Cite held>Course map, not mapped yet</Cite>
    </>
  )
  const c = courseBy(code)
  if (!c) return null
  const meta = <span className="pls-faint">{c.cr} credits · {c.kind.toLowerCase()}</span>
  if (!c.syllabus) return (
    <>
      {meta}
      <div className="pls-empty">
        <Icon name="notes" size={22} />
        <p className="pls-lead">Its syllabus isn’t written yet.</p>
        <p className="pls-note">Without its topics, the plan can’t place this course on your trail.</p>
      </div>
    </>
  )
  const proven = c.topics.filter((t) => t.state === 'proven').length
  return (
    <>
      <div className="pls-row between">{meta}<PillMeter n={proven} of={c.topics.length}>{proven}/{c.topics.length} topics proven</PillMeter></div>
      <ul className="pls-list">
        {c.topics.map((t) => (
          <li key={t.t} className="pls-topic">
            <div className="pls-row between"><b>{t.t}</b><Proof s={t.state} /></div>
            <p className="pls-faint">{t.micro.join(' · ')}</p>
            <div className="pls-row">
              <span className="pls-faint">{t.week ? `${t.week}% of the marks` : 'Not weighted yet'}</span>
              {t.card && <Link onClick={() => act.open({ k: 'card', id: t.card! })}>Open the card</Link>}
            </div>
          </li>
        ))}
      </ul>
    </>
  )
}

/* ── a day ── */
function DaySheet({ i }: { i: number }) {
  useTrack(plan)
  const d = days()[i]
  if (!d) return null
  const total = d.sessions.reduce((a, s) => a + s.m, 0)
  // GAP (T279 row 11): moving a clashing session has no route (no session reschedule; nearest is POST /api/engine2/{sid}/levers/{kind}). Sample days only; live days carry no clash.
  const move = () => { plan.clashMoved = true; toast('Search trees moved to Sun, 11 am', { action: { label: 'Undo', onAction: () => (plan.clashMoved = false) } }) }
  return (
    <>
      <div className="pls-row wrap">
        {d.label && <span className={cx('pl-tag', d.label.kind === 'exam' ? 'exam' : 'event')}>{d.label.word}</span>}
        {d.busy && <span className="pls-line tight"><Icon name="lock" size={13} />{d.busy}</span>}
        <span className="pls-faint pls-push">{total ? `${fmtMin(total)} planned` : 'Nothing planned'}</span>
      </div>
      {d.sessions.length ? (
        <ol className="pls-day">
          {d.sessions.map((s) => (
            <li key={s.id}>
              <span className="pls-at">{s.at}</span>
              <button type="button" className="pls-sess" onClick={() => s.card && act.open({ k: 'card', id: s.card })} disabled={!s.card}>
                <i style={{ background: tintOf(s.course) }} aria-hidden="true" />
                <span><b>{s.t}</b><span className="pls-faint">{s.course} · {s.m} min · {s.added ? 'added back' : s.kind}</span></span>
              </button>
            </li>
          ))}
        </ol>
      ) : <p className="pls-note">A free day. The plan keeps it that way.</p>}
      {d.clash && !plan.clashMoved && (
        <section className="pls-sec">
          <p className="pls-lead pls-line"><Icon name="alert" size={16} />Search trees clashes with the {d.clash.with.toLowerCase()} at {d.clash.at}.</p>
          <p className="pls-note">Your calendar says so. Moving it keeps all 30 minutes.</p>
          <div className="pls-row"><button type="button" className="pill small accent" onClick={move}>Move to {d.clash.move}</button></div>
        </section>
      )}
      {plan.clashMoved && d.d === 'Sat' && <p className="pls-line"><Icon name="check" size={15} />Search trees moved to Sun, 11 am. <Link onClick={() => (plan.clashMoved = false)}>Undo</Link></p>}
    </>
  )
}

/* ── goals: interest beside evidence, never merged; a switch shows its cost before it happens ── */
function GoalsSheet() {
  useTrack(plan)
  const roleOf = (id: string, base: string) => (id === plan.lead ? 'lead' : base === 'lead' ? 'exploring' : base)
  const lead = GOALS.find((g) => g.id === plan.lead)!
  const to = GOALS.find((g) => g.id === plan.switching)
  const cost = to ? SWITCH_COST[to.id] : null
  const make = () => {
    if (!to) return
    const prev = plan.lead
    act.lead(to.id)
    toast(`${to.t} is your lead`, { description: 'Your plan moves to it from tomorrow', action: { label: 'Undo', onAction: () => act.lead(prev) } })
  }
  return (
    <>
      <div className="pls-goals">
        {GOALS.map((g) => {
          const role = roleOf(g.id, g.role)
          const step = INTEREST_STEP[g.interest]
          return (
            <article key={g.id} className={cx('pls-goal', role === 'lead' && 'is-lead', role === 'paused' && 'is-paused', plan.switching === g.id && 'is-picked')}>
              <header className="pls-goal-h">
                <b>{g.t}</b>
                <span className="pls-faint">{role === 'lead' ? <span className="pls-role"><Icon name="flag" size={13} />Your lead</span> : role === 'paused' ? `Paused on ${g.pausedOn}` : 'Exploring'}</span>
              </header>
              <div className="pls-goal-part">
                <span className="pls-label">Interest</span>
                <span className="pls-steps" role="img" aria-label={`${g.interest}, ${step} of 3`}>{[1, 2, 3].map((n) => <i key={n} data-on={n <= step ? '' : undefined} />)}</span>
                <b className="pls-goal-word">{g.interest}</b>
                <p className="pls-faint">{g.interestWhy}.</p>
              </div>
              <div className="pls-goal-part">
                <span className="pls-label">Evidence</span>
                <PillMeter n={g.proven} of={g.of} label={`${g.proven} of ${g.of} cards proven`}>{g.proven}/{g.of} proven</PillMeter>
                <p className="pls-faint">{g.coverage == null ? 'Your courses aren’t mapped to it.' : `Your courses cover ${Math.round(g.coverage * 100)}%.`} {g.outside} steps sit outside them.</p>
              </div>
              <footer className="pls-goal-f">
                {role === 'lead' ? <span className="pls-line tight"><Icon name="check" size={14} />{g.ready}% ready</span>
                  : role === 'paused' ? <button type="button" className="pill small ghosted" onClick={() => toast(`${g.t} is back to exploring`, { description: 'It pushes nothing on your plan yet', action: { label: 'Undo', onAction: () => toast(`${g.t} is paused again`) } })}>Resume</button>
                  : <button type="button" className={cx('pill small', plan.switching === g.id ? 'picked' : 'ghosted')} aria-expanded={plan.switching === g.id} onClick={() => (plan.switching = plan.switching === g.id ? null : g.id)}>Make it my lead</button>}
              </footer>
            </article>
          )
        })}
      </div>
      {cost && to && (
        <section key={to.id} className="pls-sec pls-rise" aria-label="What the switch would change">
          <H aside={`from ${lead.t}`}>Making {to.t} your lead</H>
          <div className="pls-diff">
            <div><span className="pls-label">Adds</span>{cost.adds.map((a) => <p key={a} className="pls-add"><Icon name="plus" size={13} />{a}</p>)}</div>
            <div><span className="pls-label">Drops</span>{cost.drops.map((a) => <p key={a} className="pls-drop">{a}</p>)}</div>
            <div><span className="pls-label">Courses</span>{cost.courses.map((a) => <p key={a}>{a}</p>)}</div>
            <div><span className="pls-label">Your week</span><p className="pls-big">+{cost.hours} h</p></div>
          </div>
          <div className="pls-row">
            <button type="button" className="pill small accent" onClick={make}>Yes, make it my lead</button>
            <button type="button" className="pill small ghosted" onClick={() => (plan.switching = null)}>Keep {lead.t}</button>
          </div>
        </section>
      )}
      <div className="pls-row">
        <Link onClick={() => act.open({ k: 'probe' })}>Try Product or founder first, in a probe sprint</Link>
        <Link onClick={() => act.open({ k: 'deep' })}>Other goals, mapped</Link>
      </div>
    </>
  )
}

/* ── the probe: predict, then check; the band is set before you start ── */
const SURE = [{ v: '1', t: 'Unsure' }, { v: '2', t: 'Fairly sure' }, { v: '3', t: 'Sure' }]
function ProbeSheet() {
  useTrack(plan)
  const done = PROBE.skills.filter((k) => plan.probe[k.id]?.ans != null)
  const right = done.filter((k) => plan.probe[k.id]!.ans === k.a).length
  return (
    <>
      <p className="pls-note">{PROBE.why}</p>
      <p className="pls-line"><Icon name="flag" size={15} />{PROBE.band}</p>
      <div className="pls-row"><PillMeter n={done.length} of={3}>{done.length}/3 answered</PillMeter></div>
      <ol className="pls-list">
        {PROBE.skills.map((k, n) => {
          const st = plan.probe[k.id] ?? {}
          return (
            <li key={k.id} className={cx('pls-q', st.ans != null && 'done')}>
              <span className="pls-faint">{n + 1} · {k.t}</span>
              <p className="pls-lead">{k.q}</p>
              {st.pred == null ? (
                <div className="pls-col"><span className="pls-faint">Before you answer: how sure are you?</span>
                  <SegmentedControl className="ui-seg" aria-label="How sure" value="" onValueChange={(v) => v && (plan.probe[k.id] = { pred: Number(v) })}>
                    <SegmentedControlIndicator className="ui-seg-ind" />
                    {SURE.map((i) => <SegmentedControlItem key={i.v} value={i.v} className="ui-seg-item">{i.t}</SegmentedControlItem>)}
                  </SegmentedControl></div>
              ) : st.ans == null ? (
                <div className="pls-row wrap">{k.opts.map((o, j) => <button key={o} type="button" className="pill small ghosted" onClick={() => (plan.probe[k.id] = { ...st, ans: j })}>{o}</button>)}</div>
              ) : (
                <p className="pls-row"><span className={cx('ui-dot', st.ans === k.a ? 'green' : 'amber')}>{st.ans === k.a ? 'Right' : `It’s “${k.opts[k.a]}”`}</span><span className="pls-faint">You said {SURE[st.pred - 1]!.t.toLowerCase()}</span></p>
              )}
            </li>
          )
        })}
      </ol>
      {done.length === 3 && (
        <section className="pls-sec pls-rise">
          <p className="pls-lead">{right} of 3 right. {right >= 2 ? 'That passes the band you set.' : 'That’s under the band you set.'}</p>
          <p className="pls-note">{right >= 2 ? 'Your evidence for Product or founder moves up. Your interest stays as you said it.' : 'Your interest stays Keen. The evidence says start smaller.'}</p>
          <div className="pls-row"><Link onClick={() => (plan.probe = {})}>Try it again</Link></div>
        </section>
      )}
    </>
  )
}

/* ── exams: what was asked, by count, never what will be ── */
/** the archive's years for a paper: the last `papers` years up to the newest one asked */
const yearsOf = (p: (typeof PAPERS)[number]) => {
  const last = Math.max(2025, ...p.topics.flatMap((t) => t.years))
  return Array.from({ length: p.papers }, (_, i) => last - p.papers + 1 + i)
}
/** the paper picked inside the Exams sheet, so its foot knows whether a mock is possible */
const ui = proxy({ paper: 'ds' })
function ExamsSheet({ start }: { start?: string }) {
  useTrack(plan, ui)
  useLayoutEffect(() => { ui.paper = start ?? 'ds' }, [start])
  const id = ui.paper
  const setId = (v: string) => { ui.paper = v }
  const p = PAPERS.find((x) => x.id === id) ?? PAPERS[0]!
  const ex = EXAMS.find((e) => e.paper === p.id)
  const years = yearsOf(p)
  const setDate = (d: string) => { plan.examDate = d; toast(`${p.t}: ${d}`, { description: 'Until the institute confirms', action: { label: 'Undo', onAction: () => (plan.examDate = null) } }) }
  return (
    <>
      <RailX label="Which exam" pitch={204} value={p.id} onChange={setId} items={PAPERS.map((x) => ({ v: x.id, t: x.t }))} />
      <div key={p.id} className="pls-rise pls-col gap">
        <header className="pls-when">
          {ex?.when ? (
            <><b className="pls-when-d">{ex.when}</b><span className="pls-when-n">in <span key={ex.inDays} className="lu-num">{ex.inDays}</span> days</span></>
          ) : plan.examDate ? (
            <><b className="pls-when-d">{plan.examDate}</b><span className="pls-faint">You set this. It isn’t confirmed yet. <Link onClick={() => (plan.examDate = null)}>Undo</Link></span></>
          ) : (
            <><b className="pls-when-d none">No date yet</b><span className="pls-faint">The institute hasn’t published it, so there’s no countdown.</span></>
          )}
        </header>
        <p className="pls-faint">{p.mins} minutes · {p.papers} past {p.papers === 1 ? 'paper' : 'papers'}{p.official ? '' : ' on record'}</p>
        {!ex?.when && !plan.examDate && (
          <div className="pls-row wrap"><span className="pls-faint">When it’s out, set it:</span>{NOT_PUBLISHED.map((d) => <button key={d} type="button" className="pill small ghosted" onClick={() => setDate(d)}>{d}</button>)}</div>
        )}
        {p.eligible ? (
          <section className="pls-sec">
            <H aside={p.official && <Cite>{p.official}</Cite>}>What it asked</H>
            <ul className="pls-asked">
              {p.topics.map((t) => {
                const s = t.card ? stop(t.card) : null
                return (
                  <li key={t.t}>
                    <b className="pls-asked-t">{t.t}</b>
                    <PillMeter n={t.n} of={p.papers} label={`Asked in ${t.n} of ${p.papers} papers`}>{t.n}/{p.papers}</PillMeter>
                    <span className="pls-years" role="img" aria-label={`Asked in ${t.years.join(', ')}`}>
                      {years.map((y) => <span key={y} className={cx('pls-year', t.years.includes(y) && 'on')}><i />{String(y).slice(2)}</span>)}
                    </span>
                    {s ? <button type="button" className="pls-yours" onClick={() => act.open({ k: 'card', id: s.id })}><Proof s={s.state} /><Icon name="chev" size={13} /></button> : <span className="pls-faint pls-yours">No card yet</span>}
                  </li>
                )
              })}
            </ul>
            <p className="pls-faint">Counts of what past papers asked. Not a guess at what this one will.</p>
          </section>
        ) : (
          <p className="pls-line"><Icon name="checked-doc" size={15} />Only {p.papers} past paper so far. Too few to show what it asks.</p>
        )}
      </div>
    </>
  )
}

/* ── every card: real faces by course, filtered by proof on a rail, re-dealt on each pick ── */
type Filter = 'all' | 'proven' | 'practising' | 'review_due' | 'not_started'
const inFilter = (s: ProofState, f: Filter) => f === 'all' || s === f || (f === 'not_started' && s === 'you_said_so')
function CardsSheet() {
  const [f, setF] = useState<Filter>('all')
  const n = (x: Filter) => STOPS.filter((s) => inFilter(s.state, x)).length
  const groups = [
    ...COURSES.map((c) => ({ k: c.code, t: c.code, sub: c.t, ids: STOPS.filter((s) => s.course === c.code && inFilter(s.state, f)).map((s) => s.id) })),
    { k: 'out', t: 'Outside your courses', sub: '', ids: STOPS.filter((s) => !s.course && inFilter(s.state, f)).map((s) => s.id) },
  ].filter((g) => g.ids.length)
  const proven = n('proven')
  return (
    <>
      <div className="pls-row between">
        <RailX label="Show cards" pitch={124} value={f} onChange={setF} items={[
          { v: 'all', t: 'All', n: n('all') }, { v: 'proven', t: 'Proven', n: n('proven') }, { v: 'practising', t: 'In progress', n: n('practising') },
          { v: 'review_due', t: 'Shaky', n: n('review_due') }, { v: 'not_started', t: 'Not started', n: n('not_started') },
        ]} />
      </div>
      <p className="pls-faint">{proven} of {STOPS.length} proven. A card is proven by a check, never by saying so.</p>
      {groups.length ? groups.map((g) => (
        <section key={g.k} className="pls-sec">
          <H aside={`${g.ids.length} ${g.ids.length === 1 ? 'card' : 'cards'}`}>{g.t}{g.sub && <span className="pls-h-sub"> {g.sub}</span>}</H>
          <div key={f} className="pls-deck lu-deal">{g.ids.map((id) => <TrailCard key={id} id={id} w={96} />)}</div>
        </section>
      )) : <p className="pls-note">None right now.</p>}
    </>
  )
}

/* ── history: the plan's versions as a trail, the picked one as a diff ── */
const WHO: Record<By, { icon: string; word: string }> = { You: { icon: 'user', word: 'You' }, Plux: { icon: 'route', word: 'Plux' }, Institute: { icon: 'checked-doc', word: 'The institute' } }
type Node =
  | { k: 'v'; x: Version }
  | { k: 'stale' }
  | { k: 'blocked' }
  | { k: 'added' }
const nodeId = (n: Node) => (n.k === 'v' ? `v${n.x.v}` : n.k)

function HistorySheet({ focus }: { focus?: number }) {
  useTrack(plan)
  const all = [...versions()].reverse()
  const live = !!plan.live?.log.versions
  const nodes: Node[] = []
  if (plan.scenario === 'course' && !live) nodes.push({ k: 'added' })
  all.forEach((x, i) => {
    nodes.push({ k: 'v', x })
    if (live) return
    /* the stale proposal and the refused change sit beside today's proposal, where they happened */
    if (x.tier === 'proposed' || (i === 0 && !all.some((y) => y.tier === 'proposed'))) nodes.push({ k: 'stale' }, { k: 'blocked' })
  })
  const first = focus != null ? `v${focus}` : nodes.length ? nodeId(nodes.find((n) => n.k === 'v' && n.x.tier === 'proposed') ?? nodes[0]!) : ''
  const [sel, setSel] = useState(first)
  const cur = nodes.find((n) => nodeId(n) === sel) ?? nodes[0]
  if (!cur) return <p className="pls-note">No changes to your plan yet.</p>
  return (
    <div className="pls-hist">
      <ol className="pls-trail" aria-label="How your plan has changed">
        {nodes.map((n, i) => {
          const id = nodeId(n)
          const quiet = n.k === 'stale' || n.k === 'blocked'
          const proposed = n.k === 'v' && n.x.tier === 'proposed'
          /* the line above a node: dotted while it leads to the proposal, solid through what's applied */
          const next = nodes[i + 1]
          const dottedBelow = proposed || quiet || (next && next.k !== 'v')
          return (
            <li key={id} className={cx('pls-node', quiet && 'quiet', proposed && 'proposed', n.k === 'added' && 'inst', dottedBelow && 'dotted-below', i === nodes.length - 1 && 'last')}>
              <button type="button" className={cx('pls-node-b', id === sel && 'on')} aria-current={id === sel ? 'true' : undefined} onClick={() => setSel(id)}>
                <span className="pls-node-dot" aria-hidden="true" />
                <span className="pls-node-t">
                  {n.k === 'v' ? <>
                    <b className={cx((isLive(n.x) ? n.x.status === 'put_back' : plan.putBack.includes(n.x.v)) && 'pls-struck')}>{n.x.why}</b>
                    <span className="pls-faint">{n.x.when ? `${n.x.when} · ` : ''}{isLive(n.x) ? n.x.source : WHO[n.x.by].word}{proposed ? ', asks you' : ''}</span>
                  </> : n.k === 'stale' ? <>
                    <b className="pls-struck">{STALE.why}</b><span className="pls-faint">Went stale</span>
                  </> : n.k === 'blocked' ? <>
                    <b>{BLOCKED.ask}</b><span className="pls-faint">Not allowed</span>
                  </> : <>
                    <b>{COURSE_ADDED.code} {COURSE_ADDED.t} added</b><span className="pls-faint">{COURSE_ADDED.when} · The institute</span>
                  </>}
                </span>
              </button>
            </li>
          )
        })}
      </ol>
      <PastWeeks />
      <div key={sel} className="pls-detail pls-rise">
        {cur.k === 'v' ? <VersionDetail x={cur.x} /> : cur.k === 'stale' ? (
          <>
            <span className="pls-faint">A proposal that went stale</span>
            <p className="pls-big pls-struck">{STALE.why}</p>
            <p className="pls-note">{STALE.said} Nothing changed.</p>
          </>
        ) : cur.k === 'blocked' ? (
          <>
            <span className="pls-faint">You asked, the rules said no</span>
            <p className="pls-big">{BLOCKED.ask}</p>
            <p className="pls-note">{BLOCKED.rule}</p>
            <div className="pls-sec"><span className="pls-label">The nearest plan they allow</span><p className="pls-lead">{BLOCKED.nearest}</p></div>
            <div className="pls-row"><button type="button" className="pill small accent" onClick={() => toast('Recursion: 5 minutes a day until Monday', { action: { label: 'Undo', onAction: () => toast('Back as it was') } })}>Use that plan</button></div>
          </>
        ) : (
          <>
            <span className="pls-faint">{COURSE_ADDED.when}, by the institute</span>
            <p className="pls-big">{COURSE_ADDED.code} {COURSE_ADDED.t} joined {COURSE_ADDED.term}</p>
            <p className="pls-note">{COURSE_ADDED.moved[0]} It isn’t mapped to cards yet.</p>
            <div className="pls-row"><Link onClick={() => act.open({ k: 'course', code: COURSE_ADDED.code })}>See the course</Link></div>
          </>
        )}
      </div>
    </div>
  )
}

/** C29: finished weeks from /plan/past, newest first; nothing when the route failed or there are none yet */
function PastWeeks() {
  useTrack(plan)
  const ws = plan.live?.past
  if (!ws?.length) return null
  return (
    <section className="pls-sec">
      <span className="pls-label">Finished weeks</span>
      <ul className="pls-list">
        {ws.map((w) => <li key={w.week} className="pls-line"><b>Week {w.week}</b><span className="pls-faint">{w.done} of {w.blocks} steps done{w.versions ? ` · ${w.versions}` : ''}</span></li>)}
      </ul>
    </section>
  )
}

/** one move as before → after: the old value struck, the new one plain */
function MoveRow({ m }: { m: Move }) {
  const before = m.kind === 'added' ? 'Not on the plan' : m.from ?? m.t
  const after = m.kind === 'removed' ? 'Off the plan' : m.to ?? ''
  return (
    <li className="pls-move">
      <b>{m.t}</b>
      <span className="pls-ba"><s>{before}</s><Icon name="arrow" size={13} /><span>{after}</span></span>
    </li>
  )
}
const REASONS = ['It doesn’t fit my week', 'I know this one already', 'The order is wrong']
/** a live card and a sample card are different components, so a switch between them (the plan loading, or a reload
 * losing /plan-log) remounts instead of changing one component's hook count */
function VersionDetail({ x }: { x: Version }) {
  return isLive(x) ? <LiveVersionDetail x={x} /> : <SampleVersionDetail x={x} />
}
function SampleVersionDetail({ x }: { x: Version }) {
  useTrack(plan)
  const [open, setOpen] = useState(false)
  const back = plan.putBack.includes(x.v)
  const obj = plan.objected[x.v]
  const who = WHO[x.by]
  // sample versions only (no live plan-log): local, never posted
  const putBackVersion = () => { plan.putBack = [...plan.putBack, x.v]; toast(`Put back as it was before v${x.v}`, { action: { label: 'Undo', onAction: () => (plan.putBack = plan.putBack.filter((n) => n !== x.v)) } }) }
  const object = (r: string) => { plan.objected[x.v] = r.toLowerCase(); setOpen(false); toast('Plux reads this before its next change', { action: { label: 'Undo', onAction: () => { delete plan.objected[x.v] } } }) }
  return (
    <>
      <span className="pls-who"><Icon name={who.icon} size={14} />{x.tier === 'proposed' ? `${who.word} proposes, ${x.when.toLowerCase()}` : `${who.word}, ${x.when}`}<span className="pls-faint"> · v{x.v}</span></span>
      <p className="pls-big">{x.why}</p>
      <Cite>{x.source}</Cite>
      {x.said && <blockquote className="pls-said"><Icon name="quotes" size={15} />{x.said.replace(/[“”]/g, '')}</blockquote>}
      {x.moved.length > 0 && <ul className="pls-moves">{x.moved.map((m) => <MoveRow key={m.t + m.kind} m={m} />)}</ul>}
      {x.slipped.length > 0 && <p className="pls-line"><Icon name="clock" size={15} />{x.slipped.join('. ')}.</p>}
      {x.moved.length === 0 && x.slipped.length === 0 && <p className="pls-faint">Nothing moved. It set where the plan starts.</p>}
      {x.tier === 'proposed' ? (
        <div className="pls-row">
          <button type="button" className="pill small accent" onClick={() => { plan.proposal = 'accepted'; toast('Timed sets are on Thursdays', { action: { label: 'Undo', onAction: () => (plan.proposal = 'proposed') } }) }}>Accept</button>
          <button type="button" className="pill small ghosted" onClick={() => { plan.proposal = 'declined'; toast('Left as it was', { action: { label: 'Undo', onAction: () => (plan.proposal = 'proposed') } }) }}>Not now</button>
        </div>
      ) : x.by !== 'You' && x.v > 1 && (
        back ? <p className="pls-line"><Icon name="undo" size={15} />Put back as it was before v{x.v}. <Link onClick={() => (plan.putBack = plan.putBack.filter((n) => n !== x.v))}>Undo</Link></p>
        : obj ? <p className="pls-line"><Icon name="quotes" size={15} />You objected: {obj}. <Link onClick={() => { delete plan.objected[x.v] }}>Undo</Link></p>
        : (
          <div className="pls-row">
            <button type="button" className="pill small ghosted" onClick={putBackVersion}>Put it back</button>
            <Popover open={open} onOpenChange={setOpen}>
              <PopoverTrigger className="pill small ghosted">Object</PopoverTrigger>
              <PopoverContent className="ui-pop pls-pop" side="bottom" align="start" sideOffset={8}>
                <span className="pls-faint">What’s wrong with it?</span>
                {REASONS.map((r) => <button key={r} type="button" className="pls-pop-i" onClick={() => object(r)}>{r}</button>)}
              </PopoverContent>
            </Popover>
          </div>
        )
      )}
    </>
  )
}

/** A version from the live plan-log (C30): put back and object POST (C32, C33) only where the entry allows it, and the
 * card changes only after a 2xx, from the reloaded log. No local Undo: undoing is another server write. */
function LiveVersionDetail({ x }: { x: LiveVersion }) {
  useTrack(plan)
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const who = WHO[x.by] ?? WHO.Plux
  const entry = liveEntry(plan.live?.log, x.v)
  const pending = plan.pending[x.v]
  const run = async (kind: 'putBack' | 'object', note?: string) => {
    setBusy(true); setErr(null); setOpen(false)
    const r = await writeLog(kind, x.v, note)
    setBusy(false)
    if (r.ok) toast(kind === 'putBack' ? `Put back as it was before v${x.v}` : 'Plux reads this before its next change')
    else if (r.status !== 'proposed') setErr(r.error)
  }
  const decide = async (yes: boolean) => {
    setBusy(true); setErr(null)
    const r = await decidePutBack(x.v, yes)
    setBusy(false)
    if (r.ok) toast(yes ? `Put back as it was before v${x.v}` : 'Kept as it is')
    else setErr(r.error)
  }
  return (
    <>
      <span className="pls-who"><Icon name={who.icon} size={14} />{x.source}{x.when ? `, ${x.when}` : ''}<span className="pls-faint"> · v{x.v}</span></span>
      <p className="pls-big">{x.why}</p>
      {x.note && x.note !== x.why && <p className="pls-note">{x.note}</p>}
      {x.slipped.length > 0 && <p className="pls-line"><Icon name="clock" size={15} />{x.slipped.join('. ')}.</p>}
      {x.objection && <p className="pls-line"><Icon name="quotes" size={15} />You objected: {x.objection}</p>}
      {x.status === 'put_back' ? <p className="pls-line"><Icon name="undo" size={15} />Put back{entry?.reverted_by ? ` in v${entry.reverted_by}` : ''}.</p>
        : pending != null ? (
          <>
            <p className="pls-line"><Icon name="clock" size={15} />Waiting for your yes: putting this back changes more than this one step.</p>
            <div className="pls-row">
              <button type="button" className="pill small accent" disabled={busy} onClick={() => void decide(true)}>Yes, put it back</button>
              <button type="button" className="pill small ghosted" disabled={busy} onClick={() => void decide(false)}>Keep it</button>
            </div>
          </>
        ) : (x.canPutBack || canObject(entry)) ? (
          <div className="pls-row">
            {x.canPutBack && <button type="button" className="pill small ghosted" disabled={busy} onClick={() => void run('putBack')}>Put it back</button>}
            {canObject(entry) && (
              <Popover open={open} onOpenChange={setOpen}>
                <PopoverTrigger className="pill small ghosted" disabled={busy}>Object</PopoverTrigger>
                <PopoverContent className="ui-pop pls-pop" side="bottom" align="start" sideOffset={8}>
                  <span className="pls-faint">What’s wrong with it?</span>
                  {REASONS.map((r) => <button key={r} type="button" className="pls-pop-i" onClick={() => void run('object', r)}>{r}</button>)}
                </PopoverContent>
              </Popover>
            )}
          </div>
        ) : !x.objection && x.whyNot && <p className="pls-faint">{x.whyNot}</p>}
      {err && <p className="pls-line" role="alert"><Icon name="alert" size={15} />{err}</p>}
    </>
  )
}

/* ── the CPI runway ── */
function RunwaySheet() {
  useTrack(plan)
  const r = runwayOf()
  const [draft, setDraft] = useState('')
  const [saving, setSaving] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  if (!r) return (
    <div className="pls-empty">
      <Icon name="calculator" size={22} />
      <p className="pls-lead">Your CGPA isn’t on your record yet.</p>
      <p className="pls-note">The runway needs it. Type it in and the plan works out the rest.</p>
      <form className="pls-row" onSubmit={(e) => { e.preventDefault(); const n = Number(draft); if (n > 0 && n <= 10 && !saving) { setSaving(true); setErr(null); void setCgpa(n).then((r) => { setSaving(false); if (r.ok) toast(`CGPA ${n} saved`); else setErr(r.error) }) } }}>
        <input className="ui-input pls-num" inputMode="decimal" placeholder="7.73" aria-label="Your CGPA" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <button type="submit" className="pill small accent" disabled={saving}>Save</button>
      </form>
      {err && <p className="pls-line" role="alert"><Icon name="alert" size={15} />{err}</p>}
    </div>
  )
  return (
    <>
      <p className="pls-big">{r.already ? `You’re at ${plan.cgpa}, already past ${plan.target}.` : r.need == null ? `${plan.target} is out of reach with the credits left.` : <>An SPI of <span key={`${plan.target}`} className="lu-num">{r.need}</span> each term gets you to {plan.target}.</>}</p>
      <RailX label="Target CPI" pitch={112} value={String(plan.target)} onChange={(v) => (plan.target = Number(v))} items={['7.5', '8', '8.5'].map((t) => ({ v: t, t: `Aim for ${t}` }))} />
      <ul className="pls-list">
        {r.terms.map((t) => (
          <li key={t.n} className="pls-row between">
            <span><b>{t.n}</b><span className="pls-faint"> · {t.credits} credits</span></span>
            <span className="pls-need">{t.need == null ? 'Out of reach' : <>SPI <span key={`${t.need}`} className="lu-num">{t.need}</span></>}</span>
          </li>
        ))}
      </ul>
      {/* GAP: the degree's total credits aren't on any route; the record gives credits done */}
      <p className="pls-faint">CPI {plan.cgpa} now, {plan.live?.record?.done || RECORD.done}{plan.live?.record?.done ? '' : ` of ${RECORD.total}`} credits done.</p>
      <Cite>{plan.live?.record?.done ? 'Your record' : RECORD.source}</Cite>
      <section className="pls-sec">
        <span className="ui-status" data-state="idle">{RULE.t}: {RULE.value}, not checked yet</span>
        <Cite held>{RULE.source}</Cite>
      </section>
    </>
  )
}

/* ── every term ── */
function TermsSheet({ term }: { term?: string }) {
  return (
    <ol className="pls-list">
      {terms().map((t) => (
        <li key={t.n} className={cx('pls-term', t.n === term && 'on')} ref={(el) => { if (el && t.n === term) el.scrollIntoView({ block: 'center' }) }}>
          <div className="pls-row between">
            <b className="pls-term-n">{t.n}</b>
            <span className={cx('ui-status')} data-state={t.state === 'done' ? 'done' : t.state === 'now' ? 'needs' : 'idle'}>{t.state === 'done' ? `SPI ${t.spi}` : t.state === 'now' ? 'You’re here' : 'Provisional'}<span className="pls-faint"> · {t.credits} credits</span></span>
          </div>
          <ul className="pls-courses">
            {t.courses.map((c) => <li key={c.code}><span className="pls-code">{c.code}</span>{c.t}{c.kind !== 'Compulsory' && <span className="pls-faint"> · {c.kind === 'Slot' ? 'a slot to pick' : 'elective'}</span>}</li>)}
          </ul>
          {t.cards.length > 0 && <div className="pls-chips">{t.cards.map((id) => <CardChip key={id} id={id} />)}</div>}
        </li>
      ))}
    </ol>
  )
}

/* ── electives ── */
function ElectivesSheet() {
  useTrack(plan)
  return (
    <>
      <p className="pls-note">Sem 6 has one department elective slot. Here’s what each would do for your plan.</p>
      <div className="pls-list" role="radiogroup" aria-label="Department elective">
        {ELECTIVES.map((e) => {
          const on = plan.electivePick === e.code
          return (
            <button key={e.code} type="button" role="radio" aria-checked={on} className={cx('pls-pick', on && 'on')} onClick={() => { const prev = plan.electivePick; plan.electivePick = on ? null : e.code; if (!on) toast(`${e.t} is your Sem 6 pick`, { action: { label: 'Undo', onAction: () => (plan.electivePick = prev) } }) }}>
              <span className="pls-radio" aria-hidden="true" />
              <span className="pls-col"><b>{e.t} <span className="pls-code">{e.code}</span></b><span className="pls-faint">{e.line}</span></span>
              {e.fits && <span className="ui-dot green pls-push">Fits your goal</span>}
            </button>
          )
        })}
      </div>
      <p className="pls-faint">Picking here only plans it. You still register on the portal.</p>
    </>
  )
}

/* ── registration ── */
function RegistrationSheet() {
  return (
    <>
      <p className="pls-big">{REGISTRATION.line} opens {REGISTRATION.opens}.</p>
      <span className="ui-status" data-state="done">{REGISTRATION.eligible}</span>
      <section className="pls-sec"><span className="pls-label">A step outside Plux</span><p className="pls-note">{REGISTRATION.outside}</p></section>
      <section className="pls-sec">
        <span className="ui-status" data-state="idle">{RULE.t}: {RULE.value}, not checked yet</span>
        <Cite held>{RULE.source}</Cite>
      </section>
    </>
  )
}

/* ── other goals, mapped: six stages down a line; a stage not mapped yet is dotted ── */
function DeepSheet({ start }: { start?: string }) {
  const [id, setId] = useState(start ?? DEEP[0]!.id)
  const g = DEEP.find((d) => d.id === id) ?? DEEP[0]!
  return (
    <>
      <RailX label="Which goal" pitch={208} value={g.id} onChange={setId} items={DEEP.map((d) => ({ v: d.id, t: d.t }))} />
      <div key={g.id} className="pls-rise pls-col gap">
        <p className="pls-big">{g.aim}</p>
        <p className="pls-faint">Starts you at {g.level.toLowerCase()} · ends with {g.mock.charAt(0).toLowerCase() + g.mock.slice(1)}</p>
        <ol className="pls-stages lu-deal">
          {g.stages.map((s, n) => (
            <li key={s.t} className={cx(!s.ready && 'off')}>
              <span className="pls-stage-n">{n + 1}</span>
              <span className="pls-col"><b>{s.t}</b><span className="pls-faint">{s.how}</span></span>
            </li>
          ))}
        </ol>
        {g.partial && <p className="pls-line"><Icon name="map" size={15} />{g.partial}</p>}
      </div>
    </>
  )
}

/* ── what you added back ── */
function AddedSheet() {
  useTrack(plan)
  const items = SKIPS.filter((s) => plan.added.includes(s.id))
  if (!items.length) return <div className="pls-empty"><Icon name="plus" size={22} /><p className="pls-lead">Nothing added back yet.</p><p className="pls-note">Topics left out on purpose sit at the trail’s end. Add one and it lands here.</p></div>
  return (
    <ul className="pls-list">
      {items.map((s) => (
        <li key={s.id} className="pls-row between">
          <span className="pls-col"><b>{s.t}</b><span className="pls-faint">Thursday, {s.mins} min</span></span>
          <button type="button" className="pill small ghosted" onClick={() => act.undoAddBack(s.id)}>Take it off</button>
        </li>
      ))}
    </ul>
  )
}

/* ── the sheet for whatever's open ── */
const META: Record<Exclude<K, 'row'>, { icon: string; tint: string; wide?: boolean }> = {
  card: { icon: 'card-pair', tint: 'var(--brand-amber)' },
  course: { icon: 'book', tint: 'var(--c-pis)' },
  day: { icon: 'calendar', tint: 'var(--c-blue)' },
  goals: { icon: 'flag', tint: 'var(--c-lav)', wide: true },
  probe: { icon: 'bulb', tint: 'var(--c-lav)' },
  exams: { icon: 'checked-doc', tint: 'var(--c-lav)', wide: true },
  cards: { icon: 'card-pair', tint: 'var(--c-pis)', wide: true },
  history: { icon: 'cycle', tint: 'var(--soft)', wide: true },
  runway: { icon: 'graph', tint: 'var(--c-pis)' },
  terms: { icon: 'list', tint: 'var(--soft)' },
  electives: { icon: 'node-tree', tint: 'var(--c-pis)' },
  registration: { icon: 'ticket', tint: 'var(--soft)' },
  deep: { icon: 'map', tint: 'var(--c-lav)', wide: true },
  added: { icon: 'plus', tint: 'var(--brand-amber)' },
}

function titleOf(s: NonNullable<Sheet>): string {
  switch (s.k) {
    case 'card': return stop(s.id)?.t ?? 'Card'
    case 'course': { if (s.code === COURSE_ADDED.code) return `${COURSE_ADDED.code} ${COURSE_ADDED.t}`; const c = courseBy(s.code); return c ? `${c.code} ${c.t}` : 'Course' }
    case 'day': { const d = days()[s.i]; return d ? `${d.d}, ${d.date}` : 'Day' }
    case 'goals': return 'Your goals, side by side'
    case 'probe': return 'Probe sprint: Product or founder'
    case 'exams': return 'Exams'
    case 'cards': return 'Every card'
    case 'history': return 'How your plan has changed'
    case 'runway': return 'CPI runway'
    case 'terms': return 'Every semester'
    case 'electives': return 'Sem 6 elective'
    case 'registration': return 'Registration'
    case 'deep': return 'Other goals, mapped'
    case 'added': return 'Added back'
    case 'row': return ''
  }
}

function body(s: NonNullable<Sheet>) {
  switch (s.k) {
    case 'card': return <CardSheet id={s.id} />
    case 'course': return <CourseSheet code={s.code} />
    case 'day': return <DaySheet i={s.i} />
    case 'goals': return <GoalsSheet />
    case 'probe': return <ProbeSheet />
    case 'exams': return <ExamsSheet start={s.paper} />
    case 'cards': return <CardsSheet />
    case 'history': return <HistorySheet focus={s.v} />
    case 'runway': return <RunwaySheet />
    case 'terms': return <TermsSheet term={s.term} />
    case 'electives': return <ElectivesSheet />
    case 'registration': return <RegistrationSheet />
    case 'deep': return <DeepSheet start={s.id} />
    case 'added': return <AddedSheet />
    case 'row': return null
  }
}

function Foot({ s }: { s: NonNullable<Sheet> }) {
  useTrack(plan, ui)
  if (s.k === 'card') return cardFoot(s.id)
  if (s.k === 'exams') {
    /* one action, and only when the papers can carry a mock */
    const p = PAPERS.find((x) => x.id === ui.paper)
    return p?.eligible === false ? null : <button type="button" className="pill accent" onClick={() => toast('A timed mock of this paper', { description: 'On the Board' })}>Mock this paper</button>
  }
  if (s.k === 'course' && !courseBy(s.code)?.syllabus && s.code !== COURSE_ADDED.code) return <button type="button" className="pill accent" onClick={() => toast('Add the topics', { description: 'From the syllabus or your notes' })}>Add the topics</button>
  return null
}
const hasFoot = (s: NonNullable<Sheet>) => s.k === 'card' ? !!cardFoot(s.id) : s.k === 'exams' ? PAPERS.find((x) => x.id === ui.paper)?.eligible !== false : (s.k === 'course' && !courseBy(s.code)?.syllabus && s.code !== COURSE_ADDED.code)

export default function Sheets() {
  useTrack(plan, ui)
  /* the last sheet stays mounted while it slides away */
  const last = useRef<NonNullable<Sheet> | null>(null)
  const open = !!plan.sheet && plan.sheet.k !== 'row'
  if (open) last.current = plan.sheet
  const s = last.current
  if (!s || s.k === 'row') return null
  const m = META[s.k]
  const key = JSON.stringify(s)
  return (
    <SideSheet key={s.k} open={open} onOpenChange={(o) => !o && act.close()} title={titleOf(s)} icon={m.icon} tint={m.tint} wide={m.wide} foot={hasFoot(s) ? <Foot s={s} /> : undefined}>
      <div key={key} className="pls-body">{body(s)}</div>
    </SideSheet>
  )
}
