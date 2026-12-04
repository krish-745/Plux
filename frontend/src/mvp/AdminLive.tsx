/**
 * Admin, live: the parts of the console that read the real backend (`/api/admin/*`, prototype/api). Each one says
 * plainly when the backend is off, and the sample-data sections beside them keep working.
 */
import { api, useApi } from '@/base/api'
import { toast } from '@/base/glass'

interface Status {
  llm: { model: string | null }
  engine?: { preset: string; proof_rule: string }
  budget?: Record<string, unknown>
  degraded?: Record<string, unknown>
  failed_jobs?: unknown[]
  students?: { id: string; day: number; version: number }[]
}
interface FlagRow { student_id: string; question_id: string; reason: string | null; note: string | null; status: 'held' | 'cleared' | 'review_only'; created_at: string }
interface FeedbackRow { student_id: string; version: number; verdict: string; reason: string | null; updated_at: string }
interface Call { id: number; call_type: string; model: string; ok: boolean; latency_ms: number | null; input_tokens: number | null; output_tokens: number | null; cost_usd: number | null }

const OFF = <p className="muted">Backend off, so this part is empty. Start it with uvicorn prototype.api.main:app --port 8000.</p>
const short = (v: unknown) => (typeof v === 'object' && v ? Object.entries(v).map(([k, x]) => `${k} ${typeof x === 'object' ? JSON.stringify(x) : String(x)}`).join(', ') : String(v ?? '—'))

/** The header tag: is this page reading the real backend? */
export function LiveTag() {
  const { data } = useApi<Status>('/api/admin/status')
  if (data === undefined) return null
  return <span className="mv-tag" data-live={data ? 'on' : 'off'}>{data ? 'Live backend' : 'Sample data, backend off'}</span>
}

/** System tab: what the backend is running with. */
export function BackendStatus() {
  const { data } = useApi<Status>('/api/admin/status')
  return (
    <section data-req="ADM-06">
      <h2>Backend</h2>
      {data === undefined ? <p className="muted">Loading…</p> : !data ? OFF : (
        <>
          <ul className="mv-flags">
            <li><b>Model</b> <small>{data.llm.model ?? 'none set'}</small></li>
            {data.engine && <li><b>Engine</b> <small>{data.engine.preset}, proof rule {data.engine.proof_rule}</small></li>}
            {data.budget && <li><b>Today’s budget</b> <small>{short(data.budget)}</small></li>}
            {data.degraded && <li><b>Did less than it should (24 h)</b> <small>{short(data.degraded)}</small></li>}
            <li><b>Failed jobs</b> <small>{data.failed_jobs?.length ?? 0}</small></li>
          </ul>
          <table className="mv-table plain">
            <thead><tr><th>Student</th><th>Day</th><th>Plan version</th></tr></thead>
            <tbody>
              {(data.students ?? []).map((s) => <tr key={s.id}><td>{s.id}</td><td>{s.day}</td><td>{s.version}</td></tr>)}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

/** Students tab: flagged questions from the backend, each clearable, and the change feedback students gave. */
export function LiveFlags() {
  const flags = useApi<{ flags: FlagRow[]; held: number }>('/api/admin/flags')
  const fb = useApi<{ summary: Record<string, unknown>; rows: FeedbackRow[] }>('/api/admin/feedback')
  async function clear(q: string) {
    const r = await api<{ ok: boolean }>(`/api/admin/flags/${encodeURIComponent(q)}/clear`, { method: 'POST' })
    if (r?.ok) toast.success(`Cleared ${q}`)
    else toast.error(`Couldn’t clear ${q}`)
    void flags.reload()
  }
  return (
    <>
      <section>
        <h2>Flagged questions{flags.data ? `, ${flags.data.held} held` : ''}</h2>
        {flags.data === undefined ? <p className="muted">Loading…</p> : !flags.data ? OFF : flags.data.flags.length === 0 ? <p className="muted">No student has flagged a question.</p> : (
          <ul className="mv-flags">
            {flags.data.flags.map((f) => (
              <li key={`${f.student_id}-${f.question_id}`}>
                <b>{f.question_id}</b> <small>{[f.reason, f.note, f.student_id, f.status.replace('_', ' ')].filter(Boolean).join(' · ')}</small>{' '}
                {f.status !== 'cleared' && <button className="pill small" onClick={() => void clear(f.question_id)}>Clear</button>}
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h2>Change feedback</h2>
        {fb.data === undefined ? <p className="muted">Loading…</p> : !fb.data ? OFF : (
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

/** Eval lab tab: the newest real model calls. */
export function RecentCalls() {
  const { data, reload } = useApi<Call[]>('/api/admin/lab/calls?limit=30')
  const recent = data ? [...data].reverse() : []
  return (
    <section>
      <h2>Recent model calls</h2>
      {data === undefined ? <p className="muted">Loading…</p> : !data ? OFF : (
        <>
          <button className="pill small" onClick={() => void reload()}>Refresh</button>
          <table className="mv-table plain">
            <thead><tr><th>Call</th><th>Model</th><th>Ok</th><th>ms</th><th>Tokens in/out</th><th>$</th></tr></thead>
            <tbody>
              {recent.map((c) => (
                <tr key={c.id}><td>{c.call_type}</td><td>{c.model}</td><td>{c.ok ? 'yes' : 'no'}</td><td>{c.latency_ms ?? '—'}</td><td>{c.input_tokens ?? 0}/{c.output_tokens ?? 0}</td><td>{c.cost_usd?.toFixed(4) ?? '—'}</td></tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

/** ADM-05 on the backend: back to the seed. Returns a line for the page, or null when the backend is off. */
export async function resetBackend(): Promise<string | null> {
  const r = await api<Record<string, unknown>>('/api/admin/reset', { method: 'POST' })
  return r ? 'The backend is back to the seed too.' : null
}
