/**
 * The plan read up close (PLAN-04): today as steps for each slot of time, this week as days of sessions. Both come
 * from the same ranking Home uses (next.ts), so what Home says and what Plan shows can't disagree. During a sprint
 * (MVP-09, CAL-03) the week opens with the sprint itself.
 */
import Icon from '@/base/Icon'
import { journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { stockFor } from '@/scenes/stock'
import { MIDSEM, daysToExam, phaseOn } from './calendar'
import { dayLabel, isOn, log } from './log'
import { RULE_WORD, candidates, exploring, rank, weekPlan, wordsFor } from './next'

const SLOTS = [
  { m: 5, t: 'Between classes' },
  { m: 10, t: 'A bus ride' },
  { m: 30, t: 'A free period' }
]
const href = (id: string) => (stockFor(id) ? `#board/${id}` : '#board')

/**
 * Review P2: each slot shows a different step. The bus ride (Home's default slot) takes the top pick, so Home and Plan
 * agree there; the other slots take the best step that isn't already listed.
 */
export function todaySlots() {
  const used = new Set<string>()
  const picks = new Map<number, ReturnType<typeof rank>[number] | undefined>()
  for (const m of [10, 5, 30]) {
    const best = rank(candidates(), m, exploring()).find((c) => !used.has(c.id))
    if (best) used.add(best.id)
    picks.set(m, best)
  }
  return SLOTS.map((s) => ({ ...s, best: picks.get(s.m) }))
}

export function TodayView() {
  useTrack(journey, log)
  return (
    <section className="mv-dist" aria-label="Today">
      <p className="muted mv-dist-lead">{dayLabel(log.today)}</p>
      <ol className="mv-today">
        {todaySlots().map(({ best, ...s }) => {
          return (
            <li key={s.m}>
              <span className="mv-slot">
                <b>{s.m} min</b>
                <small>{s.t}</small>
              </span>
              {best ? (
                <a className="mv-step" href={href(best.id)}>
                  <b>{wordsFor(best).title}</b>
                  <small>{RULE_WORD[best.why]}</small>
                </a>
              ) : (
                <span className="mv-step none">Nothing else fits five minutes yet. Pick a longer slot.</span>
              )}
            </li>
          )
        })}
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
      <p className="muted mv-dist-lead">
        {Math.round(total / 6) / 10} of your 6 hours planned.
      </p>
      <ol className="mv-week">
        {week.map((d, i) => (
          <li key={d.day} className={i === 0 ? 'now' : undefined}>
            <header>
              <b>{i === 0 ? 'Today' : dayLabel(d.day).split(' ')[0]}</b>
              <small>{dayLabel(d.day).split(' ').slice(1).join(' ')}</small>
            </header>
            {d.picks.length ? (
              d.picks.map((p) => (
                <a key={p.id} className={`mv-sess ${p.why}`} href={href(p.id)}>
                  <b>{p.t}</b>
                  <small>
                    {p.minutes} min · {p.why === 'sprint' ? 'sprint' : p.why === 'review' ? 'review' : p.proof === 'new' ? 'new card' : 'practice'}
                  </small>
                </a>
              ))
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
