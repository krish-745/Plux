/**
 * Admin (ADM-01…06): plain, and correct. Catalogue edits with an impact preview, the students, a time machine that
 * injects events so adaptation can be shown without months of use, what students flagged, and a reset to the seed.
 * Every event lands in the same change log the student sees on Home and in Plan's history.
 */
import LoadError from '@/api/LoadError'
import { SEM_END } from './calendar'
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { GlassSelect, toast } from '@/base/glass'
import { cx } from '@/base/cx'
import { NAMES, PERSONAS, journey, readiness, setProof, type PersonaId } from '@/base/journey'
import { useTrack } from '@/base/store'
import { add, dayLabel, history, log, resetAll } from './log'
import { AdminClock, EvalLab, JudgePresets, ProofRule, QuestionBank } from './AdminParts'
import { resetLab } from './evalLab'
import { BackendStatus, LiveFlags, LiveRowStats, LiveTag, LiveTimeMachine, RecentCalls } from './AdminLive'
import { liveStudents, type AdminStudents } from './adminApi'
import { sid } from '@/api/client'
import { hideUnbuilt } from '@/base/demoFlags'
import { demoLocked, isDemoStudent } from '@/api/demoStudents'
import { LiveCatalogue, LiveEvalBars, LiveJudgePresets, LiveProofRule } from './AdminLiveTabs'
import AdminCourses from './AdminCourses'
import AdminTurns from './AdminTurns'
import AdminEdits from './AdminEdits'
import { DemoRail, StudentPanel, appHref } from './AdminDemo'
import { loadDemoIds } from './adminDemoApi'
import { DEMO_STUDENTS } from '@/api/demoStudents'

/* The demo's own work first (the cases, the catalogue moves, what the agent did, the log of every edit); the tools a
   person running the demo seldom needs sit after them, quieter. Ids are the #admin/<id> routes and stay put. */
const TABS = [
  { id: 'students', t: 'Students and cases', main: true },
  { id: 'courses', t: 'Course changes', main: true },
  { id: 'turns', t: 'Agent turns', main: true },
  { id: 'edits', t: 'Edit log', main: true },
  { id: 'presets', t: 'Judge presets', main: false },
  { id: 'catalogue', t: 'Catalogue and bank', main: false },
  { id: 'system', t: 'System', main: false },
  { id: 'evals', t: 'Eval lab', main: false }
] as const
type Tab = (typeof TABS)[number]['id']
/** The demo build drops the tabs that hold only sample data (the judge presets run on sample personas; the catalogue tab is the sample bank). */
const SHOWN = TABS // the demo build shows these tabs too: live versions (AdminLiveTabs), never the sample ones
/** The part of the hash after `#admin/`, kept live. */
function useTab(): Tab {
  const read = (): Tab => {
    const t = location.hash.slice(1).split('/')[1]
    return SHOWN.some((x) => x.id === t) ? (t as Tab) : 'students'
  }
  const [tab, setTab] = useState(read)
  useEffect(() => {
    const on = () => setTab(read())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return tab
}

interface Row { code: string; t: string; credits: number; sem: number; feeds: string }
const CATALOGUE: Row[] = [
  { code: 'CS201', t: 'Data Structures', credits: 4, sem: 5, feeds: 'Arrays, Recursion, Search trees' },
  { code: 'CS204', t: 'Algorithms', credits: 4, sem: 5, feeds: 'Graphs, Timed sets' },
  { code: 'CS310', t: 'Operating Systems', credits: 4, sem: 5, feeds: 'Scheduling' },
  { code: 'CS340', t: 'Database Systems', credits: 4, sem: 6, feeds: 'Databases, System design' },
  { code: 'CS330', t: 'Computer Networks', credits: 3, sem: 6, feeds: 'Networks, Distributed basics' },
  { code: 'MG305', t: 'Product Management', credits: 3, sem: 6, feeds: 'Metrics, Prioritising, Picking a segment' },
  { code: 'DS210', t: 'Design Thinking', credits: 3, sem: 5, feeds: 'Framing a problem, Prototyping' }
]
/** ADM-02, from the sample data: the plans whose cards are taught by this course. Only the sample plans exist here;
 *  the 60 seed students arrive with stream 3's data. */
export const plansUsing = (code: string) => (Object.keys(PERSONAS) as PersonaId[]).filter((id) => PERSONAS[id].branches.some((b) => [...b.skills, b.more].some((s) => s.courses.some((c) => c.code === code))))
const CAP = 24
/** The one rule this page can check in code today: a semester's catalogue credits stay within the cap. */
export function recheck(rows: Row[], sem: number) {
  const total = rows.filter((r) => r.sem === sem).reduce((a, r) => a + r.credits, 0)
  return { sem, total, ok: total <= CAP }
}

const STUDENTS: { id: PersonaId; name: string }[] = [
  { id: 'sde', name: 'Riya' },
  { id: 'pm', name: 'Founder sample' }
]
/** A fixture persona drives the sample screens (journey.personaId); a live backend id is a student id (funda.sid). */
const isPersona = (id: string): id is PersonaId => STUDENTS.some((s) => s.id === id)
const personaName = () => STUDENTS.find((s) => s.id === journey.personaId)?.name ?? NAMES[journey.personaId] ?? 'The selected student'

type Event = { id: string; t: string; run: () => void }
const EVENTS = (): Event[] => {
  const sde = journey.personaId === 'sde'
  return [
    { id: 'weak', t: 'A weak quiz', run: () => {
      setProof(sde ? 'bst' : 'interviews', 'practising', '1 of 4 on a quiz')
      add({ tier: 1, title: sde ? 'Two more Search trees sessions this week' : 'One more interview drill this week', why: `1 of 4 on ${dayLabel(log.today)}’s quiz. I’ll teach it a different way, starting from the step that slipped.`, source: 'From a quiz', state: 'applied' })
    } },
    { id: 'strong', t: 'A strong quiz', run: () => {
      setProof(sde ? 'graphs' : 'segments', 'proven', '4 of 4 on a quiz')
      add({ tier: 1, title: sde ? 'Graphs is proven, so I took its lessons out' : 'Picking a segment is proven, so I took its lessons out', why: '4 of 4 on the quiz. No point teaching what you know.', source: 'From a quiz', state: 'applied' })
    } },
    { id: 'grades', t: 'Grades entered', run: () => add({ tier: 2, title: sde ? 'Your Data Structures grade is in' : 'Your Design Thinking grade is in', why: 'An A−. I raised the evidence on the cards it feeds and kept the rest of the plan.', source: 'From your grades', state: 'applied' }) },
    { id: 'goal', t: 'A goal change', run: () => add({ tier: 3, title: sde ? 'Change your goal to ML engineer?' : 'Change your goal to product manager?', why: sde ? 'You said you’re leaning to ML. This adds a Maths branch and keeps 7 of your cards.' : 'You said you’d rather join a startup first. This keeps all your customer cards.', source: 'You said so in chat', state: 'proposed', alt: { title: 'Try ML as a second journey for three weeks', why: 'A trial hand first. Your SDE plan keeps its hours.' } }) },
    { id: 'hours', t: 'Fewer hours', run: () => add({ tier: 2, title: 'Your week is lighter: 4 hours instead of 6', why: 'Exams are on. I moved the stretch cards to January and kept every review.', source: 'You changed your hours', state: 'applied' }) },
    { id: 'moved', t: 'A moved course', run: () => add({ tier: 2, title: 'OS lab moved to Thursday', why: 'The institute moved the slot, so your Thursday session would clash. I’d move it to Friday.', source: 'Institute calendar', state: 'proposed', alt: { title: 'Fold Thursday’s session into Wednesday', why: 'One longer session instead of two short ones.' } }) }
  ]
}

const SEMS = [4, 5, 6, 7, 8].map((s) => ({ value: String(s), label: `Sem ${s}` }))

/** 'S028 · Year 2 · Software engineer' from the backend's long label. */
/** the route writes the programme in capitals ("B.TECH MECHANICAL ENGINEERING"); cards write it as the pass does ("B.Tech Mechanical Engineering") */
export const normalCase = (label: string) => label.replace(/\b[A-Z][A-Z.]{2,}\b/g, (w) => (w === 'AND' || w === 'OF' ? w.toLowerCase() : w.split('.').map((p) => (p ? p[0] + p.slice(1).toLowerCase() : p)).join('.')))
const shortStudent = (id: string, label: string) => {
  const year = /year (\d)/.exec(label)?.[1]
  const goal = /goal: (.*)$/.exec(label)?.[1]
  return [id, year && `Year ${year}`, goal].filter(Boolean).join(' · ')
}

export default function AdminScreen() {
  useTrack(journey, log)
  const [rows, setRows] = useState(CATALOGUE)
  const [liveStudentData, setLiveStudentData] = useState<AdminStudents | null>(null)
  const [liveSid, setLiveSid] = useState(() => sid())
  const [edit, setEdit] = useState<Row | null>(null)
  const [saved, setSaved] = useState('')
  const tab = useTab()
  const isLive = !!liveStudentData?.students.some((x) => x.id === liveSid) && !isPersona(liveSid)
  const labelOf = (id: string) => normalCase(liveStudentData?.students.find((x) => x.id === id)?.label ?? '')

  const [demoIds, setDemoIds] = useState<string[]>([...DEMO_STUDENTS])
  useEffect(() => { void loadDemoIds().then(setDemoIds) }, [])
  useEffect(() => {
    /* Sample personas always show (they drive the sample screens); live students join them when the backend answers. */
    void liveStudents({ students: [] }).then((result) => setLiveStudentData(result.data))
  }, [])

  function save() {
    if (!edit) return
    const before = rows.find((r) => r.code === edit.code)!
    setRows((rs) => rs.map((r) => (r.code === edit.code ? edit : r)))
    const next = rows.map((r) => (r.code === edit.code ? edit : r))
    const plans = plansUsing(edit.code)
    const check = recheck(next, edit.sem)
    const verdict = check.ok ? `Sem ${check.sem} is at ${check.total} of ${CAP} credits, within the cap.` : `Sem ${check.sem} is now at ${check.total} credits, over the ${CAP}-credit cap.`
    if (plans.includes(journey.personaId))
      add({ tier: check.ok ? 1 : 2, title: `${edit.t} changed in the catalogue`, why: `${edit.credits !== before.credits ? `Now ${edit.credits} credits.` : ''}${edit.sem !== before.sem ? ` Now offered in Sem ${edit.sem}.` : ''} ${verdict}`.trim(), source: 'Admin catalogue edit', state: check.ok ? 'applied' : 'proposed' })
    setSaved(`Sample only, nothing sent to the backend. ${plans.length ? `${plans.length} of ${Object.keys(PERSONAS).length} sample plans use ${edit.code}; checked: ${verdict}${plans.includes(journey.personaId) ? ' The selected student has a change card.' : ''}` : `No sample plan uses ${edit.code}, so no plan changed.`}`)
    setEdit(null)
  }
  /** Select: a fixture persona switches the sample journey; a live student becomes the sid every live screen reads. */
  function select(id: string) {
    if (isPersona(id)) {
      journey.personaId = id
      return
    }
    try { localStorage.setItem('funda.sid', id) } catch { /* storage blocked: the choice lasts for this page */ }
    setLiveSid(id)
    toast.success(`${id} is the live student now`, { description: demoLocked() && !isDemoStudent(id) ? 'This student is only in the admin view.' : 'Today, Plan and the rest load this student.' })
  }
  const selected = (id: string) => (isPersona(id) ? journey.personaId === id : liveSid === id)
  function fire(e: Event) {
    e.run()
    toast.success(`${e.t} injected on ${dayLabel(log.today)}`, { description: `${personaName()} has a new change card.`, action: { label: 'See it', onAction: () => (location.hash = 'today') } })
  }
  const flagged = [...log.flags, ...log.objections, ...log.corrections, ...log.memories].sort((a, b) => b.day - a.day)

  return (
    <main className="mv-admin" data-req="ADM">
      <LoadError what="the admin console" />
      <header className="mv-a-head">
        <div className="adm-title">
          {!hideUnbuilt && <small>Admin · sample parts are marked</small>}
          <h1>Plux admin</h1>
          <LiveTag />
        </div>
        {isLive ? (
          <a className="pill small" href={appHref(liveSid)} target="_blank" rel="noopener">
            Open {liveSid}’s app <Icon name="arrow" size={14} className="adm-out-arrow" />
          </a>
        ) : (
          <a className="pill small" href="#today">Open the student view</a>
        )}
      </header>
      <nav className="adm-nav" aria-label="Admin">
        {[true, false].map((main) => (
          <div key={String(main)} className={cx('adm-tabs', !main && 'quiet')}>
            {SHOWN.filter((t) => t.main === main).map((t) => (
              <a key={t.id} href={`#admin/${t.id}`} className={cx('adm-tab', { on: tab === t.id })} aria-current={tab === t.id ? 'page' : undefined}>
                {t.t}
              </a>
            ))}
          </div>
        ))}
      </nav>
      {tab === 'presets' && (hideUnbuilt ? <LiveJudgePresets key={liveSid} sid={liveSid} /> : <JudgePresets />)}
      {tab === 'courses' && <AdminCourses />}
      {tab === 'edits' && <AdminEdits />}
      {tab === 'turns' && (
        <>
          <header className="at-head">
            <div><h2>Agent turns</h2><p>What the Plux agent did on each turn for one student: tools, notes, memory, checks and model calls.</p></div>
            {liveStudentData && (
              <label className="at-pick">Student
                <select value={liveSid} onChange={(e) => { setLiveSid(e.target.value); try { localStorage.setItem('funda.sid', e.target.value) } catch { /* private mode */ } }}>
                  {liveStudentData.students.map((x) => <option key={x.id} value={x.id}>{shortStudent(x.id, normalCase(x.label))}</option>)}
                </select>
              </label>
            )}
          </header>
          <AdminTurns sid={liveSid} />
        </>
      )}
      {tab === 'system' && (
        <>
          <BackendStatus />
          {hideUnbuilt ? <LiveProofRule /> : <ProofRule />}
        </>
      )}
      {tab === 'evals' && (
        <>
          <RecentCalls />
          {hideUnbuilt ? <LiveEvalBars /> : <EvalLab />}
        </>
      )}

      {tab === 'students' && (
      <div className="adm-room">
        <DemoRail
          cards={demoIds.map((id) => ({ id, label: labelOf(id) }))}
          others={(liveStudentData?.students ?? []).filter((x) => !demoIds.includes(x.id)).map((x) => ({ id: x.id, label: normalCase(x.label) }))}
          sel={liveSid}
          onPick={select}
          onReset={() => { resetAll(); resetLab(); setRows(CATALOGUE); setSaved('') }}
        />
        <div className="adm-main">
          {isLive ? <StudentPanel key={liveSid} sid={liveSid} label={labelOf(liveSid)} /> : (
            <p className="muted">{liveStudentData ? 'Pick a student on the left to run the cases on them.' : 'Reading the students…'}</p>
          )}

          <div className="adm-folds">
          <details className="adm-more" data-req="ADM-04">
            <summary>Time machine <span className="adm-sum-note">move {isLive ? liveSid : 'the student'} forward in time</span></summary>
        {!hideUnbuilt && (
          <p className="muted">
          It is {dayLabel(log.today)} for the selected student{log.today ? `, ${log.today} days ahead of the real date` : ''}. Move forward with a simulated student, then inject what happened.
        </p>
        )}
        {!hideUnbuilt && <>
        <p className="adm-sample" role="note">Sample: the clock, the jump and the injected events below change the sample personas in this browser only.</p>
        <AdminClock />
        <div className="mv-row">
          <button
            className="pill small"
            onClick={() => {
              log.today = Math.max(log.today, SEM_END)
              add({ tier: 3, title: 'Checkpoint: end of Sem 5', why: 'Time to look at both journeys side by side and choose how they share your week.', source: 'Institute calendar', state: 'proposed', href: '#fork' })
              toast.success('Jumped to the end of Sem 5', { description: 'The checkpoint is on Home.', action: { label: 'See it', onAction: () => (location.hash = 'today') } })
            }}
          >
            Jump to semester end
          </button>
        </div>
        <div className="mv-row">
          {EVENTS().map((e) => (
            <button key={e.id} className="pill small" onClick={() => fire(e)}>
              <Icon name="bolt" size={14} /> {e.t}
            </button>
          ))}
        </div>
        </>}
        {/* Only a live student from the list: never a stale or default id the admin didn't see. key: a new student starts clean. */}
        {liveStudentData?.students.some((x) => x.id === liveSid) && !isPersona(liveSid)
          ? <LiveTimeMachine key={liveSid} sid={liveSid} />
          : <p className="muted">Select a live student above to run the backend’s time machine.</p>}
          </details>

          <details className="adm-more">
            <summary>Flags from students</summary>
            {!hideUnbuilt && (
              flagged.length === 0 ? (
                <p className="muted">Nothing yet. Flags from the Board and objections from You land here.</p>
              ) : (
                <ul className="mv-flags">
                  {flagged.map((f) => (
                    <li key={f.id}>
                      <b>{f.what}</b> <small>{f.detail ? `${f.detail} · ` : ''}{NAMES[f.persona]} · {dayLabel(f.day)}</small>
                    </li>
                  ))}
                </ul>
              )
            )}
            <LiveFlags />
          </details>

          <details className="adm-more" data-req="ADM-03">
            <summary>Every student <span className="adm-sum-note">readiness and plan changes</span></summary>
        <table className="mv-table plain">
          <thead>
            <tr>
              <th>Student</th>
              <th>Goal</th>
              <th>Readiness</th>
              <th>Plan changes</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {[...(hideUnbuilt ? [] : STUDENTS).map((s) => ({ id: s.id as string, label: s.name })), ...(liveStudentData?.students ?? []).filter((s) => !isPersona(s.id))].map((s) => (
              <tr key={s.id} className={cx({ on: selected(s.id) })}>
                <td>{isPersona(s.id) ? s.label : s.id}</td>
                {/* Live rows: readiness from GET /api/admin/lab/readiness, plan changes from GET /api/admin/journey/{sid}, per row on demand.
                    GAP: one call for the whole table needs readiness and change count on GET /api/admin/students (patch in the ADMIN report). */}
                <td>{isPersona(s.id) ? `${NAMES[s.id]} (sample)` : normalCase(s.label)}</td>
                {isPersona(s.id) ? (
                  <>
                    <td>{journey.personaId === s.id ? `${readiness()}%` : '—'}</td>
                    <td>{log.changes.filter((c) => c.persona === s.id).length}</td>
                  </>
                ) : <LiveRowStats id={s.id} auto={liveSid === s.id} />}
                <td>
                  {selected(s.id) ? (
                    <span className="mv-tag">Selected</span>
                  ) : (
                    <button className="pill small" onClick={() => select(s.id)}>
                      Select
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!hideUnbuilt && (
        <details className="mv-ev">
          <summary>Plan history for {personaName()}, with reasons (sample)</summary>
          <ul>
            {history().map((c) => (
              <li key={c.id}>
                <b>{dayLabel(c.day)}</b> {c.title}. <small>{c.why} ({c.source}, {c.state})</small>
              </li>
            ))}
          </ul>
        </details>
        )}
          </details>
          </div>
        </div>
      </div>
      )}
      {tab === 'catalogue' && (
      <>
      {!hideUnbuilt && (
      <section data-req="ADM-01 ADM-02">
        <h2>Catalogue: courses (sample)</h2>
        <p className="adm-sample" role="note">Sample rows; an edit here is not saved. Real catalogue edits, with their impact preview, are in <a href="#admin/courses">Course changes</a>.</p>
        <table className="mv-table plain">
          <thead>
            <tr>
              <th>Code</th>
              <th>Course</th>
              <th>Credits</th>
              <th>Offered</th>
              <th>Feeds these cards</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) =>
              edit?.code === r.code ? (
                <tr key={r.code} className="on">
                  <td>{r.code}</td>
                  <td>{r.t}</td>
                  <td>
                    <input type="number" min={1} max={6} value={edit.credits} aria-label="Credits" onChange={(e) => setEdit({ ...edit, credits: Number(e.target.value) || 1 })} />
                  </td>
                  <td>
                    <GlassSelect className="adm-sem" label={<span className="tw:sr-only">Semester</span>} options={SEMS} value={String(edit.sem)} onValueChange={(v) => v && setEdit({ ...edit, sem: Number(v) })} />
                  </td>
                  <td>{r.feeds}</td>
                  <td />
                </tr>
              ) : (
                <tr key={r.code}>
                  <td>{r.code}</td>
                  <td>{r.t}</td>
                  <td>{r.credits}</td>
                  <td>Sem {r.sem}</td>
                  <td>{r.feeds}</td>
                  <td>
                    <button className="pill small" disabled={!!edit} onClick={() => (setEdit({ ...r }), setSaved(''))}>
                      <Icon name="pen" size={13} /> Edit
                    </button>
                  </td>
                </tr>
              )
            )}
          </tbody>
        </table>
        {edit && (
          <div className="mv-impact" role="status" data-req="ADM-02">
            <Icon name="spark" size={18} />
            <span>
              <b>
                {plansUsing(edit.code).length} of {Object.keys(PERSONAS).length} sample plans use {edit.code}.
              </b>{' '}
              Saving checks the credit cap for Sem {edit.sem} ({recheck(rows.map((r) => (r.code === edit.code ? edit : r)), edit.sem).total} of {CAP} credits) and gives an affected student a change card. Other rules are checked once the planner is connected.
            </span>
            <button className="pill small accent" onClick={save}>
              Save
            </button>
            <button className="pill small" onClick={() => setEdit(null)}>
              Cancel
            </button>
          </div>
        )}
        {saved && <p className="mv-ok">{saved}</p>}
      </section>
      )}

      {hideUnbuilt ? <LiveCatalogue /> : <QuestionBank />}
      </>
      )}
    </main>
  )
}
