'use client'
import { useCallback, useEffect, useState } from 'react'
import { ApiError, api } from '@/api/client'
import { placeHref } from '@/base/places'
import { deleteRow, listRows, saveRow, type Row } from '@/riffs/notebook/v1/api'
import { LEVELS } from '@/riffs/arena/v1/data'

/* Dev tools: Plan, Arena and Notebook data for one student. Plan: weeks of simulated practice that can be undone (the
   live sim puts answers, plan versions and the clock back). Arena: set a level per axis as one counted run, or clear
   the runs dev tools made. Notebook: list, add and delete blocks through the notebook's own routes.
   Development only: mounted by DevStudent. */

const enc = encodeURIComponent
type Goal = keyof typeof LEVELS

function why(e: unknown) {
  if (e instanceof ApiError) {
    try { return `${e.status}: ${JSON.stringify(JSON.parse(e.body).detail ?? e.body)}` } catch { return `${e.status}: ${e.body.slice(0, 200)}` }
  }
  return String(e)
}

function textOf(r: Row) {
  const c = (r as unknown as { content?: Record<string, unknown> }).content ?? {}
  return String(c.text ?? c.what ?? c.title ?? r.kind).slice(0, 60)
}

export default function DevPages({ sid, btn, field }: { sid: string; btn: React.CSSProperties; field: React.CSSProperties }) {
  const s = enc(sid)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [goal, setGoal] = useState<Goal>('backend')
  const [levels, setLevels] = useState<Record<string, number>>({})
  const [form, setForm] = useState<Record<string, number>>({})
  const [rows, setRows] = useState<Row[] | null>(null)
  const [note, setNote] = useState('A note from dev tools')
  const [weeks, setWeeks] = useState(1)

  const refresh = useCallback(async () => {
    const [a, n] = await Promise.all([
      api<{ goal_id?: string; goal?: string; levels?: Record<string, { level: number }> }>(`/api/students/${s}/arena`).catch(() => null),
      listRows(sid).catch(() => null)
    ])
    const g = (a?.goal && a.goal in LEVELS ? a.goal : 'backend') as Goal
    setGoal(g)
    const lv = Object.fromEntries(Object.entries(a?.levels ?? {}).map(([k, v]) => [k, v.level]))
    setLevels(lv)
    setForm(Object.fromEntries(Object.keys(LEVELS[g]).map((k) => [k, lv[k] ?? 0])))
    setRows(n)
  }, [s, sid])

  useEffect(() => { if (sid) refresh() }, [sid, refresh])

  const run = async (label: string, f: () => Promise<unknown>) => {
    setBusy(true)
    setMsg('')
    try {
      await f()
      setMsg(`${label}. Reload the page to see it.`)
    } catch (e) {
      setMsg(`${label} failed: ${why(e)}`)
    } finally {
      await refresh()
      setBusy(false)
    }
  }

  const row: React.CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 4, alignItems: 'center' }
  const link = (url: string, label: string) => <a href={`${url}?sid=${s}`} style={{ ...btn, textDecoration: 'none' }}>{label}</a>

  return (
    <>
      <details>
        <summary style={{ cursor: 'pointer' }}>Plan data</summary>
        <div style={{ display: 'grid', gap: 6, marginTop: 6 }}>
          <div style={row}>
            <span>Live sim</span>
            <select style={{ ...field, width: 70 }} value={weeks} onChange={(e) => setWeeks(Number(e.target.value))}>
              {[1, 2, 4, 8].map((w) => <option key={w} value={w}>{w} wk</option>)}
            </select>
            {(['strong', 'mixed', 'weak'] as const).map((p) => (
              <button key={p} type="button" style={btn} disabled={busy}
                onClick={() => run(`Simulated ${weeks} ${p} week${weeks > 1 ? 's' : ''}`, () => api(`/api/admin/live/${s}`, { method: 'POST', json: { weeks, pattern: p } }))}>{p}</button>
            ))}
          </div>
          <div style={row}>
            <button type="button" style={btn} disabled={busy} onClick={() => run('Undid the last sim (answers, plan versions and clock put back)', () => api(`/api/admin/live/${s}/undo`, { method: 'POST', json: {} }))}>Undo last sim</button>
            {link(placeHref('map'), 'Open Plan')}
          </div>
        </div>
      </details>

      <details>
        <summary style={{ cursor: 'pointer' }}>Arena data</summary>
        <div style={{ display: 'grid', gap: 6, marginTop: 6 }}>
          <div style={{ opacity: 0.8 }}>Goal track: {goal}. Now: {Object.keys(LEVELS[goal]).map((k) => `${k} ${levels[k] ?? 0}`).join(' · ')}</div>
          {Object.keys(LEVELS[goal]).map((k) => (
            <label key={k} style={{ display: 'grid', gridTemplateColumns: '120px 1fr 20px', alignItems: 'center', gap: 6 }}>
              {k}
              <input type="range" min={0} max={4} value={form[k] ?? 0} onChange={(e) => setForm({ ...form, [k]: Number(e.target.value) })} />
              <span>{form[k] ?? 0}</span>
            </label>
          ))}
          <div style={row}>
            <button type="button" style={btn} disabled={busy} onClick={() => run('Set Arena levels', () => api(`/api/admin/students/${s}/dev/arena-run`, { method: 'POST', json: { axes: form } }))}>Set levels</button>
            <button type="button" style={btn} disabled={busy} onClick={() => run('Cleared dev runs', () => api(`/api/admin/students/${s}/dev/arena-runs`, { method: 'DELETE' }))}>Clear dev runs</button>
            {link(placeHref('arena'), 'Open Arena')}
          </div>
        </div>
      </details>

      <details>
        <summary style={{ cursor: 'pointer' }}>Notebook data ({rows ? rows.length : '…'} blocks)</summary>
        <div style={{ display: 'grid', gap: 6, marginTop: 6 }}>
          <div style={row}>
            <input style={{ ...field, flex: 1, minWidth: 120 }} value={note} onChange={(e) => setNote(e.target.value)} />
            <button type="button" style={btn} disabled={busy || !note.trim()}
              onClick={() => run('Added a note', () => saveRow({ kind: 'text', author: 'student', source_id: null, skill_id: null, content: { text: note } }, sid))}>Add</button>
          </div>
          {(rows ?? []).slice(0, 12).map((r) => (
            <div key={r.block_id} style={row}>
              <span style={{ flex: 1, opacity: 0.85 }}>{r.kind}: {textOf(r)}</span>
              <button type="button" style={btn} disabled={busy} aria-label="Delete this block" onClick={() => run('Deleted a block', () => deleteRow(r.block_id, sid))}>×</button>
            </div>
          ))}
          <div style={row}>{link(placeHref('notebook'), 'Open Notebook')}</div>
        </div>
      </details>

      {msg && <div style={{ color: msg.includes('failed') ? '#f8b4b4' : '#b4f8c8', whiteSpace: 'pre-wrap' }}>{msg}</div>}
    </>
  )
}
