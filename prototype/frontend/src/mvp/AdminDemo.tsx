/**
 * Admin, decision 3: the demo control room. A rail holds the three demo students (each with a way into their app),
 * every other student behind a search, and the reset. The picked student's page leads with Adobe's cases
 * (AdminCases.tsx); their Plan, To-dos and Arena wait behind one disclosure. All live; the calls are in adminDemoApi.ts.
 */
import { useEffect, useMemo, useState } from 'react'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { get } from '@/api/client'
import { errorText } from './adminApi'
import { resetBackend } from './AdminLive'
import { arenaHome, makeTodos, snapshot, todos, type ArenaHome, type Snapshot, type Todos } from './adminDemoApi'
import { Cases } from './AdminCases'
import './admin-demo.css'

export interface DemoCard { id: string; label: string }

/** The student app a demo card opens: Today, as that student. */
export const appHref = (id: string) => `/today?sid=${encodeURIComponent(id)}`

/** 'B.Tech Computer Science and Engineering year 2 · 8 h/week · goal: Product or founder' → its parts. */
export function labelParts(label: string) {
  const goal = /goal:\s*(.*)$/.exec(label)?.[1]?.trim()
  const programme = label.split(' · ')[0]?.trim() ?? ''
  return { programme, goal }
}

function OpenApp({ id }: { id: string }) {
  return (
    <Tooltip delay={200}>
      <TooltipTrigger render={<a href={appHref(id)} target="_blank" rel="noopener" />} className="adm-open" aria-label={`Open ${id}’s app in a new tab`}>
        <Icon name="arrow" size={15} />
      </TooltipTrigger>
      <TooltipContent className="ui-tip" sideOffset={8}>Open {id}’s app</TooltipContent>
    </Tooltip>
  )
}

/** The rail: the three in the demo, then everyone else behind a search, then the reset. */
export function DemoRail({ cards, others, sel, onPick, onReset }: { cards: DemoCard[]; others: DemoCard[]; sel: string; onPick: (id: string) => void; onReset?: () => void }) {
  const [q, setQ] = useState('')
  const found = useMemo(() => {
    const s = q.trim().toLowerCase()
    return s ? others.filter((o) => o.id.toLowerCase().includes(s) || o.label.toLowerCase().includes(s)).slice(0, 12) : []
  }, [q, others])
  const outside = !cards.some((c) => c.id === sel) && others.find((o) => o.id === sel)
  return (
    <aside className="adm-rail" aria-label="Students">
      <section aria-labelledby="adm-demo-h">
        <h2 id="adm-demo-h" className="adm-rail-h">In the demo</h2>
        <ul className="adm-people">
          {cards.map((c) => <Person key={c.id} c={c} on={sel === c.id} onPick={onPick} />)}
          {outside && <Person c={outside} on onPick={onPick} />}
        </ul>
      </section>
      <details className="adm-more">
        <summary>Another student <span className="adm-count">{others.length}</span></summary>
        <label className="ui-field">
          <span className="tw:sr-only">Find a student</span>
          <input className="ui-input" type="search" value={q} placeholder="Id, programme or goal" aria-label="Find a student" onChange={(e) => setQ(e.target.value)} />
        </label>
        {q.trim() && (found.length ? (
          <ul className="adm-people adm-found">{found.map((c) => <Person key={c.id} c={c} on={sel === c.id} onPick={onPick} />)}</ul>
        ) : <p className="ui-hint">No student matches “{q.trim()}”.</p>)}
      </details>
      <ResetEveryone onDone={onReset} />
    </aside>
  )
}

function Person({ c, on, onPick }: { c: DemoCard; on: boolean; onPick: (id: string) => void }) {
  const { programme, goal } = labelParts(c.label)
  return (
    <li className={cx('adm-person', on && 'on')}>
      <button type="button" className="adm-person-pick" aria-pressed={on} onClick={() => onPick(c.id)}>
        <b>{c.id}</b>
        <span>{c.label ? <>{goal ?? '—'}<small>{programme}</small></> : 'Loading…'}</span>
      </button>
      <OpenApp id={c.id} />
    </li>
  )
}

/** Everyone back to the seed. The backend replays the demo history (a few minutes), so the wait counts up. */
function ResetEveryone({ onDone }: { onDone?: () => void }) {
  const [t0, setT0] = useState<number | null>(null)
  const [now, setNow] = useState(0)
  const [sure, setSure] = useState(false)
  useEffect(() => {
    if (t0 == null) return
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [t0])
  const go = async () => {
    setSure(false); setT0(Date.now()); setNow(Date.now())
    onDone?.()
    let r = await resetBackend()
    /* A busy reset can outlast the /api proxy (180 s) and the call hangs up while the backend carries on. Then the
       edit log is asked every 5 s for 10 minutes; empty means the seed is back. */
    if (!r.ok && /off or crashed/.test(r.line)) {
      for (let i = 0; i < 120 && !r.ok; i++) {
        await new Promise((ok) => setTimeout(ok, 5000))
        r = await get<{ rows?: unknown[] }>('/api/admin/edits?limit=1').then((e) => ({ ok: !e.rows?.length, line: 'The backend is back to the seed too.' }), () => r)
      }
    }
    setT0(null)
    if (r.ok) { toast.success('Back to the seed', { description: r.line }); location.reload() } else toast.error('The backend did not reset', { description: r.line })
  }
  const secs = t0 == null ? 0 : Math.round((now - t0) / 1000)
  return (
    <section className="adm-reset" aria-labelledby="adm-reset-h">
      <h2 id="adm-reset-h" className="adm-rail-h">Reset</h2>
      {t0 != null ? <p className="ui-status" data-state="working" role="status">Resetting, {secs < 60 ? `${secs} s` : `${Math.floor(secs / 60)} min ${secs % 60} s`} of about 5 min</p>
        : sure ? (
          <>
            <p className="ui-hint">Every student, plan, card and answer goes back to the seed, and the two demo weeks replay. About 5 minutes.</p>
            <div className="adm-stage-row">
              <button type="button" className="pill small danger" onClick={() => void go()}>Yes, reset everyone</button>
              <button type="button" className="pill small ghosted" onClick={() => setSure(false)}>Cancel</button>
            </div>
          </>
        ) : <button type="button" className="pill small ghosted" onClick={() => setSure(true)}>Reset everyone to the seed</button>}
    </section>
  )
}

type View = 'plan' | 'todos' | 'arena'
const VIEWS: { id: View; t: string }[] = [{ id: 'plan', t: 'Plan' }, { id: 'todos', t: 'To-dos' }, { id: 'arena', t: 'Arena' }]
type Got = { snap: Snapshot; todos: Todos; arena: ArenaHome | null }

/** The picked student: who they are, the cases, and what the planner holds behind one disclosure. */
export function StudentPanel({ sid, label }: { sid: string; label?: string }) {
  const [got, setGot] = useState<Got | null>(null)
  const [err, setErr] = useState('')
  const [view, setView] = useState<View>('plan')
  const load = async () => {
    setErr('')
    try {
      const [snap, td, ar] = await Promise.all([snapshot(sid), todos(sid), arenaHome(sid).catch(() => null)])
      setGot({ snap, todos: td, arena: ar })
    } catch (e) { setErr(errorText(e)) }
  }
  useEffect(() => { setGot(null); void load() }, [sid]) // eslint-disable-line react-hooks/exhaustive-deps
  const { programme, goal } = labelParts(label ?? '')
  const s = got?.snap
  return (
    <section className="adm-stu" aria-labelledby="adm-stu-h">
      <header className="adm-stu-h">
        <div className="adm-stu-who">
          <h2 id="adm-stu-h">{sid}</h2>
          {programme && <p className="muted">{programme}</p>}
        </div>
        {s && (
          <dl className="adm-facts">
            <div><dt>Goal</dt><dd>{s.readiness?.goal ?? goal ?? s.plan.goal_id ?? '—'}</dd></div>
            <div><dt>Week</dt><dd>{s.weekly_hours ?? '—'} h</dd></div>
            <div><dt>CGPA</dt><dd>{s.plan.standing?.cpi ?? 'not given'}</dd></div>
            <div><dt>Plan</dt><dd>v{s.version}</dd></div>
          </dl>
        )}
      </header>
      {err ? <p className="ui-status" data-state="failed" role="alert">{err} <button type="button" className="pill small" onClick={() => void load()}>Retry</button></p>
        : !got ? <p className="ui-status" data-state="working" role="status">Reading {sid}’s plan, to-dos and Arena</p>
        : <>
          <Cases sid={sid} before={got.snap} onSaved={(snap) => setGot({ ...got, snap })} />
          <details className="adm-more adm-holds">
            <summary>What the planner holds for {sid} now</summary>
            <div className="adm-seg" role="tablist" aria-label={`${sid}’s views`}>
              {VIEWS.map((v) => (
                <button key={v.id} type="button" role="tab" aria-selected={view === v.id} className={cx('adm-seg-item', view === v.id && 'on')} onClick={() => setView(v.id)}>{v.t}</button>
              ))}
            </div>
            <div role="tabpanel" className="adm-stu-body">
              {view === 'plan' && <PlanView s={got.snap} />}
              {view === 'todos' && <TodosView sid={sid} t={got.todos} onMade={(t) => setGot({ ...got, todos: t })} />}
              {view === 'arena' && <ArenaView a={got.arena} />}
            </div>
          </details>
        </>}
    </section>
  )
}

function PlanView({ s }: { s: Snapshot }) {
  const sems = Object.entries(s.plan.semesters ?? {}).sort(([a], [b]) => Number(a) - Number(b))
  const st = s.plan.standing
  return (
    <>
      <dl className="adm-facts adm-facts-wide">
        <div><dt>Goal</dt><dd>{s.readiness?.goal ?? s.plan.goal_id ?? '—'}{s.readiness?.topics != null ? `, ${s.readiness.proven ?? 0} of ${s.readiness.topics} topics proven` : ''}</dd></div>
        <div><dt>This week</dt><dd>{s.plan.week?.minutes ?? 0} of {s.plan.week?.budget_minutes ?? 0} min, {s.plan.week?.blocks?.length ?? 0} blocks</dd></div>
        <div><dt>Standing</dt><dd>{st ? `CGPA ${st.cpi ?? 'not given'}, ${st.level ?? '—'}${st.line != null ? ` (line ${st.line})` : ''}` : '—'}</dd></div>
      </dl>
      <table className="mv-table plain adm-sems">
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
    <div className="adm-stage-row">
      <p className="muted">No to-dos yet. Today makes them when {sid} opens it.</p>
      <button type="button" className="pill small" disabled={busy} onClick={() => { setBusy(true); makeTodos(sid).then(onMade, (e) => toast.error(errorText(e))).finally(() => setBusy(false)) }}>{busy ? 'Making them…' : 'Make them now'}</button>
    </div>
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
      <dl className="adm-facts adm-facts-wide">
        <div><dt>Track</dt><dd>{a.goal ?? 'none (no Arena track for this goal)'}</dd></div>
        <div><dt>Solved alone</dt><dd>{a.solo ? `${a.solo.alone} of ${a.solo.tried}` : '—'}</dd></div>
        <div><dt>Next exam</dt><dd>{a.upcoming?.name ? `${a.upcoming.name} in ${a.upcoming.days} days` : 'none set'}</dd></div>
      </dl>
      {lv.length ? <dl className="adm-facts adm-facts-wide">{lv.map(([k, l]) => <div key={k}><dt>{k}</dt><dd>level {l.level}: {l.why}</dd></div>)}</dl> : <p className="muted">No graded rounds yet, so no levels.</p>}
      {a.played.length ? (
        <table className="mv-table plain">
          <thead><tr><th>Round</th><th>Counted</th><th>Result</th></tr></thead>
          <tbody>{a.played.map((r) => <tr key={r.id}><td>{r.title}</td><td>{r.state}</td><td>{r.headline}</td></tr>)}</tbody>
        </table>
      ) : <p className="muted">Nothing played yet.</p>}
    </>
  )
}
