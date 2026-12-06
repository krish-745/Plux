/**
 * Admin, decision 1a: one control per Adobe case for the picked student, each on the route that saves (admin_edit.py,
 * main.py's /profile, course_changes.py, the score edit), then the new plan version, a before → after diff and the
 * plan-log line. Case 8 is a lever preview that comes back blocked, with the rule and the nearest option. Reset is the
 * global one (about 55 s). The calls are in adminDemoApi.ts.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { toast } from '@/base/glass'
import { errorText } from './adminApi'
import { resetBackend } from './AdminLive'
import { get } from '@/api/client'
import * as courses from './courseChangesApi'
import type { ChangeSet } from './courseChanges'
import {
  answers, blockedOf, editProfile, editScore, goals, lastLog, planDiff, setCgpa, simWeek, snapshot, studentRow, tryCredits,
  type Answer, type Blocked, type LogEntry, type Snapshot, type StudentRow
} from './adminDemoApi'
import './admin-demo.css'

/* ── decision 1a: the eight cases, each on the route that saves ── */
type Outcome = { title: string; diff: string[]; log: LogEntry | null; version: number; blocked?: Blocked; note?: string }

export function Cases({ sid, before, onSaved }: { sid: string; before: Snapshot; onSaved: (s: Snapshot) => void }) {
  const [busy, setBusy] = useState('')
  const [out, setOut] = useState<Outcome | null>(null)
  const outRef = useRef<HTMLDivElement>(null)
  useEffect(() => { if (out) outRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [out])
  const [row, setRow] = useState<StudentRow | null>(null)
  useEffect(() => { void studentRow(sid).then(setRow, () => setRow(null)) }, [sid, before.version])
  const prev = useRef(before)
  prev.current = before
  /** Run a saving call, then read the plan again and show what moved. */
  const run = async (id: string, title: string, call: () => Promise<unknown>) => {
    setBusy(id)
    try {
      const r = await call()
      const after = await snapshot(sid)
      const diff = planDiff(prev.current, after)
      const log = await lastLog(sid).catch(() => null)
      const msg = (r as { message?: string } | null)?.message ?? ((r as { card?: string } | null)?.card ? `The planner can meet it, so nothing is blocked. ${(r as { card: string }).card}` : undefined)
      // The result panel is the confirmation. No toast: the bottom toast stack sat on top of the diff lines.
      const tried = !!(r as { card?: string } | null)?.card
      setOut({ title: tried ? `${title}: the planner can meet it (a try only, nothing saved)` : `${title}: saved`, diff, log, version: after.version, note: msg })
      onSaved(after)
    } catch (e) {
      const b = blockedOf(e)
      setOut({ title, diff: [], log: null, version: prev.current.version, blocked: b ?? undefined, note: b ? undefined : errorText(e) })
    } finally { setBusy('') }
  }
  return (
    <section className="adm-cases" aria-labelledby="adm-cases-h">
      <h2 id="adm-cases-h">Run a case on {sid}</h2>
      <p className="muted">Each one saves through the same route an agent would use, and {sid} is re-planned at once.</p>
      <div className="adm-case-grid">
        <NumCase n={1} label="Hours a week" min={1} max={80} step={1} init={before.weekly_hours ?? 8} busy={busy === 'hours'} onSave={(v) => run('hours', 'Hours a week', () => editProfile(sid, { weekly_hours_available: v }))} />
        <NumCase key={`e${row?.remaining_open_electives}`} n={2} label="Open elective slots left" min={0} max={10} step={1} init={row?.remaining_open_electives ?? 2} busy={busy === 'electives'} onSave={(v) => run('electives', 'Elective slots left', () => editProfile(sid, { remaining_open_electives: v }))} />
        <NumCase key={`c${row?.cgpa}`} n={3} label="CGPA" min={0} max={10} step={0.1} init={row?.cgpa ?? before.plan.standing?.cpi ?? 7} busy={busy === 'cgpa'} onSave={(v) => run('cgpa', 'CGPA', () => setCgpa(sid, v))} />
        <OfferingCase busy={busy === 'offering'} first={firstCourse(before)} run={(code, sem, cs) => run('offering', `${code} offered in semester ${sem}`, () => courses.apply(cs))} />
        <ScoreCase sid={sid} busy={busy} run={run} />
        <GoalCase cur={before.plan.goal_id} busy={busy === 'goal'} onSave={(g) => run('goal', 'Goal', () => editProfile(sid, { goal_id: g }))} />
        <BlockedCase sid={sid} busy={busy === 'blocked'} onTry={(v) => run('blocked', `Remaining credits ${v}`, () => tryCredits(sid, v))} />
        <ResetCase />
      </div>
      {out && <div ref={outRef}><OutcomeView o={out} /></div>}
    </section>
  )
}

const firstCourse = (s: Snapshot) => Object.entries(s.plan.semesters ?? {}).sort(([a], [b]) => Number(a) - Number(b)).flatMap(([k, cs]) => cs.map((c) => ({ code: c, sem: Number(k) })))[0] ?? null

function Case({ n, title, children }: { n?: number | string; title: string; children: ReactNode }) {
  return <div className="adm-case">{n != null && <span className="adm-case-n">Case {n}</span>}<b>{title}</b>{children}</div>
}

function NumCase({ n, label, min, max, step, init, busy, onSave }: { n: number; label: string; min: number; max: number; step: number; init: number; busy: boolean; onSave: (v: number) => void }) {
  const [v, setV] = useState(String(init))
  const num = Number(v)
  return (
    <Case n={n} title={label}>
      <div className="adm-case-row">
        <input type="number" min={min} max={max} step={step} value={v} aria-label={label} onChange={(e) => setV(e.target.value)} />
        <button type="button" className="pill small accent" disabled={busy || v === '' || !Number.isFinite(num)} onClick={() => onSave(num)}>{busy ? 'Saving…' : 'Save'}</button>
      </div>
    </Case>
  )
}

function OfferingCase({ first, busy, run }: { first: { code: string; sem: number } | null; busy: boolean; run: (code: string, sem: number, cs: ChangeSet) => void }) {
  const [code, setCode] = useState(first?.code ?? '')
  const [sem, setSem] = useState(String(first ? Math.min(8, first.sem + 1) : 6))
  const [pv, setPv] = useState<{ cs: ChangeSet; line: string } | null>(null)
  const [why, setWhy] = useState('')
  const look = async () => {
    setWhy(''); setPv(null)
    try {
      const graph = await courses.courseGraph(code.trim())
      const cs: ChangeSet = { graph: graph ?? 'cs', title: `${code.trim()} offered in semester ${sem}`, ops: [{ op: 'set_course', id: code.trim(), semester: Number(sem) }] }
      const p = await courses.preview(cs)
      const n = p.planner?.students_to_replan
      setPv({ cs, line: `Preview: ${Array.isArray(n) ? n.length : n ?? 0} student plans would be re-checked. Nothing is saved yet.` })
    } catch (e) { setWhy(courses.errorLines(e).join(' ')) }
  }
  return (
    <Case n={4} title="When a course is offered">
      <div className="adm-case-row">
        <input value={code} aria-label="Course code" placeholder="Course code" onChange={(e) => { setCode(e.target.value); setPv(null) }} />
        <select value={sem} aria-label="Semester" onChange={(e) => { setSem(e.target.value); setPv(null) }}>{[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Sem {s}</option>)}</select>
        {pv ? <button type="button" className="pill small accent" disabled={busy} onClick={() => run(code.trim(), Number(sem), pv.cs)}>{busy ? 'Applying…' : 'Apply'}</button>
          : <button type="button" className="pill small" disabled={!code.trim()} onClick={() => void look()}>Preview</button>}
      </div>
      {pv && <small className="muted">{pv.line} Applies to the whole catalogue.</small>}
      {why && <small className="adm-case-why" role="alert">{why}</small>}
    </Case>
  )
}

function ScoreCase({ sid, busy, run }: { sid: string; busy: string; run: (id: string, title: string, call: () => Promise<unknown>) => Promise<void> }) {
  const [list, setList] = useState<Answer[] | null>(null)
  const [pick, setPick] = useState('')
  const read = () => answers(sid).then((a) => { setList(a); setPick((p) => p || String(a[0]?.key ?? '')) }, () => setList([]))
  useEffect(() => { void read() }, [sid]) // eslint-disable-line react-hooks/exhaustive-deps
  const ev = Number(pick)
  return (
    <Case n="5 and 6" title="A score on one answer">
      {list === null ? <small className="muted">Reading {sid}’s answers…</small> : list.length === 0 ? (
        <>
          <small className="muted">{sid} has no graded answers yet, so there is no score to change.</small>
          <button type="button" className="pill small" disabled={busy === 'sim'} onClick={() => void run('sim', 'A simulated week of answers', () => simWeek(sid)).then(read)}>{busy === 'sim' ? 'Answering…' : 'Simulate a week of answers'}</button>
        </>
      ) : (
        <>
          <select value={pick} aria-label="Answer" onChange={(e) => setPick(e.target.value)}>
            {list.map((a) => <option key={a.key} value={a.key}>#{a.key} {a.topic} ({a.correct ? 'right' : 'missed'})</option>)}
          </select>
          <div className="adm-case-row">
            <button type="button" className="pill small" disabled={!!busy || !pick} onClick={() => void run('score', `Answer #${ev} scored 0 (case 5)`, () => editScore(sid, ev, 0)).then(read)}>Score 0 (low)</button>
            <button type="button" className="pill small" disabled={!!busy || !pick} onClick={() => void run('score', `Answer #${ev} scored 100 (case 6)`, () => editScore(sid, ev, 100)).then(read)}>Score 100 (stronger)</button>
          </div>
        </>
      )}
    </Case>
  )
}

function GoalCase({ cur, busy, onSave }: { cur?: string; busy: boolean; onSave: (g: string) => void }) {
  const [list, setList] = useState<{ id: string; name: string }[]>([])
  const [g, setG] = useState(cur ?? '')
  useEffect(() => { goals().then(setList, () => setList([])) }, [])
  return (
    <Case n={7} title="Goal">
      <div className="adm-case-row">
        <select value={g} aria-label="Goal" onChange={(e) => setG(e.target.value)}>
          {list.map((x) => <option key={x.id} value={x.id}>{x.name}{x.id === cur ? ' (now)' : ''}</option>)}
        </select>
        <button type="button" className="pill small accent" disabled={busy || !g || g === cur} onClick={() => onSave(g)}>{busy ? 'Saving…' : 'Save'}</button>
      </div>
    </Case>
  )
}

function BlockedCase({ busy, onTry }: { sid: string; busy: boolean; onTry: (v: number) => void }) {
  const [v, setV] = useState('20')
  return (
    <Case n={8} title="A limit the plan can’t meet">
      <small className="muted">Caps the credits left in the degree. A try only: nothing is saved.</small>
      <div className="adm-case-row">
        <input type="number" min={0} max={200} value={v} aria-label="Remaining credits" onChange={(e) => setV(e.target.value)} />
        <button type="button" className="pill small" disabled={busy || v === ''} onClick={() => onTry(Number(v))}>{busy ? 'Trying…' : 'Try it'}</button>
      </div>
    </Case>
  )
}

function ResetCase() {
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
    let r = await resetBackend()
    /* A busy reset can outlast the /api proxy (180 s) and the call hangs up while the backend carries on. Then the
       edit log is asked every 5 s for 5 minutes; empty means the seed is back. */
    if (!r.ok && /off or crashed/.test(r.line)) {
      for (let i = 0; i < 60 && !r.ok; i++) {
        await new Promise((ok) => setTimeout(ok, 5000))
        r = await get<{ rows?: unknown[] }>('/api/admin/edits?limit=1').then((e) => ({ ok: !e.rows?.length, line: 'The backend is back to the seed too.' }), () => r)
      }
    }
    setT0(null)
    if (r.ok) { toast.success('Back to the seed', { description: r.line }); location.reload() } else toast.error('The backend did not reset', { description: r.line })
  }
  return (
    <Case title="Reset everyone to the seed">
      {t0 != null ? <p className="adm-think" role="status"><i aria-hidden="true" />Resetting, {Math.round((now - t0) / 1000)} s of about 55</p>
        : sure ? (
          <div className="adm-case-row">
            <button type="button" className="pill small accent" onClick={() => void go()}>Yes, reset</button>
            <button type="button" className="pill small" onClick={() => setSure(false)}>Cancel</button>
          </div>
        ) : <button type="button" className="pill small" onClick={() => setSure(true)}>Reset</button>}
    </Case>
  )
}

function OutcomeView({ o }: { o: Outcome }) {
  return (
    <div className="adm-out" role="status" aria-live="polite">
      <b>{o.title}</b>
      {o.blocked ? (
        <ul className="mv-flags">
          <li><b>Blocked by</b> <small>{o.blocked.by}</small></li>
          <li><b>Rule</b> <small>{o.blocked.rule}</small></li>
          <li><b>Nearest that works</b> <small>{o.blocked.nearest}</small></li>
        </ul>
      ) : (
        <>
          {o.note && <p className="muted">{o.note}</p>}
          <p>Plan version now <b>v{o.version}</b>.</p>
          {o.diff.length ? <ul className="adm-diff">{o.diff.map((d) => <li key={d}>{d}</li>)}</ul> : <p className="muted">Before and after are the same plan.</p>}
          {o.log && <p className="adm-log"><span className="muted">Plan log, v{o.log.version}:</span> {o.log.what}{o.log.why ? `. ${o.log.why}` : ''}</p>}
        </>
      )}
    </div>
  )
}
