/**
 * The steps the student added from Today's "Waiting on you" (6 Dec). Add on Today accepts the to-do on the server
 * (p1_todos status 'accepted'); the planner's week doesn't take to-dos, so without this they never showed on Plan.
 * Read from the same to-do list Today reads (`outside_steps`, the accepted cards). Live only: nothing loads, nothing
 * shows (no sample). The week's own sessions and totals are untouched.
 */
import { useEffect, useState } from 'react'
import { post, sid } from '@/api/client'
import { goPlace } from '@/base/placeNav'
import { toast } from '@/base/glass'
import { todoTitle, type RawTodoCard } from '@/riffs/today/v3/live'

type Raw = { status?: string; outside_steps?: RawTodoCard[] }

const words = (iso?: string) => {
  if (!iso) return 'This week'
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`)
  return Number.isNaN(d.getTime()) ? 'This week' : `By ${d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })}`
}
const title = (c: RawTodoCard) => todoTitle(c.action ?? c.title ?? 'A step outside your courses')

export default function Added() {
  const [steps, setSteps] = useState<RawTodoCard[] | null>(null)
  const [busy, setBusy] = useState<number | null>(null)

  useEffect(() => {
    let gone = false
    const load = () => post<Raw>(`/api/students/${sid()}/todos/refresh`)
      .then((r) => { if (!gone) setSteps(r.status === 'ready' ? r.outside_steps ?? [] : []) })
      .catch(() => { if (!gone) setSteps([]) }) // the list is extra: a miss leaves the rest of Today on Plan as it is
    void load()
    window.addEventListener('funda:plan-changed', load)
    return () => { gone = true; window.removeEventListener('funda:plan-changed', load) }
  }, [])

  if (!steps?.length) return null

  const done = (c: RawTodoCard) => {
    setBusy(c.id)
    post(`/api/students/${sid()}/todos/${c.id}/done`)
      .then(() => { setSteps((s) => (s ?? []).filter((x) => x.id !== c.id)); toast('Marked done', { description: title(c) }) })
      .catch(() => toast('Couldn’t mark it done', { description: 'the server didn’t answer' }))
      .finally(() => setBusy(null))
  }

  return (
    <section className="pl-plan-day pl-added" aria-label="Steps you added from Today">
      <header className="pl-plan-h"><b>You added from Today</b>
        <span className="pl-plan-sum">{steps.length} {steps.length === 1 ? 'step' : 'steps'} · {steps.reduce((a, c) => a + (c.minutes ?? 20), 0)} min</span></header>
      <ul className="pl-plan-ul">
        {steps.map((c) => (
          <li key={c.id} className="pl-li">
            <span className="pl-li-kind">{c.kind ? c.kind[0]!.toUpperCase() + c.kind.slice(1) : 'Step'}</span>
            <span className="pl-li-t" title={title(c)}>{title(c)}</span>
            <span className="pl-li-m">{words(c.by)} · {c.minutes ?? 20} min</span>
            <button type="button" className="pill small ghosted pl-li-go" disabled={busy === c.id} onClick={() => done(c)} aria-label={`Mark ${title(c)} done`}>Mark done</button>
          </li>
        ))}
      </ul>
      <button type="button" className="pl-link pl-added-more" onClick={() => void goPlace('/riffs/today/v3')}>Add more on Today</button>
    </section>
  )
}
