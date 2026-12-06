/**
 * This week: the week's shape. Seven days side by side, today first and the six after it, each one's sessions stacked up from a shared floor, every block
 * as tall as its minutes, so a heavy day stands tall and a light one sits low before you read a word. A faint line marks
 * the daily share that keeps the week at its budget. Under the floor, each day's name and its weather (classes kept
 * free, the fest, Monday's quiz), and Saturday's clash said where it happens. The courses sit in one row underneath;
 * pointing at one lights its blocks across the week. Then what the week leaves out, and why.
 */
import { useState, type CSSProperties, type FormEvent, type ReactNode } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { cx } from '@/base/cx'
import { findSkill } from '@/base/journey'
import { SkillCoin, cardOf, kindArt, type TaskKind } from '@/base/cards'
import { BUDGET, COURSES, COURSE_TINT, stop, VERSIONS, type Sess } from './data'
import { act, days, fmtMin, liveWeek, plan, sampleView, weekMinutes } from './state'
import { ApiError } from '@/api/client'
import { addSlot, approvePlanProposal, declinePlanProposal, reloadPlan } from './api'
import { Ask, Head, NotLoaded, OutsideSteps } from './parts'
import './week.css'

/** px per minute of a session: 5 min is a one-line block, 30 min stands tall */
const PX = 4.4
const FLOOR_H = 230
/** room a stack keeps above its blocks for the day's total, and the smallest block that still reads as one */
const HEAD = 30
const MIN_H = 18
/** px per minute that lets the tallest day fit the floor, never above PX */
function scaleFor(ds: { sessions: { m: number }[] }[]) {
  let px = PX
  for (const d of ds) {
    const total = d.sessions.reduce((a, s) => a + s.m, 0)
    if (total > 0) px = Math.min(px, (FLOOR_H - HEAD - 10 - 4 * d.sessions.length) / total)
  }
  return Math.max(px, 0.2)
}
/** the floor's height: 230 unless a busy day's blocks (each at least MIN_H tall) need more, so no stack is cut off at the top */
function floorFor(ds: { sessions: { m: number }[] }[], px: number) {
  const need = Math.max(0, ...ds.map((d) => d.sessions.reduce((a, s) => a + Math.max(MIN_H, s.m * px) + 4, 0)))
  return Math.max(FLOOR_H, Math.ceil(need + HEAD + 10))
}
/** each session takes its task kind's look: the kind's bright field and clay emblem */
const TASK: Record<Sess['kind'], TaskKind> = { review: 'recall', practice: 'checkin', new: 'quest', revision: 'recap' }
/** a skill's bare creature at a fixed size; nothing when the skill has no art */
export function Creature({ id, s }: { id?: string; s: number }) {
  const sk = id ? findSkill(id) : null
  if (!sk) return null
  const c = cardOf(sk)
  return c.art ? <SkillCoin c={c} s={s} /> : null
}
const KIND: Record<Sess['kind'], string> = { review: 'Review', practice: 'Practice', new: 'New', revision: 'Revision' }

function Budget() {
  useTrack(plan)
  if (plan.live?.week.minutes == null && !liveWeek(plan) && !sampleView()) return null
  // live only when /plan/week answered (adaptWeek leaves these undefined otherwise), so offline keeps the sample
  const m = plan.live?.week.minutes ?? weekMinutes()
  const budget = plan.live?.week.budget_minutes ?? BUDGET.min
  const v = Math.min(1, m / budget)
  return (
    <div className="ui-progress ui-meter pl-budget" data-tone={m > budget ? 'warn' : undefined} style={{ '--meter-value': `${v * 100}%` } as CSSProperties}>
      <span className="ui-progress-label">Planned this week</span>
      <span className="ui-progress-value">{fmtMin(m)} of {fmtMin(budget)}</span>
      <div className="ui-progress-track"><div className="ui-progress-ind" /></div>
    </div>
  )
}

/** Plux's open question, from the live proposals: its own words, answered on the server, then the plan is read again. */
function LiveProposal() {
  useTrack(plan)
  const p = plan.live?.proposals.list[0]
  const [done, setDone] = useState<'yes' | 'no' | null>(null)
  const [busy, setBusy] = useState(false)
  if (!p) return null
  const pv = p.preview ?? {}
  const list = (xs?: string[]) => (xs ?? []).slice(0, 3).join(', ')
  const q = p.kind === 'revert' ? `Put back an earlier change${p.payload?.version != null ? ` (v${p.payload.version})` : ''}?` : pv.added?.length ? `Add ${list(pv.added)} to your week?` : pv.removed?.length ? `Take ${list(pv.removed)} out of your week?` : pv.moved?.length ? `Move ${list(pv.moved)}?` : `${(p.kind ?? 'A change to your plan').replace(/_/g, ' ')}?`
  const decide = (yes: boolean) => {
    if (busy) return
    setBusy(true)
    void (yes ? approvePlanProposal(p.id) : declinePlanProposal(p.id))
      .then(() => { setDone(yes ? 'yes' : 'no'); return reloadPlan() })
      .catch((e) => toast('Couldn’t save that', { description: e instanceof ApiError ? `${e.status}: ${e.body.slice(0, 160)}` : 'the server didn’t answer' }))
      .finally(() => setBusy(false))
  }
  return (
    <div className="pl-week-note">
      <Ask q={q} why={[p.reason, p.surprise_words ? `Note: ${p.surprise_words}.` : ''].filter(Boolean).join(' ')}
        yes={<button type="button" className="pill small accent" onClick={() => decide(true)}>{p.kind === 'revert' ? 'Put it back' : 'Add it'}</button>}
        no={<button type="button" className="pill small ghosted" onClick={() => decide(false)}>Not now</button>}
        done={done === 'yes' ? (p.kind === 'revert' ? 'Put back' : 'Added to your plan') : done === 'no' ? 'Left as it was' : null} />
    </div>
  )
}

function Proposal() {
  useTrack(plan)
  if (liveWeek(plan)) return <LiveProposal />
  if (!sampleView()) return null
  if (plan.scenario === 'exam') {
    return (
      <div className="pl-ask pl-week-note">
        <p className="pl-ask-q">Only revision until CS 210’s mid-sem on Mon 14 Dec.</p>
        <p className="pl-faint">New topics wait, and CS 205 sits out. Your streak pauses on exam days.</p>
      </div>
    )
  }
  const v5 = VERSIONS.find((v) => v.tier === 'proposed')!
  const set = (p: typeof plan.proposal) => { plan.proposal = p }
  return (
    <div className="pl-week-note">
      <Ask
        q="Add 20 minutes of timed sets on Thursdays?"
        why={`From your ${v5.source.toLowerCase()}: you ran out of time on the last question. ${v5.slipped[0]}.`}
        yes={<button type="button" className="pill small accent" onClick={() => set('accepted')}>Add it</button>}
        no={<button type="button" className="pill small ghosted" onClick={() => set('declined')}>Not now</button>}
        done={plan.proposal === 'accepted' ? 'Timed sets are on Thursdays, 20 min' : plan.proposal === 'declined' ? 'Left as it was' : null}
        onUndo={() => set('proposed')}
      />
    </div>
  )
}

/** Saturday's clash, as a decision beside the proposal: what it clashes with, and the move */
function Clash() {
  useTrack(plan)
  const d = days().find((x) => x.clash)
  if (!d?.clash && !plan.clashMoved) return null
  const move = () => {
    plan.clashMoved = true
    toast('Search trees moved to Sun, 11 am', { description: 'Off the coding club mock round', action: { label: 'Undo', onAction: () => (plan.clashMoved = false) } })
  }
  return (
    <Ask
      q={d?.clash ? `Saturday’s Search trees clashes with the ${d.clash.with.toLowerCase()}` : ''}
      why={d?.clash ? `Both at ${d.clash.at}. Sunday at 11 am is free.` : ''}
      yes={<button type="button" className="pill small" onClick={move}>Move to {d?.clash?.move ?? 'Sun, 11 am'}</button>}
      done={plan.clashMoved ? 'Search trees is on Sunday, 11 am' : null}
      onUndo={() => (plan.clashMoved = false)}
    />
  )
}

/** What the live week leaves out, from the planner's own lists. */
function liveLeft() {
  const w = plan.live!
  const out: Left[] = []
  const later = w.days.unscheduled ?? []
  if (later.length) out.push({ icon: 'clock', t: 'Left for later', body: `${later.slice(0, 3).map((x) => x.name).join(', ')}${later.length > 3 ? ` and ${later.length - 3} more` : ''} wait for next week. This one is full.` })
  if (w.week.noMaterial) out.push({ icon: 'book', t: 'No material yet', body: `${w.week.noMaterial} topics have no notes or papers yet, so they get no sessions.` })
  if (w.week.outside.length) out.push({ icon: 'rocket', t: 'Outside your courses', body: `${w.week.outside.length === 1 ? '1 step sits' : `${w.week.outside.length} steps sit`} outside your courses. A person checks those, not a quiz.`, list: <OutsideSteps steps={w.week.outside} /> })
  return out
}

function LeftOut() {
  useTrack(plan)
  const left = liveWeek(plan) ? liveLeft() : sampleView() ? LEFT : []
  if (!left.length) return null
  return (
    <Popover>
      <PopoverTrigger className="pl-link pw-left-link">{left.length} {left.length === 1 ? 'thing' : 'things'} this week leaves out</PopoverTrigger>
      <PopoverContent className="ui-pop pl-pop pw-left-pop" side="bottom" align="end" sideOffset={8}>
        {left.map((l) => (
          <div key={l.t} className="pw-left">
            <span className="pl-left-h"><Icon name={l.icon} size={15} />{l.t}</span>
            <p className="pl-note">{l.body}</p>
            {l.list}
          </div>
        ))}
      </PopoverContent>
    </Popover>
  )
}

function Block({ s, day, k, px, clash, dim }: { s: Sess; day: number; k: number; px: number; clash?: boolean; dim?: boolean }) {
  const open = () => (s.card && stop(s.card) ? act.open({ k: 'card', id: s.card }) : act.open({ k: 'day', i: day }))
  const h = Math.max(MIN_H, s.m * px)
  const kind: TaskKind = s.added ? 'quest' : TASK[s.kind]
  const size = h < 30 ? 'short' : h < 60 ? 'mid' : 'tall'
  return (
    <button type="button" className={cx('pw-blk', `k-${kind}`, s.added && 'added', clash && 'clash', size, dim && 'dim')} data-c={s.course}
      style={{ height: h, '--pl-tint': COURSE_TINT[s.course] ?? 'var(--soft)', '--pw-k': k } as CSSProperties}
      onClick={open} aria-label={`${s.t}, ${s.course}, ${KIND[s.kind]}, ${s.m} min${s.at ? ` at ${s.at}` : ''}`}>
      {size === 'tall' ? (
        <>
          <span className="pw-top"><img className="pw-emb" src={kindArt(kind)} alt="" draggable={false} />{s.card && <span className="pw-coin"><Creature id={s.card} s={30} /></span>}</span>
          <span className="pw-txt"><b>{s.t}</b><span>{s.m} min{s.at ? ` · ${s.at}` : ''}</span></span>
        </>
      ) : (
        <>
          <img className="pw-emb" src={kindArt(kind)} alt="" draggable={false} />
          <span className="pw-txt"><b>{s.t}</b>{size === 'mid' && <span>{s.m} min</span>}</span>
          {s.card && <span className="pw-coin"><Creature id={s.card} s={size === 'mid' ? 24 : 20} /></span>}
        </>
      )}
    </button>
  )
}

/** The planner places sessions at clock times only inside the student's own free times, away from their classes
 *  (calendar_student.allocate_sessions). Without either it still deals the week across the days, untimed: say why, and
 *  let the student add the missing time right here (no other screen adds one yet). */
const NEEDS: Record<string, { why: string; kind: 'free' | 'class'; add: string }> = {
  availability_needed: { why: 'Sessions have no times yet: the plan doesn’t know when you’re free.', kind: 'free', add: 'Add a free time' },
  classes_needed: { why: 'Sessions have no times yet: the plan doesn’t know your class times.', kind: 'class', add: 'Add a class time' },
}
const WEEKDAY = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const toMin = (t: string) => { const [h, m] = t.split(':').map(Number); return (h ?? 0) * 60 + (m ?? 0) }
function NeedsTimes() {
  useTrack(plan)
  const need = NEEDS[liveWeek(plan)?.days.schedule_status ?? '']
  const [open, setOpen] = useState(false)
  const [day, setDay] = useState(0)
  const [from, setFrom] = useState('19:00')
  const [to, setTo] = useState('21:00')
  const [course, setCourse] = useState('')
  const [busy, setBusy] = useState(false)
  if (!need) return null
  const ok = toMin(to) > toMin(from)
  const save = (ev: FormEvent) => {
    ev.preventDefault()
    if (!ok || busy) return
    setBusy(true)
    addSlot({ kind: need.kind, weekday: day, start_minute: toMin(from), end_minute: toMin(to), ...(need.kind === 'class' && course.trim() ? { course_id: course.trim() } : {}) })
      .then(() => { toast(`${WEEKDAY[day]}, ${from} to ${to} saved`); setOpen(false); return reloadPlan() })
      .catch((e) => toast('Couldn’t save that time', { description: e instanceof ApiError && e.status < 500 ? 'Check the times and try again.' : 'The server didn’t answer. Try again.' }))
      .finally(() => setBusy(false))
  }
  return (
    <div className="pl-ask pl-week-note">
      <p className="pl-ask-q">{need.why}</p>
      {open ? (
        <form className="pls-row wrap" onSubmit={save}>
          <label className="pls-faint">Day <select value={day} onChange={(e) => setDay(Number(e.target.value))} aria-label="Day">{WEEKDAY.map((w, i) => <option key={w} value={i}>{w}</option>)}</select></label>
          <label className="pls-faint">From <input type="time" value={from} onChange={(e) => setFrom(e.target.value)} aria-label="From" /></label>
          <label className="pls-faint">To <input type="time" value={to} onChange={(e) => setTo(e.target.value)} aria-label="To" /></label>
          {need.kind === 'class' && <label className="pls-faint">Course <input value={course} onChange={(e) => setCourse(e.target.value)} placeholder="CS201" aria-label="Course code, if you know it" maxLength={32} /></label>}
          <button type="submit" className="pill small accent" disabled={!ok || busy}>Save</button>
          <button type="button" className="pill small ghosted" onClick={() => setOpen(false)}>Cancel</button>
        </form>
      ) : <button type="button" className="pill small" onClick={() => setOpen(true)}>{need.add}</button>}
    </div>
  )
}

function Shape() {
  useTrack(plan)
  const ds = days()
  const [hi, setHi] = useState<string | null>(null)
  if (!liveWeek(plan) && !sampleView()) return <NotLoaded what="your week" />
  const lw = liveWeek(plan)
  const budgetMin = lw?.days.budget_minutes ?? plan.live?.week.budget_minutes ?? BUDGET.min
  const share = budgetMin / 7
  const px = scaleFor(ds)
  const floor = floorFor(ds, px)
  const mins = (code: string) => ds.reduce((a, d) => a + d.sessions.filter((s) => s.course === code).reduce((b, s) => b + s.m, 0), 0)
  const courses = lw
    ? [...new Set(ds.flatMap((d) => d.sessions.map((s) => s.course)))].map((code) => ({ code, t: code === 'Goal' ? 'Your goal' : 'Your courses', lead: undefined as string | undefined }))
    : [...COURSES.map((c) => ({ code: c.code, t: c.t, lead: c.topics.find((x) => x.card)?.card })), ...(ds.some((d) => d.sessions.some((s) => s.course === 'Goal')) ? [{ code: 'Goal', t: 'Your goal', lead: 'timed' as string | undefined }] : [])]
  let k = 0
  return (
    <>
      <div className="pw-shape" style={{ '--pw-floor': `${floor}px` } as CSSProperties}>
        <div className="pw-stacks">
          <span className="pw-share" style={{ bottom: Math.min(floor - 4, share * px) }} aria-hidden="true"><span>{Math.round(share)} min a day keeps the week at {fmtMin(budgetMin)}</span></span>
          {ds.map((d, i) => {
            const total = d.sessions.reduce((a, s) => a + s.m, 0)
            return (
              <div key={d.d} className={cx('pw-stack', (d.d === 'Today' || (!lw && i === 0)) && 'now')} aria-label={`${d.d} ${d.date}, ${total ? fmtMin(total) : 'free'}`} role="group">
                {total > 0 && <span className="pw-total">{fmtMin(total)}{!lw && d.d === 'Thu' && plan.proposal === 'proposed' && plan.scenario !== 'exam' && <em> +20?</em>}</span>}
                {!lw && d.d === 'Thu' && plan.proposal === 'proposed' && plan.scenario !== 'exam' && (
                  <span className="pw-blk pw-ghost k-elite" style={{ height: Math.max(MIN_H, 20 * px) } as CSSProperties} aria-label="Proposed: timed sets, 20 min, if you add them">
                    <span className="pw-top"><img className="pw-emb" src={kindArt('elite')} alt="" draggable={false} /><span className="pw-coin"><Creature id="timed" s={30} /></span></span>
                    <span className="pw-txt"><b>Timed sets?</b><span>20 min</span></span>
                  </span>
                )}
                {d.sessions.length ? [...d.sessions].reverse().map((s) => <Block key={s.id} s={s} day={i} k={k++} px={px} clash={!!d.clash && s.id === 's1'} dim={!!hi && hi !== s.course} />)
                  : <span className={cx('pw-free', d.ahead && 'ahead')}>{d.ahead ? 'Next week' : 'Free'}</span>}
              </div>
            )
          })}
        </div>
        <div className="pw-foots">
          {ds.map((d, i) => (
            <div key={d.d} className={cx('pw-foot', (d.d === 'Today' || (!lw && i === 0)) && 'now')}>
              <button type="button" className="pw-day-h" onClick={() => act.open({ k: 'day', i })}><b>{d.d}</b><span>{d.date}</span></button>
              <div className="pw-weather">
                {d.label && <span className={cx('pl-tag', d.label.kind === 'exam' ? 'exam' : 'event')}>{d.label.kind === 'exam' && <Icon name="flag" size={12} />}{d.label.word}</span>}
                {d.busy && <span className="pw-busy"><Icon name="lock" size={12} />{d.busy}</span>}
              </div>
              {d.clash && <span className="pw-clash-tag"><Icon name="alert" size={12} />Clash at {d.clash.at}</span>}
            </div>
          ))}
        </div>
      </div>
      <div className="pw-courses" onMouseLeave={() => setHi(null)}>
        {courses.map((c) => {
          const m = mins(c.code)
          return (
            <button key={c.code} type="button" className={cx('pw-course', hi === c.code && 'on', !m && 'none')} style={{ '--pl-tint': COURSE_TINT[c.code] } as CSSProperties}
              onMouseEnter={() => setHi(c.code)} onFocus={() => setHi(c.code)} onBlur={() => setHi(null)}
              onClick={() => (c.code === 'Goal' ? act.open({ k: 'goals' }) : liveWeek(plan) ? undefined : act.open({ k: 'course', code: c.code }))}>
              <i aria-hidden="true">{c.lead && <Creature id={c.lead} s={26} />}</i><b>{c.t}</b><span>{m ? fmtMin(m) : 'Nothing this week'}</span>
            </button>
          )
        })}
      </div>
    </>
  )
}

type Left = { icon: string; t: string; body: string; list?: ReactNode }
const LEFT: Left[] = [
  { icon: 'clock', t: 'Left for later', body: 'Heaps’ second set moves to next week. Five hours is full.' },
  { icon: 'book', t: 'No material yet', body: 'CS 215 has no notes or papers uploaded, so it gets no sessions.' },
  { icon: 'rocket', t: 'Outside your courses', body: 'Your deployed project: 2 hours on Sunday. A person checks it, not a quiz.' },
]

export default function WeekDist() {
  return (
    <>
      <Head title="This week on your trail" sub={<Budget />}>
        <LeftOut />
      </Head>
      <section className="pw-decide" aria-label="To decide this week">
        <NeedsTimes />
        <Proposal />
        <Clash />
      </section>
      <Shape />
    </>
  )
}
