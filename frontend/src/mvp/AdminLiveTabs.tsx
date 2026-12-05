/**
 * Admin tabs that were sample-only and are now read from the backend (shown under the demo flag):
 * judge presets (POST /api/admin/lab/presets/{preset}, previews on throwaway copies), the catalogue and question bank
 * (GET /api/admin/lab/catalogue/*), the proof rule (GET /api/admin/lab/proof-rule) and the eval bars
 * (GET /api/admin/lab/eval-bars, the recorded runs in evals/out).
 */
import { useState } from 'react'
import { ApiError, get, post } from '@/api/client'
import { errorText, useLive, type Live } from './adminApi'

function Wait({ v }: { v: Live<unknown> }) {
  if (v.state === 'loading') return <p className="muted">Loading…</p>
  if (v.state === 'error') return <p className="muted" role="alert">{v.error}</p>
  return null
}
const enc = encodeURIComponent
const PAGE = 25

/* ── judge presets ── */

type PresetId = 'up' | 'down' | 'hours' | 'course' | 'goal' | 'new'
const PRESETS: { id: PresetId; t: string; needs: 'topic' | 'course' | 'goal' | null }[] = [
  { id: 'up', t: 'Score up', needs: 'topic' },
  { id: 'down', t: 'Score down', needs: 'topic' },
  { id: 'hours', t: 'Half the hours', needs: null },
  { id: 'course', t: 'Drop a course', needs: 'course' },
  { id: 'goal', t: 'Change goal', needs: 'goal' },
  { id: 'new', t: 'Fresh student', needs: null }
]
interface PresetOut { status: string; checks?: Record<string, boolean>; diff?: Record<string, unknown>; source_version?: number | null; before?: { version: number | null } | null; after?: { version: number | null } | null; detail?: { blocked_by?: string; nearest?: string | null }; week?: { minutes?: number } | null }
interface Week { blocks: { topic: string; topic_name: string }[] }

export function LiveJudgePresets({ sid }: { sid: string }) {
  const week = useLive(() => get<{ week: Week | null }>(`/api/admin/lab/first-week?student_id=${enc(sid)}`))
  const goals = useLive(() => get<{ id: string; name: string }[]>('/api/admin/lab/goals'))
  const courses = useLive(() => get<{ rows: { code: string; name: string }[] }>('/api/admin/lab/catalogue/courses?limit=200'))
  const [pick, setPick] = useState({ topic: '', course: '', goal: '' })
  const [res, setRes] = useState<{ id: PresetId; out?: PresetOut; error?: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const topics = week.state === 'ok' ? week.data.week?.blocks ?? [] : []
  async function run(id: PresetId, needs: 'topic' | 'course' | 'goal' | null) {
    const body: Record<string, string> = { student_id: sid }
    if (needs && !pick[needs]) { setRes({ id, error: `Pick a ${needs} first.` }); return }
    if (needs) body[needs === 'goal' ? 'goal_id' : needs] = pick[needs]
    setBusy(true)
    try { setRes({ id, out: await post<PresetOut>(`/api/admin/lab/presets/${id}`, body) }) } catch (e) {
      if (e instanceof ApiError && e.status === 409) { try { setRes({ id, out: JSON.parse(e.body) as PresetOut }); setBusy(false); return } catch { /* fall through */ } }
      setRes({ id, error: errorText(e) })
    }
    setBusy(false)
  }
  return (
    <section data-req="R-053">
      <h2>Judge presets</h2>
      <p className="muted">Live: each preset runs on a throwaway copy of {sid} on the real engine. Nothing changes for the student.</p>
      <div className="mv-row">
        <select aria-label="Topic" value={pick.topic} onChange={(e) => setPick({ ...pick, topic: e.target.value })}>
          <option value="">Topic (this week)</option>
          {topics.map((b) => <option key={b.topic} value={b.topic}>{b.topic_name}</option>)}
        </select>
        <select aria-label="Course" value={pick.course} onChange={(e) => setPick({ ...pick, course: e.target.value })}>
          <option value="">Course</option>
          {(courses.state === 'ok' ? courses.data.rows : []).map((c) => <option key={c.code} value={c.code}>{c.code} {c.name}</option>)}
        </select>
        <select aria-label="Goal" value={pick.goal} onChange={(e) => setPick({ ...pick, goal: e.target.value })}>
          <option value="">Goal</option>
          {(goals.state === 'ok' ? goals.data : []).map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </div>
      <div className="mv-row">
        {PRESETS.map((p) => <button key={p.id} type="button" className="pill small" disabled={busy} onClick={() => void run(p.id, p.needs)}>{p.t}</button>)}
      </div>
      {res?.error && <p className="muted" role="alert">{res.error}</p>}
      {res?.out && (
        <div role="status">
          {res.out.status === 'blocked' ? (
            <p><b>Blocked by the engine.</b> {res.out.detail?.blocked_by}{res.out.detail?.nearest ? ` ${res.out.detail.nearest}` : ''}</p>
          ) : (
            <>
              <p><b>Preview:</b> plan version {res.out.before?.version ?? '—'} to {res.out.after?.version ?? '—'}{res.out.week?.minutes != null ? `, ${res.out.week.minutes} min this week` : ''}.</p>
              <table className="mv-table plain">
                <thead><tr><th>Check</th><th>Result</th></tr></thead>
                <tbody>{Object.entries(res.out.checks ?? {}).map(([k, v]) => <tr key={k}><td>{k.replace(/_/g, ' ')}</td><td>{v ? 'Pass' : 'Fail'}</td></tr>)}</tbody>
              </table>
              {res.out.diff && <details className="mv-ev"><summary>Plan diff</summary><pre>{JSON.stringify(res.out.diff, null, 1).slice(0, 4000)}</pre></details>}
            </>
          )}
        </div>
      )}
    </section>
  )
}

/* ── catalogue and question bank ── */

interface Summary { courses: number; questions: number; by_trust: Record<string, number>; needs_figure: number }
interface CoursePage { total: number; rows: { code: string; name: string; credits: number | null; semester: number; course_type: string; has_lab: boolean }[] }
interface QuestionPage { total: number; rows: { id: string; text: string | null; format: string | null; trust: string; needs_figure: boolean }[] }

function Pager({ total, offset, set }: { total: number; offset: number; set: (n: number) => void }) {
  return (
    <div className="mv-row">
      <button type="button" className="pill small" disabled={offset <= 0} onClick={() => set(Math.max(0, offset - PAGE))}>Previous</button>
      <small>{total === 0 ? 0 : offset + 1} to {Math.min(total, offset + PAGE)} of {total}</small>
      <button type="button" className="pill small" disabled={offset + PAGE >= total} onClick={() => set(offset + PAGE)}>Next</button>
    </div>
  )
}

export function LiveCatalogue() {
  const sum = useLive(() => get<Summary>('/api/admin/lab/catalogue/summary'))
  const [trust, setTrust] = useState('all')
  const [fig, setFig] = useState(false)
  const [qOff, setQOff] = useState(0)
  const [cOff, setCOff] = useState(0)
  return (
    <>
      <section data-req="ADM-01">
        <h2>Catalogue and question bank</h2>
        <p className="muted">Live, read only. Edits with an impact preview are in <a href="#admin/courses">Course changes</a>.</p>
        {sum.state !== 'ok' ? <Wait v={sum} /> : (
          <ul className="mv-flags">
            <li><b>Courses</b> <small>{sum.data.courses}</small></li>
            <li><b>Questions</b> <small>{sum.data.questions}, {sum.data.needs_figure} need a figure</small></li>
            {Object.entries(sum.data.by_trust).map(([t, n]) => <li key={t}><b>{t}</b> <small>{n}</small></li>)}
          </ul>
        )}
      </section>
      <CoursesRead key={cOff} off={cOff} setOff={setCOff} />
      <section data-req="R-026 R-039">
        <h2>Questions</h2>
        <div className="mv-row">
          <select aria-label="Trust" value={trust} onChange={(e) => { setTrust(e.target.value); setQOff(0) }}>
            {['all', 'proposed', 'machine-checked', 'person-checked', 'calibrated'].map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <label><input type="checkbox" checked={fig} onChange={(e) => { setFig(e.target.checked); setQOff(0) }} /> Needs a figure only</label>
        </div>
        <QuestionsTable trust={trust} fig={fig} off={qOff} setOff={setQOff} />
      </section>
    </>
  )
}

function CoursesRead({ off, setOff }: { off: number; setOff: (n: number) => void }) {
  const v = useLive(() => get<CoursePage>(`/api/admin/lab/catalogue/courses?limit=${PAGE}&offset=${off}`))
  return (
    <section>
      <h2>Courses</h2>
      {v.state !== 'ok' ? <Wait v={v} /> : (
        <>
          <table className="mv-table plain">
            <thead><tr><th>Code</th><th>Course</th><th>Credits</th><th>Sem</th><th>Type</th></tr></thead>
            <tbody>{v.data.rows.map((c) => <tr key={c.code}><td>{c.code}</td><td>{c.name}</td><td>{c.credits ?? '—'}</td><td>{c.semester}</td><td>{c.course_type}{c.has_lab ? ' + lab' : ''}</td></tr>)}</tbody>
          </table>
          <Pager total={v.data.total} offset={off} set={(n) => { setOff(n) }} />
        </>
      )}
    </section>
  )
}

function QuestionsTable({ trust, fig, off, setOff }: { trust: string; fig: boolean; off: number; setOff: (n: number) => void }) {
  // key on the filters so a new filter or page starts a fresh read
  return <QuestionsRead key={`${trust}|${fig}|${off}`} trust={trust} fig={fig} off={off} setOff={setOff} />
}
function QuestionsRead({ trust, fig, off, setOff }: { trust: string; fig: boolean; off: number; setOff: (n: number) => void }) {
  const v = useLive(() => get<QuestionPage>(`/api/admin/lab/catalogue/questions?trust=${enc(trust)}&figures_only=${fig}&limit=${PAGE}&offset=${off}`))
  if (v.state !== 'ok') return <Wait v={v} />
  return (
    <>
      <table className="mv-table plain">
        <thead><tr><th>Question</th><th>Format</th><th>Trust</th><th>Figure</th></tr></thead>
        <tbody>{v.data.rows.map((q) => <tr key={q.id}><td>{q.text || q.id}</td><td>{q.format ?? '—'}</td><td>{q.trust}</td><td>{q.needs_figure ? 'Needs one' : '—'}</td></tr>)}</tbody>
      </table>
      <Pager total={v.data.total} offset={off} set={setOff} />
    </>
  )
}

/* ── proof rule (System tab) ── */

interface ProofOut { preset: string; rule_text: string; params: Record<string, unknown> }
export function LiveProofRule() {
  const v = useLive(() => get<ProofOut>('/api/admin/lab/proof-rule'))
  return (
    <section data-req="R-025">
      <h2>Proof rule</h2>
      {v.state !== 'ok' ? <Wait v={v} /> : (
        <>
          <p>{v.data.rule_text}</p>
          <ul className="mv-flags">{Object.entries(v.data.params).map(([k, x]) => <li key={k}><b>{k}</b> <small>{String(x)}</small></li>)}</ul>
        </>
      )}
    </section>
  )
}

/* ── eval lab bars ── */

interface Bar { id: string; title: string; source: string; now: number | null; bar: number | null; unit: string; status: string; detail: string }
const pct = (x: number | null) => (x == null ? '—' : `${Math.round(x * 100)}%`)
export function LiveEvalBars() {
  const v = useLive(() => get<{ bars: Bar[]; generated_at?: string | null }>('/api/admin/lab/eval-bars'))
  return (
    <section data-req="EVL-06">
      <h2>Bars</h2>
      <p className="muted">Recorded runs from the repo’s eval outputs{v.state === 'ok' && v.data.generated_at ? `, lever run ${v.data.generated_at.slice(0, 10)}` : ''}.</p>
      {v.state !== 'ok' ? <Wait v={v} /> : v.data.bars.length === 0 ? <p className="muted">No eval outputs on this server.</p> : (
        <table className="mv-table plain">
          <thead><tr><th>Eval</th><th>Now</th><th>Bar</th><th>Result</th><th>Detail</th></tr></thead>
          <tbody>{v.data.bars.map((b) => <tr key={b.id}><td>{b.title}</td><td>{pct(b.now)}</td><td>{pct(b.bar)}</td><td>{b.status}</td><td>{b.detail}</td></tr>)}</tbody>
        </table>
      )}
    </section>
  )
}
