'use client'

import { useEffect, useState, type ReactNode } from 'react'
import * as cc from './courseChanges'
import * as api from './courseChangesApi'
import './admin-courses.css'

type Busy = 'preview' | 'apply' | 'undo' | null
const emptyAdd: cc.AddForm = { id: '', name: '', semester: '', credits: '', courseType: 'Core', ltpc: '', programmes: '', topics: '' }
const emptyEdit: cc.EditForm = { courseId: '', credits: '', syllabus: '', addRequires: [], removeRequires: [] }
const emptyMove: cc.MoveForm = { courseId: '', semester: '' }
type Pair = { skill: string; requires: string }

const count = (v: unknown) => (Array.isArray(v) ? v.length : typeof v === 'number' ? v : 0)
const text = (v: unknown) => (typeof v === 'string' ? v : v == null ? '' : JSON.stringify(v))
const when = (iso?: string) => (iso ? new Date(iso).toLocaleString() : '')

function Field({ label, wide, children }: { label: string; wide?: boolean; children: ReactNode }) {
  return <label className={`ac-field${wide ? ' wide' : ''}`}>{label}{children}</label>
}

function CoursePick({ value, onPick }: { value: string; onPick: (c: string) => void }) {
  const [q, setQ] = useState('')
  const [hits, setHits] = useState<api.CourseHit[]>([])
  useEffect(() => {
    if (q.trim().length < 2) return
    let live = true
    const t = setTimeout(() => { api.lookupCourses(q).then((r) => live && setHits(r.rows)).catch(() => live && setHits([])) }, 250)
    return () => { live = false; clearTimeout(t) }
  }, [q])
  if (value) return <p className="ac-actions"><b>{value}</b><button type="button" className="pill small" onClick={() => onPick('')}>Pick another</button></p>
  const shown = q.trim().length >= 2
  return (
    <div className="ac-pairs">
      <Field label="Find a course"><input value={q} placeholder="Course code or name" onChange={(e) => setQ(e.target.value)} /></Field>
      {shown && (
        <ul className="ac-hits">
          {hits.length === 0 && <li className="adm-empty">No course matches.</li>}
          {hits.map((c) => <li key={c.code}><button type="button" onClick={() => onPick(c.code)}><b>{c.code}</b><span>{c.name}</span><small>{c.credits ?? '-'} cr</small></button></li>)}
        </ul>
      )}
    </div>
  )
}

function Pairs({ title, items, onChange }: { title: string; items: Pair[]; onChange: (p: Pair[]) => void }) {
  const set = (i: number, k: keyof Pair, v: string) => onChange(items.map((p, j) => (j === i ? { ...p, [k]: v } : p)))
  return (
    <fieldset className="ac-pairs">
      <legend>{title}</legend>
      {items.map((p, i) => (
        <div key={i} className="ac-pair">
          <input aria-label={`${title}: skill ${i + 1}`} placeholder="skill id" value={p.skill} onChange={(e) => set(i, 'skill', e.target.value)} />
          <span>needs</span>
          <input aria-label={`${title}: needs ${i + 1}`} placeholder="skill id" value={p.requires} onChange={(e) => set(i, 'requires', e.target.value)} />
          <button type="button" className="pill small" aria-label="Remove this row" onClick={() => onChange(items.filter((_, j) => j !== i))}>Remove</button>
        </div>
      ))}
      <button type="button" className="pill small" onClick={() => onChange([...items, { skill: '', requires: '' }])}>Add a row</button>
    </fieldset>
  )
}

export default function AdminCourses() {
  const [mode, setMode] = useState<cc.Mode>('add')
  const [add, setAdd] = useState(emptyAdd)
  const [edit, setEdit] = useState(emptyEdit)
  const [move, setMove] = useState(emptyMove)
  const [pv, setPv] = useState<{ key: string; data: api.Preview } | null>(null)
  const [receipt, setReceipt] = useState<api.Applied | null>(null)
  const [errs, setErrs] = useState<string[]>([])
  const [busy, setBusy] = useState<Busy>(null)
  const [hist, setHist] = useState<api.HistoryRow[] | 'off' | null>(null)
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let live = true
    api.history().then((r) => live && setHist(r)).catch(() => live && setHist('off'))
    return () => { live = false }
  }, [tick])

  const built = mode === 'add' ? cc.addCourseSet(add) : mode === 'edit' ? cc.editCourseSet(edit) : cc.moveCourseSet(move)
  const key = typeof built === 'string' ? '' : JSON.stringify(built)
  const fresh = pv !== null && key !== '' && pv.key === key

  async function run(kind: 'preview' | 'apply') {
    if (typeof built === 'string') return setErrs([built])
    setBusy(kind); setErrs([])
    try {
      if (kind === 'preview') { setReceipt(null); setPv({ key, data: await api.preview(built) }) }
      else { setReceipt(await api.apply(built)); setPv(null); setTick((t) => t + 1) }
    } catch (e) { setErrs(api.errorLines(e)) } finally { setBusy(null) }
  }
  async function undo(id: number) {
    setBusy('undo'); setErrs([])
    try { await api.revert(id); setReceipt(null); setTick((t) => t + 1) }
    catch (e) { setErrs(api.errorLines(e)) } finally { setBusy(null) }
  }

  const newest = Array.isArray(hist) ? hist.find((r) => r.status === 'applied') : undefined
  const n = count(pv?.data.planner?.students_to_replan)
  const warnings = pv?.data.warnings ?? []
  const replans = api.replansOf(receipt?.follow_up)
  const failed = replans.filter((r) => r.status === 'failed')
  const followErr = receipt?.follow_up && typeof receipt.follow_up === 'object' ? (receipt.follow_up as { error?: string }).error : undefined

  return (
    <div className="ac">
      {hist === 'off' && <p className="adm-empty">Backend is off. Courses can't be changed until it is back.</p>}
      <div className="ac-modes" role="group" aria-label="What to do">
        {(['add', 'edit', 'move'] as cc.Mode[]).map((m) => (
          <button key={m} type="button" aria-pressed={mode === m} className={`pill small${mode === m ? ' accent' : ''}`} onClick={() => { setMode(m); setErrs([]); setReceipt(null) }}>
            {m === 'add' ? 'Add course' : m === 'edit' ? 'Edit course' : 'Move course'}
          </button>
        ))}
      </div>

      {mode === 'add' && (
        <div className="ac-form">
          <Field label="Course code"><input value={add.id} onChange={(e) => setAdd({ ...add, id: e.target.value })} /></Field>
          <Field label="Name"><input value={add.name} onChange={(e) => setAdd({ ...add, name: e.target.value })} /></Field>
          <Field label="Semester (1 to 8)"><input inputMode="numeric" value={add.semester} onChange={(e) => setAdd({ ...add, semester: e.target.value })} /></Field>
          <Field label="Credits"><input inputMode="decimal" value={add.credits} onChange={(e) => setAdd({ ...add, credits: e.target.value })} /></Field>
          <Field label="Type">
            <select value={add.courseType} onChange={(e) => setAdd({ ...add, courseType: e.target.value as cc.CourseType })}>
              <option value="Core">Core</option><option value="DE">Department elective</option><option value="IDE">Institute elective</option>
            </select>
          </Field>
          <Field label="Hours (L-T-P-C)"><input placeholder="3-0-0-3" value={add.ltpc} onChange={(e) => setAdd({ ...add, ltpc: e.target.value })} /></Field>
          <Field label="Programmes (comma separated)" wide><input value={add.programmes} onChange={(e) => setAdd({ ...add, programmes: e.target.value })} /></Field>
          <Field label="Syllabus topics, one per line (optional)" wide><textarea rows={4} value={add.topics} onChange={(e) => setAdd({ ...add, topics: e.target.value })} /></Field>
        </div>
      )}
      {mode === 'edit' && (
        <div className="ac-form">
          <div className="wide"><CoursePick value={edit.courseId} onPick={(c) => setEdit({ ...edit, courseId: c })} /></div>
          {edit.courseId && (
            <>
              <Field label="New credits (leave empty to keep)"><input inputMode="decimal" value={edit.credits} onChange={(e) => setEdit({ ...edit, credits: e.target.value })} /></Field>
              <Field label="Add syllabus text (optional)" wide><textarea rows={5} value={edit.syllabus} onChange={(e) => setEdit({ ...edit, syllabus: e.target.value })} /></Field>
              <div className="wide"><Pairs title="Add a prerequisite between skills" items={edit.addRequires} onChange={(addRequires) => setEdit({ ...edit, addRequires })} /></div>
              <div className="wide"><Pairs title="Remove a prerequisite between skills" items={edit.removeRequires} onChange={(removeRequires) => setEdit({ ...edit, removeRequires })} /></div>
            </>
          )}
        </div>
      )}
      {mode === 'move' && (
        <div className="ac-form">
          <div className="wide"><CoursePick value={move.courseId} onPick={(c) => setMove({ ...move, courseId: c })} /></div>
          {move.courseId && <Field label="Move to semester (1 to 8)"><input inputMode="numeric" value={move.semester} onChange={(e) => setMove({ ...move, semester: e.target.value })} /></Field>}
        </div>
      )}

      {errs.length > 0 && (
        <div className="ac-err" role="alert"><b>Nothing was changed.</b><ul>{errs.map((m, i) => <li key={i}>{m}</li>)}</ul></div>
      )}
      <div className="ac-actions">
        <button type="button" className="pill small" disabled={busy !== null} onClick={() => run('preview')}>{busy === 'preview' ? 'Previewing...' : 'Preview'}</button>
        <button type="button" className="pill small accent" disabled={busy !== null || !fresh} onClick={() => run('apply')}>Apply change</button>
        {!fresh && <span className="ac-busy">Preview this change first.</span>}
      </div>
      {busy === 'apply' && <p className="ac-busy" role="status">Re-planning students, this can take a few minutes.</p>}

      {pv && fresh && (
        <section className="ac-box" aria-label="Preview">
          <p role="status"><b>Nothing is saved yet. {n} student{n === 1 ? '' : 's'} would get a new plan.</b>{count(pv.data.planner?.moved) > 0 && ` ${count(pv.data.planner?.moved)} moved.`}</p>
          {warnings.length > 0 ? <ul>{warnings.map((w, i) => <li key={i}>{text(w)}</li>)}</ul> : <p className="ac-busy">All checks passed, no warnings.</p>}
        </section>
      )}

      {receipt && (
        <section className="ac-box" aria-label="Applied">
          <p role="status"><b>Change #{receipt.id} saved</b>{receipt.applied_at ? ` on ${when(receipt.applied_at)}` : ''}.</p>
          {followErr && <p className="ac-bad">Follow-up failed: {followErr}</p>}
          {replans.length > 0 && <p>{replans.length - failed.length} of {replans.length} students re-planned.</p>}
          {failed.length > 0 && (
            <div><p className="ac-bad">{failed.length} re-plan{failed.length === 1 ? '' : 's'} failed.</p>
              <ul>{failed.map((r, i) => <li key={i}>{r.student_id ?? r.sid ?? 'student'}: {r.error ?? 'failed'}</li>)}</ul></div>
          )}
          <button type="button" className="pill small" disabled={busy !== null} onClick={() => undo(receipt.id)}>Undo this change</button>
        </section>
      )}

      <h3>History</h3>
      {hist === null ? <p className="ac-busy">Loading the change history.</p>
        : hist === 'off' ? <p className="adm-empty">Backend is off.</p>
        : hist.length === 0 ? <p className="adm-empty">No course changes yet.</p>
        : (
          <ul className="ac-hist">
            {hist.map((r) => (
              <li key={r.id}>
                <b>#{r.id}</b><span>{r.title}</span><span className="adm-kind">{r.status}</span><small>{when(r.applied_at)}</small>
                {newest?.id === r.id && <button type="button" className="pill small" disabled={busy !== null} onClick={() => undo(r.id)}>Undo</button>}
              </li>
            ))}
          </ul>
        )}
    </div>
  )
}
