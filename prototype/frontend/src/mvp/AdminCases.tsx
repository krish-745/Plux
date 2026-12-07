/**
 * Admin, decision 1a: Adobe's eight cases for the picked student. A list on the left names each case with today's
 * value; the open case's control and what the plan did sit beside it, so the change and its answer are read together.
 * Each case saves through the route an agent would use (admin_edit.py, main.py's /profile, course_changes.py, the
 * score edit), then the plan is read again for a before → after diff and the plan-log line. Case 8 is a lever preview
 * that comes back blocked, with the rule and the nearest option. The calls are in adminDemoApi.ts.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { cx } from '@/base/cx'
import { errorText } from './adminApi'
import * as courses from './courseChangesApi'
import type { ChangeSet } from './courseChanges'
import {
  answers, blockedOf, editProfile, editScore, goals, lastLog, planDiff, setCgpa, simWeek, snapshot, studentRow, tryCredits,
  type Answer, type Blocked, type LogEntry, type Snapshot, type StudentRow
} from './adminDemoApi'
import './admin-demo.css'

type CaseId = 'hours' | 'electives' | 'cgpa' | 'offering' | 'score' | 'goal' | 'blocked'
type Outcome = { case: CaseId; title: string; diff: string[]; log: LogEntry | null; version: number; from: number; blocked?: Blocked; note?: string; tried?: boolean; failed?: boolean }
type Run = (id: CaseId, title: string, call: () => Promise<unknown>) => Promise<void>

/** The engine's rule line ends with its source note ("source: unsourced, needs confirmation …"), which the engine
 *  keeps on purpose (rule_levers.py, pinned by its test). Admin shows the rule itself (CONTRACT.md, open items). */
export const ruleWords = (rule: string) => rule.replace(/\s*source:\s*unsourced[\s\S]*$/i, '').trim()

const CASES: { id: CaseId; n: string; title: string }[] = [
  { id: 'hours', n: '1', title: 'Hours a week' },
  { id: 'electives', n: '2', title: 'Open elective slots' },
  { id: 'cgpa', n: '3', title: 'CGPA' },
  { id: 'offering', n: '4', title: 'When a course is offered' },
  { id: 'score', n: '5–6', title: 'A score on one answer' },
  { id: 'goal', n: '7', title: 'Goal' },
  { id: 'blocked', n: '8', title: 'A limit the plan can’t meet' }
]

export function Cases({ sid, before, onSaved }: { sid: string; before: Snapshot; onSaved: (s: Snapshot) => void }) {
  const [open, setOpen] = useState<CaseId>('hours')
  const [busy, setBusy] = useState<CaseId | ''>('')
  const [out, setOut] = useState<Outcome | null>(null)
  const [row, setRow] = useState<StudentRow | null>(null)
  const [goalList, setGoalList] = useState<{ id: string; name: string }[]>([])
  useEffect(() => { void studentRow(sid).then(setRow, () => setRow(null)) }, [sid, before.version])
  useEffect(() => { goals().then(setGoalList, () => setGoalList([])) }, [])
  const prev = useRef(before)
  prev.current = before
  /** Run a saving call, then read the plan again and show what moved. */
  const run: Run = async (id, title, call) => {
    setBusy(id)
    const from = prev.current.version
    try {
      const r = await call()
      const after = await snapshot(sid)
      const diff = planDiff(prev.current, after)
      const log = await lastLog(sid).catch(() => null)
      const card = (r as { card?: string } | null)?.card
      const msg = (r as { message?: string } | null)?.message ?? (card ? `The planner can meet it, so nothing is blocked. ${card}` : undefined)
      setOut({ case: id, title, diff, log, version: after.version, from, note: msg, tried: !!card })
      onSaved(after)
    } catch (e) {
      const b = blockedOf(e)
      setOut({ case: id, title, diff: [], log: null, version: prev.current.version, from, blocked: b ?? undefined, note: b ? undefined : errorText(e), failed: !b })
    } finally { setBusy('') }
  }
  const goalName = (id?: string) => goalList.find((g) => g.id === id)?.name ?? (id === before.plan.goal_id ? before.readiness?.goal : undefined) ?? id ?? '—'
  const now: Record<CaseId, string> = {
    hours: before.weekly_hours != null ? `${before.weekly_hours} h` : '—',
    electives: row?.remaining_open_electives != null ? `${row.remaining_open_electives} left` : '—',
    cgpa: row?.cgpa != null ? String(row.cgpa) : before.plan.standing?.cpi != null ? String(before.plan.standing.cpi) : 'not given',
    offering: 'Catalogue',
    score: 'One answer',
    goal: goalName(before.plan.goal_id),
    blocked: 'A try'
  }
  const pick = (id: CaseId) => setOpen(id)
  const shown = out?.case === open ? out : null
  return (
    <section className="adm-cases" aria-labelledby="adm-cases-h">
      <header className="adm-sec-h">
        <h2 id="adm-cases-h">Change something, watch the plan answer</h2>
        <p className="muted">Adobe’s eight cases. Each saves through the route an agent would use, and {sid} is re-planned at once.</p>
      </header>
      <div className="adm-cases-body">
        <nav className="adm-case-list" aria-label="Adobe’s eight cases">
          {CASES.map((c) => (
            <button key={c.id} type="button" className={cx('adm-case-item', open === c.id && 'on')} aria-pressed={open === c.id} onClick={() => pick(c.id)}>
              <span className="adm-case-n"><span className="tw:sr-only">Case </span>{c.n}</span>
              <span className="adm-case-t">{c.title}</span>
              <span className="adm-case-now">{now[c.id]}</span>
            </button>
          ))}
        </nav>
        <div className="adm-case-stage">
          {open === 'hours' && <NumCase key={`h${sid}`} label="Hours a week" hint="The study hours the week is built from." unit="h" min={1} max={80} step={1} init={before.weekly_hours ?? 8} busy={busy === 'hours'} onSave={(v) => run('hours', `Hours a week set to ${v}`, () => editProfile(sid, { weekly_hours_available: v }))} />}
          {open === 'electives' && <NumCase key={`e${sid}${row?.remaining_open_electives}`} label="Open elective slots left" hint="0 takes the open electives out of the semesters still to come." min={0} max={10} step={1} init={row?.remaining_open_electives ?? 2} busy={busy === 'electives'} onSave={(v) => run('electives', `Open elective slots set to ${v}`, () => editProfile(sid, { remaining_open_electives: v }))} />}
          {open === 'cgpa' && <NumCase key={`c${sid}${row?.cgpa}`} label="CGPA" hint="Crossing 7.5 opens or closes the minor." min={0} max={10} step={0.1} init={row?.cgpa ?? before.plan.standing?.cpi ?? 7} busy={busy === 'cgpa'} onSave={(v) => run('cgpa', `CGPA set to ${v}`, () => setCgpa(sid, v))} />}
          {open === 'offering' && <OfferingCase key={sid} busy={busy === 'offering'} first={firstCourse(before)} run={(code, sem, cs) => run('offering', `${code} offered in semester ${sem}`, () => courses.apply(cs))} />}
          {open === 'score' && <ScoreCase key={sid} sid={sid} busy={busy} run={run} />}
          {open === 'goal' && <GoalCase key={`${sid}${before.plan.goal_id}`} cur={before.plan.goal_id} list={goalList} busy={busy === 'goal'} onSave={(g) => run('goal', `Goal set to ${goalName(g)}`, () => editProfile(sid, { goal_id: g }))} />}
          {open === 'blocked' && <BlockedCase busy={busy === 'blocked'} onTry={(v) => run('blocked', `Remaining credits ${v}`, () => tryCredits(sid, v))} />}
          {busy === open && <p className="ui-status" data-state="working" role="status">Saving, then re-planning {sid}</p>}
          {shown && busy !== open && <OutcomeView o={shown} />}
        </div>
      </div>
    </section>
  )
}

const firstCourse = (s: Snapshot) => Object.entries(s.plan.semesters ?? {}).sort(([a], [b]) => Number(a) - Number(b)).flatMap(([k, cs]) => cs.map((c) => ({ code: c, sem: Number(k) })))[0] ?? null

function Stage({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <div className="adm-stage">
      <div className="adm-stage-h">
        <h3>{title}</h3>
        {hint && <p className="ui-hint">{hint}</p>}
      </div>
      {children}
    </div>
  )
}

function NumCase({ label, hint, unit, min, max, step, init, busy, onSave }: { label: string; hint: string; unit?: string; min: number; max: number; step: number; init: number; busy: boolean; onSave: (v: number) => void }) {
  const [v, setV] = useState(String(init))
  const num = Number(v)
  const bad = v === '' || !Number.isFinite(num) || num < min || num > max
  return (
    <Stage title={label} hint={hint}>
      <form className="adm-stage-row" onSubmit={(e) => { e.preventDefault(); if (!bad && !busy) onSave(num) }}>
        <label className="ui-field adm-num">
          <span className="ui-label">New value{unit ? ` (${unit})` : ''}</span>
          <input className="ui-input" type="number" min={min} max={max} step={step} value={v} aria-label={label} aria-invalid={v !== '' && bad} onChange={(e) => setV(e.target.value)} />
        </label>
        <button type="submit" className="pill small accent" disabled={busy || bad}>{busy ? 'Saving…' : 'Save'}</button>
      </form>
      {v !== '' && bad && <p className="ui-error">Use a number from {min} to {max}.</p>}
    </Stage>
  )
}

function OfferingCase({ first, busy, run }: { first: { code: string; sem: number } | null; busy: boolean; run: (code: string, sem: number, cs: ChangeSet) => void }) {
  const [code, setCode] = useState(first?.code ?? '')
  const [sem, setSem] = useState(String(first ? Math.min(8, first.sem + 1) : 6))
  const [pv, setPv] = useState<{ cs: ChangeSet; line: string } | null>(null)
  const [why, setWhy] = useState('')
  const [looking, setLooking] = useState(false)
  const look = async () => {
    setWhy(''); setPv(null); setLooking(true)
    try {
      const graph = await courses.courseGraph(code.trim())
      const cs: ChangeSet = { graph: graph ?? 'cs', title: `${code.trim()} offered in semester ${sem}`, ops: [{ op: 'set_course', id: code.trim(), semester: Number(sem) }] }
      const p = await courses.preview(cs)
      const n = p.planner?.students_to_replan
      setPv({ cs, line: `${Array.isArray(n) ? n.length : n ?? 0} student plans would be re-checked. Nothing is saved yet.` })
    } catch (e) { setWhy(courses.errorLines(e).join(' ')) } finally { setLooking(false) }
  }
  return (
    <Stage title="When a course is offered" hint="Moves a course to another semester in the catalogue. Preview first: it applies to every student who takes it.">
      <div className="adm-stage-row">
        <label className="ui-field">
          <span className="ui-label">Course code</span>
          <input className="ui-input adm-code" value={code} aria-label="Course code" onChange={(e) => { setCode(e.target.value); setPv(null) }} />
        </label>
        <label className="ui-field">
          <span className="ui-label">Offered in</span>
          <select className="ui-input" value={sem} aria-label="Semester" onChange={(e) => { setSem(e.target.value); setPv(null) }}>{[1, 2, 3, 4, 5, 6, 7, 8].map((s) => <option key={s} value={s}>Sem {s}</option>)}</select>
        </label>
        {pv ? <button type="button" className="pill small accent" disabled={busy} onClick={() => run(code.trim(), Number(sem), pv.cs)}>{busy ? 'Applying…' : 'Apply'}</button>
          : <button type="button" className="pill small accent" disabled={!code.trim() || looking} onClick={() => void look()}>{looking ? 'Checking…' : 'Preview'}</button>}
      </div>
      {pv && <p className="ui-status" data-state="needs">{pv.line}</p>}
      {why && <p className="ui-error" role="alert">{why}</p>}
    </Stage>
  )
}

function ScoreCase({ sid, busy, run }: { sid: string; busy: string; run: Run }) {
  const [list, setList] = useState<Answer[] | null>(null)
  const [pick, setPick] = useState('')
  const read = () => answers(sid).then((a) => { setList(a); setPick((p) => p || String(a[0]?.key ?? '')) }, () => setList([]))
  useEffect(() => { void read() }, [sid]) // eslint-disable-line react-hooks/exhaustive-deps
  const ev = Number(pick)
  return (
    <Stage title="A score on one answer" hint="Case 5 marks an answer wrong, case 6 marks it right. The week re-plans from the new evidence.">
      {list === null ? <p className="ui-status" data-state="working" role="status">Reading {sid}’s answers</p> : list.length === 0 ? (
        <div className="adm-stage-row">
          <p className="muted">{sid} has no graded answers yet, so there is no score to change.</p>
          <button type="button" className="pill small accent" disabled={!!busy} onClick={() => void run('score', 'A simulated week of answers', () => simWeek(sid)).then(read)}>Simulate a week of answers</button>
        </div>
      ) : (
        <>
          <label className="ui-field">
            <span className="ui-label">Answer</span>
            <select className="ui-input" value={pick} aria-label="Answer" onChange={(e) => setPick(e.target.value)}>
              {list.map((a) => <option key={a.key} value={a.key}>#{a.key} {a.topic} ({a.correct ? 'right' : 'missed'})</option>)}
            </select>
          </label>
          <div className="adm-stage-row">
            <button type="button" className="pill small" disabled={!!busy || !pick} onClick={() => void run('score', `Answer #${ev} scored 0 (case 5)`, () => editScore(sid, ev, 0)).then(read)}>Score 0 (low)</button>
            <button type="button" className="pill small" disabled={!!busy || !pick} onClick={() => void run('score', `Answer #${ev} scored 100 (case 6)`, () => editScore(sid, ev, 100)).then(read)}>Score 100 (stronger)</button>
          </div>
        </>
      )}
    </Stage>
  )
}

function GoalCase({ cur, list, busy, onSave }: { cur?: string; list: { id: string; name: string }[]; busy: boolean; onSave: (g: string) => void }) {
  const [g, setG] = useState(cur ?? '')
  return (
    <Stage title="Goal" hint="A new goal swaps the courses and week sessions it needs.">
      <div className="adm-stage-row">
        <label className="ui-field adm-grow">
          <span className="ui-label">New goal</span>
          <select className="ui-input" value={g} aria-label="Goal" onChange={(e) => setG(e.target.value)}>
            {list.map((x) => <option key={x.id} value={x.id}>{x.name}{x.id === cur ? ' (now)' : ''}</option>)}
          </select>
        </label>
        <button type="button" className="pill small accent" disabled={busy || !g || g === cur} onClick={() => onSave(g)}>{busy ? 'Saving…' : 'Save'}</button>
      </div>
    </Stage>
  )
}

function BlockedCase({ busy, onTry }: { busy: boolean; onTry: (v: number) => void }) {
  const [v, setV] = useState('20')
  return (
    <Stage title="A limit the plan can’t meet" hint="Caps the credits left in the degree. A try only: nothing is saved. Try 0, below what the programme needs.">
      <form className="adm-stage-row" onSubmit={(e) => { e.preventDefault(); if (v !== '' && !busy) onTry(Number(v)) }}>
        <label className="ui-field adm-num">
          <span className="ui-label">Remaining credits</span>
          <input className="ui-input" type="number" min={0} max={200} value={v} aria-label="Remaining credits" onChange={(e) => setV(e.target.value)} />
        </label>
        <button type="submit" className="pill small accent" disabled={busy || v === ''}>{busy ? 'Trying…' : 'Try it'}</button>
      </form>
    </Stage>
  )
}

function OutcomeView({ o }: { o: Outcome }) {
  return (
    <div className="adm-out" role="status" aria-live="polite">
      {o.blocked ? (
        <>
          <p className="ui-status" data-state="failed">Refused. The plan stays at v{o.version}.</p>
          <dl className="adm-blocked">
            <div><dt>Blocked by</dt><dd><code>{o.blocked.by}</code></dd></div>
            <div><dt>Rule</dt><dd>{ruleWords(o.blocked.rule)}</dd></div>
            <div><dt>Nearest that works</dt><dd>{o.blocked.nearest}</dd></div>
          </dl>
        </>
      ) : o.failed ? (
        <p className="ui-status" data-state="failed">{o.title}: {o.note}</p>
      ) : (
        <>
          <p className="ui-status" data-state="done">{o.tried ? `${o.title}: the planner can meet it (a try only, nothing saved)` : `${o.title}: saved`}</p>
          {!o.tried && !o.diff.some((d) => d.startsWith('Plan version')) && <p className="adm-ver">Plan <span>v{o.from}</span> → <b>v{o.version}</b></p>}
          {o.diff.length ? <ul className="adm-diff">{o.diff.map((d) => <li key={d}>{d}</li>)}</ul> : <p className="muted">Before and after are the same plan.</p>}
          {o.log && !o.tried && <p className="adm-log"><span>Plan log, v{o.log.version}</span> {o.log.what}{o.log.why ? `. ${o.log.why}` : ''}</p>}
          {o.note && o.tried && <p className="muted">{o.note}</p>}
        </>
      )}
    </div>
  )
}
