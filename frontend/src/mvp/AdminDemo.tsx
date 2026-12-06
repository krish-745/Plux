/**
 * Admin, decision 3: "In the demo" (the three demo students as cards, each with a way into their app) above the
 * Appendix of every student, and the picked student's Plan, To-dos and Arena after a short thinking state.
 * Under it, the Adobe cases (AdminCases.tsx). All live; the calls are in adminDemoApi.ts.
 */
import { useEffect, useState } from 'react'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { errorText } from './adminApi'
import { arenaHome, makeTodos, snapshot, todos, type ArenaHome, type Snapshot, type Todos } from './adminDemoApi'
import { Cases } from './AdminCases'
import './admin-demo.css'

export interface DemoCard { id: string; label: string }

/** The student app a demo card opens: Today, as that student. */
export const appHref = (id: string) => `/riffs/today/v3?sid=${encodeURIComponent(id)}`

/** "In the demo": the three as cards. Picking one shows them below; only these carry the way into the app. */
export function InTheDemo({ cards, sel, onPick }: { cards: DemoCard[]; sel: string; onPick: (id: string) => void }) {
  return (
    <section className="adm-demo" aria-labelledby="adm-demo-h">
      <h2 id="adm-demo-h">In the demo</h2>
      <div className="adm-demo-row">
        {cards.map((c) => (
          <article key={c.id} className={cx('adm-demo-card', sel === c.id && 'on')}>
            <button type="button" className="adm-demo-pick" aria-pressed={sel === c.id} onClick={() => onPick(c.id)}>
              <b>{c.id}</b>
              <span>{c.label || 'Loading…'}</span>
            </button>
            <Tooltip delay={200}>
              <TooltipTrigger render={<a href={appHref(c.id)} target="_blank" rel="noopener" />} className="adm-demo-open" aria-label={`Open ${c.id}’s app in a new tab`}>
                <Icon name="arrow" size={16} />
              </TooltipTrigger>
              <TooltipContent className="ui-tip" sideOffset={8}>Open {c.id}’s app</TooltipContent>
            </Tooltip>
          </article>
        ))}
      </div>
    </section>
  )
}

type View = 'plan' | 'todos' | 'arena'
const VIEWS: { id: View; t: string }[] = [{ id: 'plan', t: 'Plan' }, { id: 'todos', t: 'To-dos' }, { id: 'arena', t: 'Arena' }]
type Got = { snap: Snapshot; todos: Todos; arena: ArenaHome | null }

/** The picked student: a short thinking state while their three reads land, then the tabs, then the cases. */
export function StudentPanel({ sid }: { sid: string }) {
  const [got, setGot] = useState<Got | null>(null)
  const [err, setErr] = useState('')
  const [view, setView] = useState<View>('plan')
  const load = async () => {
    setErr('')
    const t0 = Date.now()
    try {
      const [snap, td, ar] = await Promise.all([snapshot(sid), todos(sid), arenaHome(sid).catch(() => null)])
      await new Promise((r) => setTimeout(r, Math.max(0, 600 - (Date.now() - t0)))) // long enough to read, never a stall
      setGot({ snap, todos: td, arena: ar })
    } catch (e) { setErr(errorText(e)) }
  }
  useEffect(() => { setGot(null); void load() }, [sid]) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <section className="adm-stu" aria-labelledby="adm-stu-h">
      <header className="adm-stu-h">
        <h2 id="adm-stu-h">{sid}</h2>
        {got && <span className="muted">Plan v{got.snap.version} · {got.snap.readiness?.goal ?? got.snap.plan.goal_id} · {got.snap.weekly_hours ?? '—'} h a week</span>}
      </header>
      {err ? <p className="muted" role="alert">{err} <button type="button" className="pill small" onClick={() => void load()}>Retry</button></p>
        : !got ? <p className="adm-think" role="status"><i aria-hidden="true" />Reading {sid}’s plan, to-dos and Arena</p>
        : <>
          <div className="adm-tabs" role="tablist" aria-label={`${sid}’s views`}>
            {VIEWS.map((v) => (
              <button key={v.id} type="button" role="tab" aria-selected={view === v.id} className={cx('adm-tab', view === v.id && 'on')} onClick={() => setView(v.id)}>{v.t}</button>
            ))}
          </div>
          <div role="tabpanel" className="adm-stu-body">
            {view === 'plan' && <PlanView s={got.snap} />}
            {view === 'todos' && <TodosView sid={sid} t={got.todos} onMade={(t) => setGot({ ...got, todos: t })} />}
            {view === 'arena' && <ArenaView a={got.arena} />}
          </div>
          <Cases sid={sid} before={got.snap} onSaved={(snap) => setGot({ ...got, snap })} />
        </>}
    </section>
  )
}

function PlanView({ s }: { s: Snapshot }) {
  const sems = Object.entries(s.plan.semesters ?? {}).sort(([a], [b]) => Number(a) - Number(b))
  const st = s.plan.standing
  return (
    <>
      <ul className="mv-flags">
        <li><b>Goal</b> <small>{s.readiness?.goal ?? s.plan.goal_id ?? '—'}{s.readiness?.topics != null ? `, ${s.readiness.proven ?? 0} of ${s.readiness.topics} topics it needs proven` : ''}</small></li>
        <li><b>This week</b> <small>{s.plan.week?.minutes ?? 0} of {s.plan.week?.budget_minutes ?? 0} min, {s.plan.week?.blocks?.length ?? 0} blocks</small></li>
        <li><b>Standing</b> <small>{st ? `CGPA ${st.cpi ?? 'not given'}, ${st.level ?? '—'}${st.line != null ? ` (line ${st.line})` : ''}` : '—'}</small></li>
      </ul>
      <table className="mv-table plain">
        <thead><tr><th>Semester</th><th>Courses</th></tr></thead>
        <tbody>{sems.map(([k, cs]) => <tr key={k}><td>Sem {k}</td><td>{cs.join(', ') || '—'}</td></tr>)}</tbody>
      </table>
    </>
  )
}

function TodosView({ sid, t, onMade }: { sid: string; t: Todos; onMade: (t: Todos) => void }) {
  const [busy, setBusy] = useState(false)
  const list = [...(t.coming_up ?? []), ...(t.own ?? [])]
  if (!list.length) return (
    <p className="muted">No to-dos yet. Today makes them when {sid} opens it.{' '}
      <button type="button" className="pill small" disabled={busy} onClick={() => { setBusy(true); makeTodos(sid).then(onMade, (e) => toast.error(errorText(e))).finally(() => setBusy(false)) }}>{busy ? 'Making them…' : 'Make them now'}</button>
    </p>
  )
  return (
    <table className="mv-table plain">
      <thead><tr><th>To-do</th><th>For</th><th>Minutes</th><th>Status</th></tr></thead>
      <tbody>{list.map((x) => <tr key={x.id}><td>{x.action ?? x.title}</td><td>{x.why?.card ?? '—'}</td><td>{x.minutes ?? '—'}</td><td>{x.status ?? '—'}</td></tr>)}</tbody>
    </table>
  )
}

function ArenaView({ a }: { a: ArenaHome | null }) {
  if (!a) return <p className="muted">Arena didn’t answer for this student.</p>
  const lv = Object.entries(a.levels ?? {})
  return (
    <>
      <ul className="mv-flags">
        <li><b>Track</b> <small>{a.goal ?? 'none (no Arena track for this goal)'}</small></li>
        <li><b>Solved alone</b> <small>{a.solo ? `${a.solo.alone} of ${a.solo.tried}` : '—'}</small></li>
        <li><b>Next exam</b> <small>{a.upcoming?.name ? `${a.upcoming.name} in ${a.upcoming.days} days` : 'none set'}</small></li>
      </ul>
      {lv.length ? <ul className="mv-flags">{lv.map(([k, l]) => <li key={k}><b>{k}</b> <small>level {l.level}: {l.why}</small></li>)}</ul> : <p className="muted">No graded rounds yet, so no levels.</p>}
      {a.played.length ? (
        <table className="mv-table plain">
          <thead><tr><th>Round</th><th>Counted</th><th>Result</th></tr></thead>
          <tbody>{a.played.map((r) => <tr key={r.id}><td>{r.title}</td><td>{r.state}</td><td>{r.headline}</td></tr>)}</tbody>
        </table>
      ) : <p className="muted">Nothing played yet.</p>}
    </>
  )
}

