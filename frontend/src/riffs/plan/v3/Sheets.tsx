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
import type { FormEvent } from 'react'
import { proxy } from 'valtio/vanilla'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { SideSheet } from '@/base/Sheet'
import { EmptyState } from '@/base/motion/EmptyState'
import { findSkill } from '@/base/journey'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import SaveToNotebook from '@/base/SaveToNotebook'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { goPlace } from '@/base/placeNav'
import { boardPlace } from '@/live/href'
import {
  BLOCKED, COURSE_ADDED, COURSE_TINT, COURSES, DEEP, ELECTIVES, EXAMS, FACE, GOALS, INTEREST_STEP, NOT_PUBLISHED, PAPERS,
  PROBE, PROOF_WORD, RECORD, REGISTRATION, RULE, SHARED, SKIPS, STALE, STOPS, SWITCH_COST, TERMS, holdsUp, stop,
  type By, type Move, type ProofState, type Version,
} from './data'
import { act, days, fmtMin, plan, runwayOf, versions, type Sheet, sampleOnly, SAMPLE_WHY } from './state'
import { addExam, approvePlanProposal, declinePlanProposal, deleteExam, objectTo, putBack as putBackLive, reloadPlan, saveCgpa, switchGoal } from './api'
import { liveSetDeck, liveTerms, type DeckFace, type LiveVersion } from './live'
import { ApiError } from '@/api/client'
import { Face, LiveCard, TrailCard } from './parts'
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
      <span className="pls-chip-face" aria-hidden="true"><Face id={id} proof={FACE[s.state]} w={34} /></span>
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
        <span className="pls-card-face"><Face id={id} proof={FACE[s.state]} w={128} still={false} /></span>
        <div className="pls-card-t">
          <Proof s={s.state} />
          <p className="pls-lead">{s.ev}</p>
          <p className="pls-note">{s.why}</p>
          <p className="pls-faint">{course ? `${course.code} ${course.t}` : 'Outside your courses'} · counts for {counts.join(' and ')}</p>
          <SaveToNotebook sample item={{ source: `plan-card-${id}`, skill: s.t, kind: 'text', author: 'verbatim', text: `${s.t}: ${s.ev}. ${s.why}`, from: `Plan · the ${s.t} card` }} />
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
  if (s.headStart) return <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill ghosted" onClick={() => toast('Arrays is back on the trail', { description: 'A 5-minute review, Sunday', action: { label: 'Undo', onAction: () => toast('Arrays is off the trail again') } })}>Put it back on the trail</button>
  if (s.noCheck) return null
  return <>
    <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill accent" onClick={() => void goPlace(boardPlace(id))}>Practise</button>
    {s.state !== 'not_started' && <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill ghosted" onClick={() => toast(`A 3-question check on ${s.t}`, { description: '2 min' })}>Check it · 2 min</button>}
  </>
}

/* ── a course ── */
/** a live course from /plan/semester, by code */
const liveCourse = (code: string) => {
  for (const s of plan.live?.semester.semesters ?? []) { const c = s.courses?.find((x) => x.code === code); if (c) return { ...c, semester: s.semester } }
  return null
}
/** A live course: its topics in syllabus order with their proof state from /model; no syllabus in the graph yet says so. */
function LiveCourseSheet({ code }: { code: string }) {
  const c = liveCourse(code)!
  const by = new Map((plan.live?.model.topics ?? []).map((t) => [(t.name ?? t.topic).toLowerCase(), t]))
  const feeds = (c.feeds ?? []).map((n) => ({ n, s: (by.get(n.toLowerCase())?.state ?? 'not_started') as ProofState }))
  const proven = feeds.filter((f) => f.s === 'proven').length
  const meta = <span className="pls-faint">Sem {c.semester}{c.credits ? ` · ${c.credits} credits` : ''}{c.type ? ` · ${c.type.toLowerCase()}` : ''}</span>
  if (!feeds.length) return (
    <>
      {meta}
      <EmptyState scene="list" title="Syllabus not in yet">
        Its topics aren’t in the course graph yet, so the plan can’t place this course on your trail.
      </EmptyState>
    </>
  )
  return (
    <>
      {meta}
      <section className="pls-sec">
        <H aside={`${proven} of ${feeds.length} proven`}>Topics, in syllabus order</H>
        <ul className="pls-asked two">
          {feeds.map((f) => <li key={f.n}><b className="pls-asked-t">{f.n}</b><Proof s={f.s} /></li>)}
        </ul>
      </section>
    </>
  )
}

function CourseSheet({ code }: { code: string }) {
  useTrack(plan)
  if (liveCourse(code)) return <LiveCourseSheet code={code} />
  if (code === COURSE_ADDED.code) return (
    <>
      <p className="pls-lead">Added by {COURSE_ADDED.by.toLowerCase()}, {COURSE_ADDED.when.toLowerCase()}.</p>
      <p className="pls-note">It isn’t mapped to cards yet, so the plan can’t place its topics. {COURSE_ADDED.moved[0]}</p>
      <Cite held>Course map, not mapped yet</Cite>
    </>
  )
  const c = COURSES.find((x) => x.code === code)
  if (!c) return null
  const meta = <span className="pls-faint">{c.cr} credits · {c.kind.toLowerCase()}</span>
  if (!c.syllabus) return (
    <>
      {meta}
      <EmptyState scene="list" title="No syllabus yet">
        Without its topics, the plan can’t place this course on your trail.
      </EmptyState>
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
  const move = () => { plan.clashMoved = true; toast('Search trees moved to Sun, 11 am', { action: { label: 'Undo', onAction: () => (plan.clashMoved = false) } }) }
  return (
    <>
      <div className="pls-row wrap">
        {d.label && <span className={cx('pl-tag', d.label.kind === 'exam' ? 'exam' : 'event')}>{d.label.word}</span>}
        {d.busy && <span className="pls-line tight"><Icon name="lock" size={13} />{d.busy}</span>}
        {d.kept && <span className="pls-line tight"><Icon name="lock" size={13} />Kept free for {d.kept.label.toLowerCase()}{d.kept.free ? `, ${fmtMin(d.kept.free)} of study` : ''}</span>}
        <span className="pls-faint pls-push">{total ? `${fmtMin(total)} planned` : 'Nothing planned'}</span>
      </div>
      {d.sessions.length ? (
        <ol className="pls-day">
          {d.sessions.map((s) => (
            <li key={s.id}>
              <span className="pls-at">{s.at}</span>
              <button type="button" className="pls-sess" onClick={() => s.card && act.open({ k: 'card', id: s.card })} disabled={!s.card}>
                <i style={{ background: COURSE_TINT[s.course] }} aria-hidden="true" />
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
/** the cards each goal stands on (fixture): its hand, fanned in the goal's card */
const GOAL_CARDS: Record<string, string[]> = {
  sde: ['arrays', 'recursion', 'bst', 'graphs', 'sql', 'timed', 'mock'],
  pm: ['git', 'project', 'arrays', 'sql'],
  ai: ['recursion', 'graphs', 'sched', 'arrays'],
}
function GoalHand({ id }: { id: string }) {
  const ids = (GOAL_CARDS[id] ?? []).filter((x) => stop(x))
  const n = Math.min(5, ids.length)
  return (
    <div className="pls-hand">
      {ids.slice(0, 5).map((x, k) => <TrailCard key={x} id={x} w={64} label={false} className="pls-hand-card" style={{ '--k': k, '--n': n } as CSSProperties} />)}
      {ids.length > 5 && <span className="pls-hand-more">+{ids.length - 5}</span>}
    </div>
  )
}

/** Goals from the server: the student's own first, then the rest of the catalogue. Evidence only (proven cards); interest and switch costs have no source yet. */
function LiveGoalsSheet() {
  useTrack(plan)
  const goals = plan.live!.goals.goals!
  const lead = goals.find((g) => g.lead)
  const own = goals.filter((g) => g.own)
  const rest = goals.filter((g) => !g.own && g.mapped)
  const to = goals.find((g) => g.id === plan.switching)
  const [busy, setBusy] = useState(false)
  const make = () => {
    if (!to) return
    setBusy(true)
    switchGoal(to.id)
      .then((r) => { if (r.changed !== true) throw new Error('not changed'); toast(`${to.name} is your lead`, { description: 'Your plan was rebuilt around it' }); plan.switching = null; return reloadPlan() })
      .catch((e) => toast(e instanceof ApiError && e.status !== 500 ? `${to.name} can’t be planned right now` : 'Your goal was not changed.'))
      .finally(() => setBusy(false))
  }
  const card = (g: (typeof goals)[number]) => (
    <article key={g.id} className={cx('pls-goal', g.lead && 'is-lead', plan.switching === g.id && 'is-picked')}>
      <header className="pls-goal-h"><b>{g.name}</b><span className="pls-faint">{g.lead ? <span className="pls-role"><Icon name="flag" size={13} />Your lead</span> : g.own ? 'Exploring' : 'In the catalogue'}</span></header>
      <div className="pls-goal-part">
        <span className="pls-label">Evidence</span>
        {g.of === 0 && g.plan_mode === 'outside'
          ? <p className="pls-faint">Planned as outside steps (projects and practice beyond your courses), not cards.</p>
          : <PillMeter n={g.proven} of={Math.max(g.of, 1)} label={`${g.proven} of the ${g.of} topics this goal needs are proven`}>{g.proven}/{g.of} goal topics proven</PillMeter>}
        {(g.outside_of ?? 0) > 0 && <p className="pls-faint">{g.outside_of} of these sit outside your courses, {g.outside_proven ?? 0} proven.</p>}
        {!g.mapped && <p className="pls-faint">The knowledge graph has no topics for it yet.</p>}
      </div>
      <footer className="pls-goal-f">
        {g.lead ? <span className="pls-line tight"><Icon name="check" size={14} />{g.ready}% ready</span>
          : <button type="button" className={cx('pill small', plan.switching === g.id ? 'picked' : 'ghosted')} aria-expanded={plan.switching === g.id} onClick={() => (plan.switching = plan.switching === g.id ? null : g.id)}>Make it my lead</button>}
      </footer>
    </article>
  )
  return (
    <>
      <div className="pls-goals">{own.map(card)}</div>
      {to && (
        <section key={to.id} className="pls-sec pls-rise" aria-label="What the switch would change">
          <H aside={lead ? `from ${lead.name}` : undefined}>Making {to.name} your lead</H>
          <p className="pls-note">Your plan is rebuilt around it, and the change goes in History.</p>
          <div className="pls-row">
            <button type="button" className="pill small accent" disabled={busy} onClick={make}>Yes, make it my lead</button>
            <button type="button" className="pill small ghosted" onClick={() => (plan.switching = null)}>{lead ? `Keep ${lead.name}` : 'Not now'}</button>
          </div>
        </section>
      )}
      {rest.length > 0 && <section className="pls-sec"><H>Other goals in the catalogue</H><div className="pls-goals">{rest.map(card)}</div></section>}
    </>
  )
}

/** Exams from the calendar: the student's own dated exams, add one for a course this term, remove one. */
function LiveExamsSheet() {
  useTrack(plan)
  const exams = plan.live!.exams.list
  const courses = (plan.live!.semester.semesters ?? []).find((x) => x.current)?.courses ?? []
  const [course, setCourse] = useState('')
  const [date, setDate] = useState('')
  const save = (ev: FormEvent) => {
    ev.preventDefault()
    if (!course || !date) return
    addExam(course, date).then(() => { setDate(''); toast(`${course}: ${date}`); return reloadPlan() }).catch(() => toast('Couldn’t save that date. Try again.'))
  }
  const t0 = new Date(`${plan.live!.exams.today ?? new Date().toISOString().slice(0, 10)}T12:00:00`).getTime()
  const left = (iso: string) => Math.round((new Date(`${iso}T12:00:00`).getTime() - t0) / 86400000)
  return (
    <>
      <section className="pls-sec">
        <H>Your exam dates</H>
        {exams.length === 0 ? <p className="pls-faint">No exam has a date yet, so there’s no countdown.</p> : (
          <ul className="pls-asked">
            {exams.map((e) => (
              <li key={e.id}>
                <b className="pls-asked-t">{e.course_id}</b>
                <span className="pls-faint">{e.exam_date}{left(e.exam_date) >= 0 ? ` · in ${left(e.exam_date)} days` : ' · done'}</span>
                <button type="button" className="pls-link" onClick={() => deleteExam(e.id).then(() => reloadPlan()).catch(() => toast('Couldn’t remove it. Try again.'))}>Remove</button>
              </li>
            ))}
          </ul>
        )}
      </section>
      <form className="pls-row wrap" onSubmit={save}>
        <label className="pls-faint">Course
          <select value={course} onChange={(e) => setCourse(e.target.value)} aria-label="Course">
            <option value="">Pick one</option>
            {courses.map((c) => <option key={c.code} value={c.code}>{c.code} {c.name}</option>)}
          </select>
        </label>
        <label className="pls-faint">Date <input type="date" value={date} onChange={(e) => setDate(e.target.value)} aria-label="Exam date" /></label>
        <button type="submit" className="pill small accent" disabled={!course || !date}>Add the date</button>
      </form>
      <p className="pls-faint">Only dates you add count here. Until the institute publishes one, there is no countdown.</p>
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
              <GoalHand id={g.id} />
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
                  : role === 'paused' ? <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill small ghosted" onClick={() => toast(`${g.t} is back to exploring`, { description: 'It pushes nothing on your plan yet', action: { label: 'Undo', onAction: () => toast(`${g.t} is paused again`) } })}>Resume</button>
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
/** the student's own cards: every topic the model holds, those for their goal first */
/** the words under a face: its topics, and how many of them are proven */
function faceSub(c: DeckFace) {
  const topics = `${c.n} ${c.n === 1 ? 'topic' : 'topics'}`
  if (c.proven) return `${c.proven} of ${topics} proven`
  return `${c.state === 'you_said_so' ? 'You said so' : PROOF_WORD[c.state]} · ${topics}`
}
function LiveCardsSheet() {
  const [f, setF] = useState<Filter>('all')
  const lv = plan.live!
  const set = liveSetDeck(lv.model.topics, lv.semester.semesters?.flatMap((s) => s.courses ?? []))
  const deck = set.faces
  const n = (x: Filter) => deck.filter((c) => inFilter(c.state, x)).length
  const groups = [
    { k: 'goal', t: 'For your goal', ids: deck.filter((c) => c.group === 'goal' && inFilter(c.state, f)) },
    { k: 'outside', t: 'Outside your courses', ids: deck.filter((c) => c.group === 'outside' && inFilter(c.state, f)) },
    { k: 'other', t: 'Your other skill cards', ids: deck.filter((c) => c.group === 'other' && inFilter(c.state, f)) },
    { k: 'course', t: 'Course topics with no card yet', ids: deck.filter((c) => c.group === 'course' && inFilter(c.state, f)) },
  ].filter((g) => g.ids.length)
  return (
    <>
      <div className="pls-row between">
        <RailX label="Show cards" pitch={124} value={f} onChange={setF} items={[
          { v: 'all', t: 'All', n: n('all') }, { v: 'proven', t: 'Proven', n: n('proven') }, { v: 'practising', t: 'In progress', n: n('practising') },
          { v: 'review_due', t: 'Shaky', n: n('review_due') }, { v: 'not_started', t: 'Not started', n: n('not_started') },
        ]} />
      </div>
      <p className="pls-faint">{set.proven} of {set.cards} cards proven{set.loose ? `, and ${set.loose} course topics that feed no card yet` : ''}. A card is proven by a check, never by saying so.</p>
      {groups.length ? groups.map((g) => (
        <section key={g.k} className="pls-sec">
          <H aside={g.k === 'course' ? `${g.ids.length} ${g.ids.length === 1 ? 'course' : 'courses'}` : `${g.ids.length} ${g.ids.length === 1 ? 'card' : 'cards'}`}>{g.t}</H>
          <div key={f} className="pls-deck lu-deal">{g.ids.map((c) => <LiveCard key={c.id} c={c} w={96} sub={faceSub(c)} detail={c.detail} />)}</div>
        </section>
      )) : <p className="pls-note">None right now.</p>}
    </>
  )
}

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
      <p className="pls-note" role="note"><b>Preview.</b> These faces are a sample deck, not your own cards.
        {plan.live?.model.live && plan.live.model.topics?.length ? <> From your record: {plan.live.model.topics.filter((c) => c.state === 'proven').length} of {plan.live.model.topics.length} topics proven.</> : null}</p>
      {groups.length ? groups.map((g) => (
        <section key={g.k} className="pls-sec">
          <H aside={`${g.ids.length} ${g.ids.length === 1 ? 'card' : 'cards'}`}>{g.t}{g.sub && <span className="pls-h-sub"> {g.sub}</span>}</H>
          <div key={f} className="pls-deck lu-deal">{g.ids.map((id) => <TrailCard key={id} id={id} w={96} />)}</div>
        </section>
      )) : <EmptyState scene="search" size="inline" action={<button type="button" className="pill small ghosted" onClick={() => setF('all')}>Show all</button>}>No cards in this group right now.</EmptyState>}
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
  const nodes: Node[] = []
  const on = !!plan.live?.log.live
  /* live: only the plan's own log, newest first. The sample's stale proposal, refused change and added course are fixtures. */
  if (!on && plan.scenario === 'course') nodes.push({ k: 'added' })
  all.forEach((x, i) => {
    nodes.push({ k: 'v', x })
    /* the stale proposal and the refused change sit beside today's proposal, where they happened */
    if (!on && (x.tier === 'proposed' || (i === 0 && !all.some((y) => y.tier === 'proposed')))) nodes.push({ k: 'stale' }, { k: 'blocked' })
  })
  const first = focus != null ? `v${focus}` : nodes.length ? nodeId(nodes.find((n) => n.k === 'v' && n.x.tier === 'proposed') ?? nodes[0]!) : ''
  const [sel, setSel] = useState(first)
  const cur = nodes.find((n) => nodeId(n) === sel) ?? nodes[0]
  if (!cur) return <p className="pls-faint">Nothing has changed yet. Your plan is as it started.</p>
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
                    <b className={cx(plan.putBack.includes(n.x.v) && 'pls-struck')}>{n.x.why}</b>
                    <span className="pls-faint">{n.x.when} · {WHO[n.x.by].word}{proposed ? ', asks you' : ''}</span>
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
            <div className="pls-row"><button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill small accent" onClick={() => toast('Recursion: 5 minutes a day until Monday', { action: { label: 'Undo', onAction: () => toast('Back as it was') } })}>Use that plan</button></div>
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

/** A first plan's courses, by term (/plan/semester): what the plan was built with, not moves from an earlier plan. */
function FirstPlan({ added }: { added: { id?: string; name: string }[] }) {
  const sems = plan.live?.semester.semesters ?? []
  const left = new Map(added.map((c) => [c.id ?? c.name, c.name]))
  const terms: { label: string; names: string[] }[] = []
  for (const s of sems) {
    const names = (s.courses ?? []).filter((c) => left.has(c.code)).map((c) => { const n = left.get(c.code)!; left.delete(c.code); return n })
    if (names.length) terms.push({ label: `Sem ${s.semester}`, names })
  }
  if (left.size) terms.push({ label: terms.length ? 'Other' : 'Courses', names: [...left.values()] })
  if (!terms.length) return null
  return (
    <section className="pls-sec">
      <H aside={`${added.length} ${added.length === 1 ? 'course' : 'courses'}`}>Your first plan holds</H>
      <ul className="pls-first">
        {terms.map((t) => <li key={t.label}><b>{t.label}</b><span>{t.names.join(', ')}</span></li>)}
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
function VersionDetail({ x }: { x: Version & Partial<LiveVersion> }) {
  useTrack(plan)
  const [open, setOpen] = useState(false)
  const live0 = !!plan.live?.log.live
  const back = live0 ? !!x.putBack : plan.putBack.includes(x.v)
  const obj = live0 ? x.objection ?? undefined : plan.objected[x.v]
  const who = WHO[x.by]
  const live = !!plan.live?.log.live
  const putBackVersion = () => {
    if (live) {
      const call = putBackLive(plan.live!.log, x.v)
      if (!call) return toast('This change can’t be put back.')
      /* a put-back is a proposal: it applies at once only when nothing surprising moves, else it waits for approval here */
      call.then(async (r) => {
        await reloadPlan()
        const status = (r as { status?: string } | undefined)?.status
        toast(status === 'proposed' ? `Put-back of v${x.v} is waiting for your OK` : `Put back as it was before v${x.v}`)
      }).catch(() => toast('This change can’t be put back.'))
      return
    }
    plan.putBack = [...plan.putBack, x.v]; toast(`Put back as it was before v${x.v}`, { action: { label: 'Undo', onAction: () => (plan.putBack = plan.putBack.filter((n) => n !== x.v)) } })
  }
  const object = (r: string) => {
    if (live) {
      objectTo(plan.live!.log, x.v, r)?.then(() => reloadPlan()).then(() => { setOpen(false); toast('Plux reads this before its next change') }).catch(() => toast('Couldn’t save that. Try again.'))
      return
    }
    plan.objected[x.v] = r.toLowerCase(); setOpen(false); toast('Plux reads this before its next change', { action: { label: 'Undo', onAction: () => { delete plan.objected[x.v] } } }) }
  /* a put-back that needs approval: approve or decline it right here, then read the plan again */
  const waiting = live0 ? plan.live?.proposals?.list?.find((p) => p.kind === 'revert' && p.payload?.version === x.v) : undefined
  const decide = (yes: boolean) => {
    if (!waiting) return
    void (yes ? approvePlanProposal(waiting.id) : declinePlanProposal(waiting.id))
      .then(() => reloadPlan()).then(() => toast(yes ? `Put back as it was before v${x.v}` : 'Left as it was'))
      .catch(() => toast('Couldn’t save that. Try again.'))
  }
  /* live: the plan-log says whether a change can be put back, and why not when it can't; nothing is undone locally */
  const liveFoot = waiting ? (
    <div className="pls-row">
      <p className="pls-line"><Icon name="undo" size={15} />Put back as it was before v{x.v}? {waiting.reason && waiting.reason !== 'put back' ? waiting.reason : 'Approve it to apply, or leave the plan as it is.'}</p>
      <button type="button" className="pill small accent" onClick={() => decide(true)}>Approve</button>
      <button type="button" className="pill small ghosted" onClick={() => decide(false)}>Decline</button>
    </div>
  ) : back ? <p className="pls-line"><Icon name="undo" size={15} />Put back as it was before v{x.v}.</p>
    : obj ? <p className="pls-line"><Icon name="quotes" size={15} />You objected: {obj}.</p>
    : (
      <div className="pls-row">
        {x.canPutBack ? <button type="button" className="pill small ghosted" onClick={putBackVersion}>Put it back</button> : x.whyNot ? <p className="pls-faint">{x.whyNot}</p> : null}
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger className="pill small ghosted">Object</PopoverTrigger>
          <PopoverContent className="ui-pop pls-pop" side="bottom" align="start" sideOffset={8}>
            <span className="pls-faint">What’s wrong with it?</span>
            {REASONS.map((r) => <button key={r} type="button" className="pls-pop-i" onClick={() => object(r)}>{r}</button>)}
          </PopoverContent>
        </Popover>
      </div>
    )
  return (
    <>
      <span className="pls-who"><Icon name={who.icon} size={14} />{x.tier === 'proposed' ? `${who.word} proposes, ${x.when.toLowerCase()}` : `${who.word}, ${x.when.replace(/^(At the start|Earlier)/, (m) => m.toLowerCase())}`}<span className="pls-faint"> · v{x.v}</span></span>
      <p className="pls-big">{x.why}</p>
      <Cite>{x.source}</Cite>
      {x.said && <blockquote className="pls-said"><Icon name="quotes" size={15} />{x.said.replace(/[“”]/g, '')}</blockquote>}
      {x.first && <FirstPlan added={x.first} />}
      {x.moved.length > 0 && <ul className="pls-moves">{x.moved.map((m) => <MoveRow key={m.t + m.kind} m={m} />)}</ul>}
      {x.slipped.length > 0 && <p className="pls-line"><Icon name="clock" size={15} />{x.slipped.join('. ')}.</p>}
      {!x.first && x.moved.length === 0 && x.slipped.length === 0 && <p className="pls-faint">Nothing moved. It set where the plan starts.</p>}
      {x.tier === 'proposed' ? (
        <div className="pls-row">
          <button type="button" className="pill small accent" onClick={() => { plan.proposal = 'accepted'; toast('Timed sets are on Thursdays', { action: { label: 'Undo', onAction: () => (plan.proposal = 'proposed') } }) }}>Accept</button>
          <button type="button" className="pill small ghosted" onClick={() => { plan.proposal = 'declined'; toast('Left as it was', { action: { label: 'Undo', onAction: () => (plan.proposal = 'proposed') } }) }}>Not now</button>
        </div>
      ) : live0 ? liveFoot : x.by !== 'You' && x.v > 1 && (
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

/* ── the CPI runway ── */
function RunwaySheet() {
  useTrack(plan)
  const r = runwayOf()
  const [draft, setDraft] = useState('')
  if (!r) return (
    <EmptyState scene="results" title="Your CGPA isn’t on your record yet" action={
      <form className="pls-row" onSubmit={(e) => { e.preventDefault(); const n = Number(draft); if (n > 0 && n <= 10) void saveCgpa(n).then((how) => toast(how === 'saved' ? `CGPA ${n} saved` : `CGPA ${n} used here`, how === 'sample' ? { description: 'Sample view: not saved to a record' } : undefined)).catch((err) => toast('Couldn’t save your CGPA', { description: err instanceof ApiError ? `${err.status}: ${err.body.slice(0, 160)}` : 'the server didn’t answer' })) }}>
      <input className="ui-input pls-num" inputMode="decimal" placeholder="7.73" aria-label="Your CGPA" value={draft} onChange={(e) => setDraft(e.target.value)} />
      <button type="submit" className="pill small accent">Save</button>
      </form>
    }>
      The runway needs it. Type it in and the plan works out the rest.
    </EmptyState>
  )
  return (
    <>
      <p className="pls-big">{r.already ? `You’re at ${plan.cgpa}, already past ${plan.target}.` : r.need == null ? `${plan.target} is out of reach with the credits left.` : <>An SPI of <span key={`${plan.target}`} className="lu-num">{r.need}</span> each term gets you to {plan.target}.</>}</p>
      <RailX label="Target CPI" pitch={112} value={String(plan.target)} onChange={(v) => { plan.target = Number(v); plan.targetEstimated = false }} items={['7.5', '8', '8.5'].map((t) => ({ v: t, t: `Aim for ${t}` }))} />
      <ul className="pls-list">
        {r.terms.map((t) => (
          <li key={t.n} className="pls-row between">
            <span><b>{t.n}</b><span className="pls-faint"> · {t.credits} credits</span></span>
            <span className="pls-need">{t.need == null ? 'Out of reach' : <>SPI <span key={`${t.need}`} className="lu-num">{t.need}</span></>}</span>
          </li>
        ))}
      </ul>
      {plan.live?.degree.live
        ? <><p className="pls-faint">CPI {plan.cgpa} now, {plan.live.degree.credits_done} credits done and {plan.live.degree.credits_planned_ahead} planned ahead.</p><Cite>Your record, edited on You</Cite></>
        : <><p className="pls-faint">CPI {plan.cgpa} now, {RECORD.done} of {RECORD.total} credits done.</p><Cite>{RECORD.source}</Cite></>}
      <section className="pls-sec">
        <span className="ui-status" data-state="idle">{RULE.t}: {RULE.value}, not checked yet</span>
        <Cite held>{RULE.source}</Cite>
      </section>
    </>
  )
}

/* ── every term ── */
function TermsSheet({ term }: { term?: string }) {
  useTrack(plan)
  const terms = plan.live?.degree.live ? liveTerms(plan.live.degree) : TERMS
  return (
    <ol className="pls-list">
      {terms.map((t) => (
        <li key={t.n} className={cx('pls-term', t.n === term && 'on')} ref={(el) => { if (el && t.n === term) el.scrollIntoView({ block: 'center' }) }}>
          <div className="pls-row between">
            <b className="pls-term-n">{t.n}</b>
            <span className={cx('ui-status')} data-state={t.state === 'done' ? 'done' : t.state === 'now' ? 'needs' : 'idle'}>{t.state === 'done' ? (t.spi ? `SPI ${t.spi}` : 'SPI not given') : t.state === 'now' ? 'You’re here' : 'Provisional'}<span className="pls-faint"> · {t.credits} credits</span></span>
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
            <button key={e.code} type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} role="radio" aria-checked={on} className={cx('pls-pick', on && 'on')} onClick={() => { const prev = plan.electivePick; plan.electivePick = on ? null : e.code; if (!on) toast(`${e.t} is your Sem 6 pick`, { action: { label: 'Undo', onAction: () => (plan.electivePick = prev) } }) }}>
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
  if (!items.length) return <EmptyState scene="list" title="Nothing added back yet">Topics left out on purpose sit at the trail’s end. Add one and it lands here.</EmptyState>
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
    case 'course': { if (s.code === COURSE_ADDED.code) return `${COURSE_ADDED.code} ${COURSE_ADDED.t}`; const l = liveCourse(s.code); if (l) return `${l.code} ${l.name}`; const c = COURSES.find((x) => x.code === s.code); return c ? `${c.code} ${c.t}` : 'Course' }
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
    case 'goals': return plan.live?.goals.live ? <LiveGoalsSheet /> : <GoalsSheet />
    case 'probe': return <ProbeSheet />
    case 'exams': return plan.live?.exams.live ? <LiveExamsSheet /> : <ExamsSheet start={s.paper} />
    case 'cards': return plan.live?.model.live ? <LiveCardsSheet /> : <CardsSheet />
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
  /* the sample's papers and course actions are not the student's: a live plan shows no disabled sample button */
  if (plan.live?.live && (s.k === 'exams' || s.k === 'course')) return null
  if (s.k === 'exams') {
    /* one action, and only when the papers can carry a mock */
    const p = PAPERS.find((x) => x.id === ui.paper)
    return p?.eligible === false ? null : <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill accent" onClick={() => toast('A timed mock of this paper', { description: 'On the Board' })}>Mock this paper</button>
  }
  if (s.k === 'course' && !COURSES.find((c) => c.code === s.code)?.syllabus && s.code !== COURSE_ADDED.code) return <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill accent" onClick={() => toast('Add the topics', { description: 'From the syllabus or your notes' })}>Add the topics</button>
  return null
}
const hasFoot = (s: NonNullable<Sheet>) => plan.live?.live && (s.k === 'exams' || s.k === 'course') ? false : s.k === 'card' ? !!cardFoot(s.id) : s.k === 'exams' ? PAPERS.find((x) => x.id === ui.paper)?.eligible !== false : (s.k === 'course' && !COURSES.find((c) => c.code === s.code)?.syllabus && s.code !== COURSE_ADDED.code)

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
