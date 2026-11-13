/**
 * The plan read up close (PLAN-04): today as steps for each slot of time, this week as days of sessions. Both come
 * from the same ranking Home uses (next.ts), so what Home says and what Plan shows can't disagree. During a sprint
 * (MVP-09, CAL-03) the week opens with the sprint itself.
 */
import Icon from '@/base/Icon'
import SkillCard from '@/base/SkillCard'
import { cx } from '@/base/cx'
import { journey, persona, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import { stockFor } from '@/scenes/stock'
import { MIDSEM, daysToExam, phaseOn } from './calendar'
import { dayLabel, isOn, log } from './log'
import { candidates, exploring, rank, slotRows, weekPlan, type Pick } from './next'

const SLOTS = [
  { m: 5, t: 'Between classes' },
  { m: 10, t: 'A bus ride' },
  { m: 30, t: 'A free period' }
]
const href = (id: string) => (stockFor(id) ? `#board/${id}` : '#board')
/** The card a session works on, wherever it sits in the journey. */
const skillOf = (id: string): Skill | undefined => persona().branches.flatMap((b) => [...b.skills, b.more]).find((s) => s.id === id)
const kindOf = (p: Pick) => (p.why === 'sprint' ? 'sprint' : p.why === 'review' ? 'review' : p.proof === 'new' ? 'new' : 'practice')

export function TodayView() {
  useTrack(journey, log)
  const rows = slotRows(candidates(), SLOTS.map((s) => s.m), exploring())
  return (
    <section className="mv-dist" aria-label="Today">
      <p className="muted mv-dist-lead">{dayLabel(log.today)}</p>
      <ol className="mv-today">
        {rows.map((r) => (
          <li key={r.mins.join('-')}>
            <span className="mv-slot">
              <b>{r.mins.join(' or ')} min</b>
              <small>{r.mins.map((m) => SLOTS.find((s) => s.m === m)!.t).join(' or ').toLowerCase().replace(/^./, (c) => c.toUpperCase())}</small>
            </span>
            <a className="mv-step" href={href(r.id)}>
              <b>{r.title}</b>
              <small>{r.why}</small>
            </a>
          </li>
        ))}
        {!rows.length && (
          <li>
            <span className="mv-step none">Nothing fits today yet. Start a card first.</span>
          </li>
        )}
      </ol>
    </section>
  )
}

export function WeekView() {
  useTrack(journey, log)
  const ranked = rank(candidates(), 30, exploring())
  const week = weekPlan(ranked, log.today, 6)
  const sprinting = journey.personaId === 'sde' && (phaseOn(log.today) === 'sprint' || isOn('os-sprint')) && daysToExam(log.today) > 0
  const total = week.reduce((s, d) => s + d.minutes, 0)
  return (
    <section className="mv-dist" aria-label="This week">
      {sprinting && (
        <aside className="mv-sprint" data-req="MVP-09">
          <span className="mv-sprint-tag">Sprint</span>
          <div>
            <b>
              {MIDSEM.t} mid-sem, {daysToExam(log.today)} days
            </b>
            <small>20 minutes of Scheduling a day until the exam. I moved that time from your journeys to the degree, and your streak pauses on exam days.</small>
          </div>
        </aside>
      )}
      {/* P3: the week's budget as a thin bar, not a sentence. */}
      <div className="mv-hours">
        <span className="mv-hours-bar" role="img" aria-label={`${Math.round(total / 6) / 10} of your 6 hours planned`}>
          <i style={{ width: `${Math.min(100, (total / 360) * 100)}%` }} />
        </span>
        <small aria-hidden="true">
          {Math.round(total / 6) / 10} of 6 h planned
        </small>
      </div>
      {/* Override: the week as seven columns of the actual cards, so a day reads as the objects you'll pick up, not
          rows of text. What kind of session it is sits under its card in words. */}
      <ol className="mv-week mv-strip">
        {week.map((d, i) => (
          <li key={d.day} className={cx('mv-day', { now: i === 0 })}>
            <header>
              <b>{i === 0 ? 'Today' : dayLabel(d.day).split(' ')[0]}</b>
              <small>{dayLabel(d.day).split(' ').slice(1).join(' ')}</small>
            </header>
            {d.picks.length ? (
              <ul className="mv-day-cards">
                {d.picks.map((p) => {
                  const s = skillOf(p.id)
                  return (
                    <li key={p.id}>
                      <a className="sc-slot mv-day-card" href={href(p.id)} aria-label={`${p.t}: ${p.minutes} min, ${kindOf(p)}`}>
                        {s ? <SkillCard skill={s} /> : <span className="mv-day-blank">{p.t}</span>}
                      </a>
                      <small aria-hidden="true">
                        {p.minutes} min · {kindOf(p)}
                      </small>
                    </li>
                  )
                })}
              </ul>
            ) : (
              <p className="mv-rest">
                <Icon name="clock" size={14} /> Free
              </p>
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}
