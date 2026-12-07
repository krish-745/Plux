/**
 * Admin, live: the parts of the console that read the real backend (`/api/admin/*`, prototype/api), all through
 * adminApi.ts (the shared client). Each part says plainly when the backend is off or refused, and the sample-data
 * sections beside them keep working.
 */
import { useEffect, useState } from 'react'
import { hideUnbuilt } from '@/base/demoFlags'
import { toast } from '@/base/glass'
import {
  clearFlag, deleteScenario, errorText, feedback, flags, recentCalls, reset, rowStats, scenario, scenarios, simPersonas, startScenario, status, useLive,
  type Live, type RowStats, type Scenario
} from './adminApi'

const short = (v: unknown) => (typeof v === 'object' && v ? Object.entries(v).map(([k, x]) => `${k} ${typeof x === 'object' ? JSON.stringify(x) : String(x)}`).join(', ') : String(v ?? '—'))
/** Loading, or the error line; null once there is data. */
function Wait({ v }: { v: Live<unknown> }) {
  if (v.state === 'loading') return <p className="muted">Loading…</p>
  if (v.state === 'error') return <p className="muted" role="alert">{v.error}</p>
  return null
}

/** The header tag: is this page reading the real backend? */
export function LiveTag() {
  const s = useLive(status)
  if (s.state === 'loading' || (hideUnbuilt && s.state !== 'ok')) return null // demo build: the students below are live even when this one route fails
  return <span className="mv-tag" data-live={s.state === 'ok' ? 'on' : 'off'}>{s.state === 'ok' ? 'Live backend' : s.error.startsWith('Backend off') ? 'Sample data, backend off' : 'Backend status failed'}</span>
}

/** System tab: what the backend is running with. */
export function BackendStatus() {
  const s = useLive(status)
  return (
    <section data-req="ADM-06">
      <h2>Backend</h2>
      {s.state !== 'ok' ? <Wait v={s} /> : (
        <>
          <ul className="mv-flags">
            <li><b>Model</b> <small>{s.data.llm.model ?? 'none set'}</small></li>
            {s.data.engine && <li><b>Engine</b> <small>{s.data.engine.preset}, proof rule {s.data.engine.proof_rule}</small></li>}
            {s.data.budget && <li><b>Today’s budget</b> <small>{short(s.data.budget)}</small></li>}
            {s.data.degraded && <li><b>Did less than it should (24 h)</b> <small>{short(s.data.degraded)}</small></li>}
            <li><b>Failed jobs</b> <small>{s.data.failed_jobs?.length ?? 0}</small></li>
          </ul>
          <table className="mv-table plain">
            <thead><tr><th>Student</th><th>Day</th><th>Plan version</th></tr></thead>
            <tbody>
              {(s.data.students ?? []).map((x) => <tr key={x.id}><td>{x.id}</td><td>{x.day}</td><td>{x.version}</td></tr>)}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

/** Clear a flagged question. Resolves to the toast line on a 2xx, throws the error line otherwise. */
export async function clearOne(q: string): Promise<string> {
  let r: { ok: boolean }
  try { r = await clearFlag(q) } catch (e) { throw new Error(`Couldn’t clear ${q}. ${errorText(e)}`) }
  if (!r.ok) throw new Error(`Couldn’t clear ${q}. The backend said it didn’t.`)
  return `Cleared ${q}`
}

/** Students tab: flagged questions from the backend, each clearable, and the change feedback students gave. */
export function LiveFlags() {
  const f = useLive(flags)
  const fb = useLive(feedback)
  const [busy, setBusy] = useState('')
  async function clear(q: string) {
    setBusy(q)
    try { toast.success(await clearOne(q)) } catch (e) { toast.error((e as Error).message) }
    setBusy('')
    await f.reload()
  }
  return (
    <>
      <section>
        <h2>Flagged questions{f.state === 'ok' ? `, ${f.data.held} held` : ''}</h2>
        {f.state !== 'ok' ? <Wait v={f} /> : f.data.flags.length === 0 ? <p className="muted">No student has flagged a question.</p> : (
          <ul className="mv-flags">
            {f.data.flags.map((x) => (
              <li key={`${x.student_id}-${x.question_id}`}>
                <b>{x.question_id}</b> <small>{[x.reason, x.note, x.student_id, x.status.replace('_', ' ')].filter(Boolean).join(' · ')}</small>{' '}
                {x.status !== 'cleared' && <button className="pill small" title="Clears it for every student who flagged it" disabled={busy === x.question_id} onClick={() => void clear(x.question_id)}>Clear</button>}
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h2>Change feedback</h2>
        {fb.state !== 'ok' ? <Wait v={fb} /> : (
          <>
            <p className="muted">{short(fb.data.summary)}</p>
            <ul className="mv-flags">
              {fb.data.rows.slice(0, 20).map((r) => (
                <li key={`${r.student_id}-${r.version}`}><b>{r.verdict}</b> <small>{r.student_id} · v{r.version}{r.reason ? ` · ${r.reason}` : ''}</small></li>
              ))}
            </ul>
          </>
        )}
      </section>
    </>
  )
}

/** Eval lab tab: the newest 30 model calls. C47: the list route still sends each call's full prompt and reply; the
 *  lab.py patch (newest first, no prompts in the list) is in the ADMIN report. */
export function RecentCalls() {
  const c = useLive(() => recentCalls(30))
  return (
    <section>
      <h2>Newest 30 model calls</h2>
      <p className="adm-sample" role="note">The list route still sends each call’s full prompt and reply; this table shows only the numbers.</p>
      {c.state !== 'ok' ? <Wait v={c} /> : (
        <>
          <button className="pill small" onClick={() => void c.reload()}>Refresh</button>
          {c.data.length === 0 ? <p className="muted">No model calls yet.</p> : (
            <table className="mv-table plain">
              <thead><tr><th>Call</th><th>Model</th><th>Ok</th><th>ms</th><th>Tokens in/out</th><th>$</th></tr></thead>
              <tbody>
                {c.data.map((x) => (
                  <tr key={x.id}><td>{x.call_type}</td><td>{x.model}</td><td>{x.ok ? 'yes' : 'no'}</td><td>{x.latency_ms ?? '—'}</td><td>{x.input_tokens ?? 0}/{x.output_tokens ?? 0}</td><td>{x.cost_usd?.toFixed(4) ?? '—'}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  )
}

/** ADM-05 on the backend: back to the seed. Says what happened, never claims a reset the backend refused. */
export async function resetBackend(): Promise<{ ok: boolean; line: string }> {
  try {
    await reset()
    return { ok: true, line: 'The backend is back to the seed too.' }
  } catch (e) {
    return { ok: false, line: `The backend did not reset. ${errorText(e)}` }
  }
}

/** Readiness and plan-change cells for one live student row. Loads itself when `auto`, else on a tap (each costs
 *  about half a second on the backend, so 130 rows don't all load at once). */
export function LiveRowStats({ id, auto }: { id: string; auto: boolean }) {
  const [v, setV] = useState<Live<RowStats> | null>(null)
  async function load() {
    setV({ state: 'loading' })
    try { setV({ state: 'ok', data: await rowStats(id) }) } catch (e) { setV({ state: 'error', error: errorText(e) }) }
  }
  useEffect(() => { if (auto && !v) void load() }, [auto]) // eslint-disable-line react-hooks/exhaustive-deps
  if (!v) return <><td><button className="pill small" onClick={() => void load()}>Load</button></td><td>—</td></>
  if (v.state === 'loading') return <><td>…</td><td>…</td></>
  if (v.state === 'error') return <><td colSpan={2}><small role="alert">{v.error}</small></td></>
  return <><td>{v.data.readiness === null ? <small>No topic map</small> : `${v.data.readiness}%`}</td><td>{v.data.changes}</td></>
}

/** ADM-04 live: run the selected student forward on throwaway copies (`/api/admin/time`). The student is never
 *  touched; copies stay until the scenario is deleted, and the backend keeps five scenarios at most. */
export function LiveTimeMachine({ sid }: { sid: string }) {
  const ps = useLive(simPersonas)
  const list = useLive(scenarios)
  const [persona, setPersona] = useState('as_profile')
  const [days, setDays] = useState(14)
  const [run, setRun] = useState<Scenario | null>(null)
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)
  const [polls, setPolls] = useState(0)
  useEffect(() => {
    if (!run || run.state !== 'running' && run.state !== 'queued') return
    /* A failed poll says so and tries again (every 1.5 s, then every 5 s), so the status never sticks at "running". */
    const t = setTimeout(() => {
      scenario(run.id).then((r) => { setMsg(''); setRun(r) }, (e) => { setMsg(`Couldn’t check the run, trying again. ${errorText(e)}`); setPolls((n) => n + 1) })
    }, polls ? 5000 : 1500)
    return () => clearTimeout(t)
  }, [run, polls])
  useEffect(() => { if (run && run.state !== 'running' && run.state !== 'queued') void list.reload() }, [run?.state]) // eslint-disable-line react-hooks/exhaustive-deps
  async function start() {
    setBusy(true)
    setMsg('')
    try { setRun(await startScenario(sid, persona, days)) } catch (e) { setMsg(`Didn’t start. ${errorText(e)}`) }
    setBusy(false)
    void list.reload()
  }
  async function drop(id: string) {
    try {
      const r = await deleteScenario(id)
      setMsg(r.line)
      if (run?.id === id) setRun(null)
    } catch (e) { setMsg(`Didn’t delete ${id}. ${errorText(e)}`) }
    void list.reload()
  }
  return (
    <div className="adm-clock" data-req="ADM-04">
      <p className="muted">On the backend, for {sid}: simulated copies study forward; the student’s own record stays as it is.</p>
      <div className="mv-row">
        <select aria-label="Simulated behaviour" value={persona} onChange={(e) => setPersona(e.target.value)}>
          {ps.state === 'ok' ? ps.data.personas.map((p) => <option key={p.id} value={p.id} title={p.plain}>{p.name}</option>) : <option value="as_profile">As profile</option>}
        </select>
        <input type="number" min={1} max={60} value={days} aria-label="Days" onChange={(e) => setDays(Math.min(60, Math.max(1, Number(e.target.value) || 1)))} />
        <button className="pill small" disabled={busy || !sid} onClick={() => void start()}>Run {days} days</button>
      </div>
      {run && <p role="status">{run.line ?? run.state}{run.error ? ` ${run.error}` : ''}</p>}
      {msg && <p role="alert">{msg}</p>}
      {list.state !== 'ok' ? <Wait v={list} /> : list.data.scenarios.length > 0 && (
        <ul className="mv-flags">
          {list.data.scenarios.map((s) => (
            <li key={s.id}><b>{s.id}</b> <small>{s.line ?? s.state}</small>{' '}
              {s.state !== 'running' && <button className="pill small" onClick={() => void drop(s.id)}>Delete</button>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
