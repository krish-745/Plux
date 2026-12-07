/**
 * The plan read up close (PLAN-04): today as steps for each slot of time, this week as days of sessions. Both come
 * from the same ranking Home uses (next.ts), so what Home says and what Plan shows can't disagree. During a sprint
 * (MVP-09, CAL-03) the week opens with the sprint itself.
 */
import type { CSSProperties } from 'react'
import Icon from '@/base/Icon'
import { EmptyState } from '@/base/motion/EmptyState'
import { journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { MIDSEM, daysToExam, phaseOn } from './calendar'
import { dayLabel, isOn, log } from './log'
import { candidates, exploring, rank, slotRows, weekPlan, type Pick } from './next'
import { boardHref } from '@/live/href'

const SLOTS = [
  { m: 5, t: 'Between classes' },
  { m: 10, t: 'A bus ride' },
  { m: 30, t: 'A free period' }
]
const href = boardHref
const kindOf = (p: Pick) => (p.why === 'sprint' ? 'sprint' : p.why === 'review' ? 'review' : p.proof === 'new' ? 'new' : 'practice')

export function TodayView() {
  useTrack(journey, log)
  const rows = slotRows(candidates(), SLOTS.map((s) => s.m), exploring())
  /* R2: a reason said once. When every slot is there for the same reason it leads the view, not each row. */
  const shared = rows.length > 1 && rows.every((r) => r.why === rows[0]!.why) ? rows[0]!.why : null
  return (
    <section className="mv-dist mv-today-v" aria-label="Today">
      <p className="mv-dist-lead">
        <b>{dayLabel(log.today)}</b>
        {shared && <span>{shared}</span>}
      </p>
      {rows.length ? (
        <ol className="mv-slots">
          {rows.map((r, i) => (
            <li key={r.mins.join('-')}>
              <span className="mv-slot-time">
                <b>{r.mins.join(' or ')}</b>
                <small>min</small>
              </span>
              <span className="mv-slot-when">{r.mins.map((m) => SLOTS.find((s) => s.m === m)!.t).join(' or ').toLowerCase().replace(/^./, (c) => c.toUpperCase())}</span>
              <span className="mv-slot-gauge" aria-hidden="true">
                {Array.from({ length: 30 }, (_, i) => (
                  <i key={i} data-on={i < Math.max(...r.mins) || undefined} />
                ))}
              </span>
              <b className="mv-slot-what">{r.title}</b>
              {!shared && (i === 0 || rows[i - 1]!.why !== r.why) && <small className="mv-slot-why">{r.why}</small>}
              <a className="pill small mv-slot-go" href={href(r.id)}>
                Start <Icon name="arrow" size={14} />
              </a>
            </li>
          ))}
        </ol>
      ) : (
        <EmptyState scene="deck" size="inline">Nothing fits today yet. Start a card first.</EmptyState>
      )}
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
      <ol className="mv-week mv-week-v">
        {week.map((d, i) => (
          <li key={d.day} className={i === 0 ? 'now' : undefined} aria-label={`${i === 0 ? 'Today' : dayLabel(d.day)}: ${d.minutes ? `${d.minutes} minutes` : 'free'}`}>
            <header>
              <b>{i === 0 ? 'Today' : dayLabel(d.day).split(' ')[0]}</b>
              <small>{dayLabel(d.day).split(' ').slice(1).join(' ')}</small>
            </header>
            <div className="mv-week-col">
              {d.picks.length ? (
                d.picks.map((p) => (
                  <a key={p.id} className={`mv-sess ${p.why}`} data-kind={kindOf(p)} href={href(p.id)} style={{ '--m': p.minutes } as CSSProperties} title={`${p.t} · ${p.minutes} min · ${kindOf(p)}`}>
                    <b>{p.t}</b>
                    <small>
                      {p.minutes} min · {kindOf(p)}
                    </small>
                  </a>
                ))
              ) : (
                <p className="mv-rest">Free</p>
              )}
            </div>
            <footer>{d.minutes ? `${d.minutes} min` : '—'}</footer>
          </li>
        ))}
      </ol>
      <p className="mv-week-key" aria-hidden="true">
        {(['review', 'practice', 'new', 'sprint'] as const).map((k) => (
          <span key={k} data-kind={k}>
            <i /> {k}
          </span>
        ))}
      </p>
    </section>
  )
}
