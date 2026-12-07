/**
 * Admin, the edit log: every saved edit (GET /api/admin/edits: what, before → after, the plans it re-checked and
 * changed) and the feed of what just happened (GET /api/admin/feed: edits, new plan versions, student actions).
 */
import { useEffect, useState } from 'react'
import { get } from '@/api/client'
import { errorText } from './adminApi'
import './admin-demo.css'

interface EditRow { id: number; at: string; source: string; kind: string; target: string; what: string; status: string; message: string | null; students_checked: number; students_replanned: number; replans?: { student?: string; status?: string; version?: number }[] }
interface FeedItem { seq: number; kind: string; student: string | null; at: string; text: string; version?: number }
type Got = { edits: { rows: EditRow[]; line?: string; empty?: string | null }; feed: { items: FeedItem[]; line?: string; empty?: string | null } }

const when = (iso: string) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? iso : d.toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }

export default function AdminEdits() {
  const [got, setGot] = useState<Got | null>(null)
  const [err, setErr] = useState('')
  const load = () => {
    setErr('')
    Promise.all([get<Got['edits']>('/api/admin/edits?limit=100'), get<Got['feed']>('/api/admin/feed')])
      .then(([edits, feed]) => setGot({ edits, feed }), (e) => setErr(errorText(e)))
  }
  useEffect(load, [])
  return (
    <>
      <header className="at-head">
        <div><h2>Edit log</h2><p>Every saved edit, what it changed and which plans it re-planned, then the feed of what happened after.</p></div>
        <button type="button" className="pill small" onClick={load}>Refresh</button>
      </header>
      {err ? <p className="muted" role="alert">{err}</p> : !got ? <p className="adm-think" role="status"><i aria-hidden="true" />Reading the edit log</p> : <>
        <section className="adm-edits" aria-labelledby="adm-edits-h">
          <h2 id="adm-edits-h">Edits</h2>
          {got.edits.line && <p className="muted">{got.edits.line}</p>}
          {got.edits.rows.length === 0 ? <p className="muted">{got.edits.empty ?? 'No edits yet.'}</p> : (
            <table className="mv-table plain">
              <thead><tr><th>When</th><th>What</th><th>From</th><th>Plans</th></tr></thead>
              <tbody>
                {got.edits.rows.map((r) => (
                  <tr key={r.id}>
                    <td>{when(r.at)}</td>
                    <td>{r.what}{r.message && !r.what.includes(r.message) ? <><br /><small>{r.message}</small></> : null}</td>
                    <td>{r.source}, {r.kind}</td>
                    <td>{r.students_replanned} of {r.students_checked} re-planned{r.replans?.length ? <><br /><small>{r.replans.slice(0, 4).map((x) => `${x.student} ${x.status}${x.version != null ? ` v${x.version}` : ''}`).join(', ')}{r.replans.length > 4 ? ` and ${r.replans.length - 4} more` : ''}</small></> : null}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        <section className="adm-edits" aria-labelledby="adm-feed-h">
          <h2 id="adm-feed-h">What just happened</h2>
          {got.feed.items.length === 0 ? <p className="muted">{got.feed.empty ?? 'Nothing yet.'}</p> : (
            <table className="mv-table plain">
              <thead><tr><th>When</th><th>Student</th><th>What</th></tr></thead>
              <tbody>{got.feed.items.map((x) => <tr key={x.seq}><td>{when(x.at)}</td><td>{x.student ?? '—'}</td><td>{x.text}</td></tr>)}</tbody>
            </table>
          )}
        </section>
      </>}
    </>
  )
}
