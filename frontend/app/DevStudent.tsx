'use client'
import { useCallback, useEffect, useState } from 'react'
import { ApiError, ONBOARDING_HREF, api, sid as currentSid } from '@/api/client'
import DevToday from './DevToday'
import DevPages from './DevPages'
import { setDevScenarios, useDevScenarios } from './devTools'
import { placeHref } from '@/base/places'

/* Dev tools: the student the integration flow runs as. Walk the flow (onboarding → today → plan → notebook → you →
   arena) as them, edit what onboarding set (goal, hours, CGPA, credit headroom), or delete them so onboarding starts
   from nothing. Development only: mounted by DevFeedback, which the production build drops. */

const FLOW = [
  ['Onboarding', ONBOARDING_HREF],
  ['Today', placeHref('today')],
  ['Plan', placeHref('map')],
  ['Notebook', placeHref('notebook')],
  ['You', placeHref('you')],
  ['Arena', placeHref('arena')]
] as const

interface Profile { goal_id?: string; weekly_hours_available?: number; cgpa?: number; next_sem_credit_headroom?: number; [k: string]: unknown }
interface Onb { student_id: string; seed: boolean; draft_id: string | null; facts: Record<string, unknown> | null; finished_at: string | null; profile: Profile | null }

const enc = encodeURIComponent

function forgetLocal() {
  try {
    localStorage.removeItem('funda.sid')
    localStorage.removeItem('funda-student-id')
  } catch {}
}

function why(e: unknown) {
  if (e instanceof ApiError) {
    try { return `${e.status}: ${JSON.parse(e.body).detail ?? e.body}` } catch { return `${e.status}: ${e.body.slice(0, 200)}` }
  }
  return String(e)
}

export default function DevStudent() {
  const [open, setOpen] = useState(false)
  const scenarios = useDevScenarios()
  const [sid, setSid] = useState('')
  const [data, setData] = useState<Onb | null>(null)
  const [msg, setMsg] = useState('')
  const [form, setForm] = useState({ goal_id: '', hours: '', cgpa: '', headroom: '' })
  const [busy, setBusy] = useState(false)

  const load = useCallback(async (id: string) => {
    setMsg('')
    setData(null)
    try {
      const d = await api<Onb>(`/api/admin/students/${enc(id)}/onboarding`)
      setData(d)
      const p = d.profile ?? {}
      setForm({ goal_id: String(p.goal_id ?? ''), hours: String(p.weekly_hours_available ?? ''), cgpa: String(p.cgpa ?? ''), headroom: String(p.next_sem_credit_headroom ?? '') })
    } catch (e) {
      setMsg(why(e))
    }
  }, [])

  useEffect(() => {
    if (!open) return
    const id = currentSid()
    setSid(id)
    load(id)
  }, [open, load])

  /* Switch the whole app: save the id, and reload so the page on screen reads as them too. A ?sid= in the URL beats
     the saved id (api/client.ts sid()), so it is rewritten to the new one rather than left pointing at the old. */
  const use = (id: string) => {
    try { localStorage.setItem('funda.sid', id) } catch {}
    setSid(id)
    const u = new URL(window.location.href)
    if (u.searchParams.has('sid')) { u.searchParams.set('sid', id); window.location.replace(u.toString()) }
    else window.location.reload()
  }

  const save = async () => {
    if (!data?.profile) return
    setBusy(true)
    const p = data.profile
    const done: string[] = []
    try {
      if (form.goal_id && form.goal_id !== String(p.goal_id ?? '')) {
        await api(`/api/students/${enc(sid)}/goal`, { method: 'POST', json: { goal_id: form.goal_id } })
        done.push('goal')
      }
      if (form.hours && Number(form.hours) !== p.weekly_hours_available) {
        await api(`/api/students/${enc(sid)}/profile`, { method: 'POST', json: { hours_per_week: Number(form.hours) } })
        done.push('hours')
      }
      const rest: Record<string, number> = {}
      if (form.cgpa && Number(form.cgpa) !== p.cgpa) rest.cgpa = Number(form.cgpa)
      if (form.headroom && Number(form.headroom) !== p.next_sem_credit_headroom) rest.credit_headroom = Number(form.headroom)
      if (Object.keys(rest).length) {
        await api(`/api/students/${enc(sid)}/profile`, { method: 'POST', json: rest })
        done.push(...Object.keys(rest))
      }
      await load(sid)
      setMsg(done.length ? `Saved: ${done.join(', ')}. Reload the page to see it.` : 'Nothing changed.')
    } catch (e) {
      setMsg(`Save failed (${done.length ? `saved ${done.join(', ')} first` : 'nothing saved'}): ${why(e)}`)
    } finally {
      setBusy(false)
    }
  }

  const del = async () => {
    if (!window.confirm(`Delete ${sid} and everything saved for them? This can't be undone.`)) return
    setBusy(true)
    try {
      await api(`/api/admin/students/${enc(sid)}`, { method: 'DELETE' })
      forgetLocal()
      window.location.assign(ONBOARDING_HREF)
    } catch (e) {
      setMsg(`Delete failed: ${why(e)}`)
      setBusy(false)
    }
  }

  const btn: React.CSSProperties = { padding: '3px 8px', font: 'inherit', color: '#fff', background: '#333', border: '1px solid #555', borderRadius: 5, cursor: 'pointer' }
  const field: React.CSSProperties = { width: '100%', padding: '3px 6px', font: 'inherit', color: '#fff', background: '#111', border: '1px solid #444', borderRadius: 4, boxSizing: 'border-box' }

  return (
    <>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        style={{ ...btn, position: 'fixed', top: 88, right: 118, zIndex: 2147483647, font: '12px/1.2 system-ui, sans-serif', background: 'rgba(20,20,20,0.75)' }}>
        Student {open ? '▴' : '▾'}
      </button>
      {open && (
        <div style={{ position: 'fixed', top: 120, right: 8, zIndex: 2147483647, width: 'min(340px, calc(100vw - 16px))', maxHeight: 'calc(100vh - 136px)', overflow: 'auto',
          padding: 12, font: '12px/1.4 system-ui, sans-serif', color: '#eee', background: 'rgba(16,16,16,0.96)', border: '1px solid #444', borderRadius: 8, display: 'grid', gap: 10 }}>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            <b>Student</b>
            <input style={{ ...field, flex: 1 }} value={sid} onChange={(e) => setSid(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && use(sid)} />
            <button type="button" style={btn} onClick={() => use(sid)}>Use</button>
          </div>

          <label style={{ display: 'flex', gap: 6, alignItems: 'center', cursor: 'pointer' }}>
            <input type="checkbox" checked={scenarios} onChange={(e) => setDevScenarios(e.target.checked)} />
            Show Today's scenario sheet (Normal, Back after 9 days, Slammed, Exam week, Replay)
          </label>

          <div>
            <div style={{ opacity: 0.7, marginBottom: 4 }}>Flow, as {sid || '…'}</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {FLOW.map(([label, url], i) => (
                <a key={url} href={i === 0 ? url : `${url}?sid=${enc(sid)}`} style={{ ...btn, textDecoration: 'none' }}>{i + 1}. {label}</a>
              ))}
            </div>
          </div>

          {data?.profile && (
            <div style={{ display: 'grid', gap: 6 }}>
              <div style={{ opacity: 0.7 }}>Edit what onboarding set{data.seed ? ' (seed student)' : ''}</div>
              {([['goal_id', 'Goal id'], ['hours', 'Hours a week'], ['cgpa', 'CGPA'], ['headroom', 'Credit headroom']] as const).map(([k, label]) => (
                <label key={k} style={{ display: 'grid', gridTemplateColumns: '110px 1fr', alignItems: 'center', gap: 6 }}>
                  {label}
                  <input style={field} value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
                </label>
              ))}
              <button type="button" style={btn} disabled={busy} onClick={save}>Save changes</button>
            </div>
          )}

          {data?.profile && <DevToday sid={sid} btn={btn} field={field} />}
          {data?.profile && <DevPages sid={sid} btn={btn} field={field} />}

          {data?.facts && (
            <details>
              <summary style={{ cursor: 'pointer' }}>Onboarding answers{data.finished_at ? `, finished ${data.finished_at.slice(0, 16).replace('T', ' ')}` : ''}</summary>
              <pre style={{ margin: '6px 0 0', maxHeight: 220, overflow: 'auto', whiteSpace: 'pre-wrap', wordBreak: 'break-word', fontSize: 11 }}>{JSON.stringify(data.facts, null, 2)}</pre>
            </details>
          )}

          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <button type="button" style={{ ...btn, background: '#6b1d1d', borderColor: '#a33' }} disabled={busy || !data || data.seed} onClick={del}
              title={data?.seed ? 'Seed students come back only through the admin reset' : 'Delete this student on the server'}>
              Delete student
            </button>
            <button type="button" style={btn} onClick={() => { forgetLocal(); window.location.assign(ONBOARDING_HREF) }}
              title="Clear the saved student id in this browser only and start onboarding">
              Forget here, start over
            </button>
          </div>

          {msg && <div style={{ color: '#f8b4b4', whiteSpace: 'pre-wrap' }}>{msg}</div>}
        </div>
      )}
    </>
  )
}
