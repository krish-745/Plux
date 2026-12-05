'use client'
import { useCallback, useEffect, useState } from 'react'
import { ApiError, api } from '@/api/client'
import { placeHref } from '@/base/places'

/* Dev tools: shape what Today v2 shows for one student. Moves the clock, simulates a week of practice, adds or removes
   exams, puts nudges and proposals in Waiting on you, and clears them. Every action goes through the backend's own
   routes, so Today reads it like real data. Development only: mounted by DevStudent. */

interface Today { day?: number; exam_week?: boolean; step?: { topic_name?: string; minutes?: number } | null; reviews_due?: unknown[]; blocks_open?: number; holiday_off?: boolean }
interface Exam { id: string; exam_date: string; course_id: string }
interface Cal { today?: string; exams?: Exam[] }
interface Sem { semesters?: { courses?: { code: string; name?: string }[] }[] }

const enc = encodeURIComponent

function why(e: unknown) {
  if (e instanceof ApiError) {
    try { return `${e.status}: ${JSON.stringify(JSON.parse(e.body).detail ?? e.body)}` } catch { return `${e.status}: ${e.body.slice(0, 200)}` }
  }
  return String(e)
}

function plusDays(iso: string | undefined, n: number) {
  const d = iso ? new Date(`${iso}T00:00:00`) : new Date()
  d.setDate(d.getDate() + n)
  return d.toISOString().slice(0, 10)
}

export default function DevToday({ sid, btn, field }: { sid: string; btn: React.CSSProperties; field: React.CSSProperties }) {
  const [today, setToday] = useState<Today | null>(null)
  const [cal, setCal] = useState<Cal | null>(null)
  const [waiting, setWaiting] = useState({ nudges: 0, proposals: 0 })
  const [courses, setCourses] = useState<string[]>([])
  const [exam, setExam] = useState({ date: '', course: '' })
  const [nudge, setNudge] = useState('Your plan changed. See what moved and why?')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)

  const s = enc(sid)
  const refresh = useCallback(async () => {
    const [t, c, n, p, sem] = await Promise.all([
      api<Today>(`/api/students/${s}/today?minutes=30`).catch(() => null),
      api<Cal>(`/api/calendar/student/${s}`).catch(() => null),
      api<unknown[]>(`/api/students/${s}/nudges`).catch(() => []),
      api<unknown[]>(`/api/students/${s}/proposals`).catch(() => []),
      api<Sem>(`/api/students/${s}/plan/semester`).catch(() => null)
    ])
    setToday(t)
    setCal(c)
    setWaiting({ nudges: n.length, proposals: p.length })
    const codes = (sem?.semesters ?? []).flatMap((x) => (x.courses ?? []).map((k) => k.code))
    setCourses(codes)
    setExam((e) => ({ date: e.date || plusDays(c?.today, 7), course: e.course || codes[0] || '' }))
  }, [s])

  useEffect(() => { if (sid) refresh() }, [sid, refresh])

  const run = async (label: string, f: () => Promise<unknown>) => {
    setBusy(true)
    setMsg('')
    try {
      const out = await f()
      const st = (out as { status?: string; blocked_by?: string } | null)?.status
      const blocked = (out as { blocked_by?: string } | null)?.blocked_by
      setMsg(`${label}${st ? `: ${st}` : ''}${blocked ? ` (${blocked})` : ''}. Reload Today to see it.`)
    } catch (e) {
      setMsg(`${label} failed: ${why(e)}`)
    } finally {
      await refresh()
      setBusy(false)
    }
  }

  const post = (path: string, json: unknown = {}) => api(path, { method: 'POST', json })
  const row: React.CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 4, alignItems: 'center' }

  return (
    <details>
      <summary style={{ cursor: 'pointer' }}>Today's data</summary>
      <div style={{ display: 'grid', gap: 8, marginTop: 6 }}>
        <div style={{ opacity: 0.85 }}>
          Day {today?.day ?? '…'} ({cal?.today ?? '…'}) · {today?.exam_week ? 'exam week' : 'not exam week'}
          {today?.holiday_off ? ' · holiday' : ''} · step: {today?.step?.topic_name ?? 'none'} · open blocks {today?.blocks_open ?? 0}
          {' '}· reviews due {today?.reviews_due?.length ?? 0} · waiting: {waiting.nudges} nudges, {waiting.proposals} proposals
        </div>

        <div style={row}>
          <span>Clock</span>
          {[1, 7, 30].map((d) => (
            <button key={d} type="button" style={btn} disabled={busy} onClick={() => run(`+${d} day${d > 1 ? 's' : ''}`, () => post(`/api/students/${s}/clock/advance`, { days: d }))}>+{d}d</button>
          ))}
          <span style={{ opacity: 0.6 }}>(forward only)</span>
        </div>

        <div style={row}>
          <span>Sim a week</span>
          {(['strong', 'mixed', 'weak'] as const).map((q) => (
            <button key={q} type="button" style={btn} disabled={busy} onClick={() => run(`Simulated a ${q} week`, () => post(`/api/sim/${s}/week`, { quality: q }))}>{q}</button>
          ))}
        </div>

        <div style={{ display: 'grid', gap: 4 }}>
          <div style={row}>
            <span>Exam</span>
            <input type="date" style={{ ...field, width: 140 }} value={exam.date} onChange={(e) => setExam({ ...exam, date: e.target.value })} />
            <input list="dev-today-courses" style={{ ...field, width: 90 }} value={exam.course} onChange={(e) => setExam({ ...exam, course: e.target.value })} />
            <datalist id="dev-today-courses">{courses.map((c) => <option key={c} value={c} />)}</datalist>
            <button type="button" style={btn} disabled={busy || !exam.date || !exam.course}
              onClick={() => run(`Added exam ${exam.course}`, () => post(`/api/calendar/student/${s}/exams`, { exam_date: exam.date, course_id: exam.course }))}>Add</button>
          </div>
          {(cal?.exams ?? []).map((x) => (
            <div key={x.id} style={row}>
              <span style={{ opacity: 0.8 }}>{x.course_id} on {x.exam_date}</span>
              <button type="button" style={btn} disabled={busy} aria-label={`Remove exam ${x.course_id}`}
                onClick={() => run(`Removed exam ${x.course_id}`, () => api(`/api/calendar/student/${s}/exams/${enc(x.id)}`, { method: 'DELETE' }))}>×</button>
            </div>
          ))}
        </div>

        <div style={row}>
          <span>Nudge</span>
          <input style={{ ...field, flex: 1, minWidth: 120 }} value={nudge} onChange={(e) => setNudge(e.target.value)} />
          <button type="button" style={btn} disabled={busy || !nudge.trim()} onClick={() => run('Added nudge', () => post(`/api/admin/students/${s}/dev/nudge`, { text: nudge }))}>Add</button>
        </div>

        <div style={row}>
          <span>Proposal</span>
          <button type="button" style={btn} disabled={busy} onClick={async () => {
            const p = await api<{ weekly_hours_available?: number } | null>(`/api/admin/students/${s}/onboarding`).then((d) => (d as { profile?: { weekly_hours_available?: number } }).profile ?? null).catch(() => null)
            const h = Math.min(40, (p?.weekly_hours_available ?? 8) + 2)
            run(`Proposed ${h} h a week`, () => post(`/api/admin/students/${s}/dev/proposal`, { kind: 'set_hours', payload: { hours_per_week: h } }))
          }}>hours +2</button>
          <button type="button" style={btn} disabled={busy || !courses.length}
            onClick={() => run(`Proposed dropping ${courses[0]}`, () => post(`/api/admin/students/${s}/dev/proposal`, { kind: 'reject_course', payload: { code: courses[0] } }))}>
            drop {courses[0] ?? 'a course'}
          </button>
        </div>

        <div style={row}>
          <button type="button" style={btn} disabled={busy} onClick={() => run('Cleared Waiting on you', () => post(`/api/admin/students/${s}/dev/clear-today`))}>Clear Waiting on you</button>
          <a href={`${placeHref('today')}?sid=${s}`} style={{ ...btn, textDecoration: 'none' }}>Open Today</a>
          <button type="button" style={btn} disabled={busy} onClick={() => refresh()}>Refresh</button>
        </div>

        {msg && <div style={{ color: msg.includes('failed') ? '#f8b4b4' : '#b4f8c8', whiteSpace: 'pre-wrap' }}>{msg}</div>}
      </div>
    </details>
  )
}
