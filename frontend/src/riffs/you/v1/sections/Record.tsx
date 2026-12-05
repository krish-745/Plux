/**
 * Your record (T198, T199, T205, OUT-14): the terms as a row of objects, the picked one's courses under it, each
 * grade editable in a popover with its revisions kept. An edit answers with what moved in the plan, and Undo.
 * Add a term reads a transcript (consent, reading, then only the new or changed rows) or takes typed rows.
 * Beside it the runway: credits, the rules with their sources, and the completed CGPA kept apart from the projection.
 * An unknown CGPA is asked for, never assumed. Grades shape the plan; only checks make something Proven.
 */
import { useEffect, useState, type CSSProperties, type FormEvent } from 'react'
import UnderTabs from '../Tabs'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CREDITS, GRADES, GRADE_POINT, RECORD, RECORD_TERMS, RULES, TERMS, type Grade, type Row } from '../data'
import { nowTerm, you } from '../state'
import { addTypedRow, cgpa, importConfirm, importDrop, importEdit, importFix, importPick, importStep, record, reloadRecord, setGrade, undoGrade } from '../record'
import { addRecordRow, more, saveCgpa, underTest } from '../api-more'
import { errorAt, prefs } from '../errors'
import { ACCEPT, LETTERS, problem, ready as transcriptReady, type EditRow } from '@/riffs/onboarding/v4/transcript'
import { hideUnbuilt } from '@/base/demoFlags'

const termSpi = (term: string) => {
  const rows = record.rows.filter((r) => r.term === term && r.grade)
  const cr = rows.reduce((a, r) => a + r.cr, 0)
  return cr ? (rows.reduce((a, r) => a + GRADE_POINT[r.grade!] * r.cr, 0) / cr).toFixed(2) : null
}

function GradePick({ r }: { r: Row }) {
  const [open, setOpen] = useState(false)
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger className={cx('yr-grade-t', !r.grade && 'empty')} aria-label={`${r.code} grade`}>{r.grade ?? 'Add'}</PopoverTrigger>
      <PopoverContent className="ui-pop yr-gradepop" side="bottom" align="end" sideOffset={8}>
        <div className="yr-gradegrid">
          {GRADES.map((g) => <button key={g} type="button" className={cx('pill small ghosted', r.grade === g && 'picked')} onClick={() => { setGrade(r.id, g as Grade); setOpen(false) }}>{g}</button>)}
        </div>
        {r.revs.length > 0 && (
          <ul className="yr-revs">
            {r.revs.map((v, k) => <li key={k}><span className="num">{v.day}</span> was {v.was ?? 'empty'} · {v.by}</li>)}
          </ul>
        )}
      </PopoverContent>
    </Popover>
  )
}

function Terms() {
  useTrack(record, more, prefs)
  // live: a term has a record when the backend has rows for it
  const recordTerms: readonly string[] = more.record.live ? [...new Set(record.rows.map((r) => r.term))] : RECORD_TERMS
  return (
    <UnderTabs
      className="yr-terms"
      label="Terms"
      value={record.term}
      onChange={(t) => (record.term = t)}
      items={TERMS.map((t) => {
        const has = recordTerms.includes(t.n)
        const spi = has ? termSpi(t.n) : null
        return {
          value: t.n,
          disabled: !has && t.state !== 'now',
          className: cx('yr-term', t.state),
          label: <><span className="yr-term-n">{t.n}</span><b className="num">{spi ?? (t.state === 'now' ? 'Now' : '—')}</b></>,
        }
      })}
    />
  )
}

function Courses() {
  useTrack(record, you)
  const rows = record.rows.filter((r) => r.term === record.term)
  const now = record.term === nowTerm()
  return (
    <div className="yr-courses">
      {now ? <p className="yr-faint">{record.term} is under way. Its grades land here when the term ends.</p> : (
        <table className="yr-table">
          <thead><tr><th>Course</th><th className="num">Credits</th><th>Source</th><th className="yr-r">Grade</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><b>{r.code}</b> {r.t}{r.backlog && <span className="ui-status yr-flag" data-state="done">Backlog, cleared</span>}{r.repeat && <span className="ui-status yr-flag" data-state="idle">Repeat</span>}</td>
                <td className="num">{r.cr}</td>
                <td className="yr-faint">{r.source === 'transcript' ? 'Transcript' : r.source === 'typed' ? 'You typed it' : 'Admin'}{r.revs.length ? ` · ${r.revs.length} edit${r.revs.length > 1 ? 's' : ''}` : ''}</td>
                <td className="yr-r"><GradePick r={r} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {errorAt('record') && <p className="yr-receipt" role="alert">{errorAt('record')}</p>}
      <p className="yr-replan" aria-live="polite">
        {record.replan ? <><span className="ui-status" data-state="needs">Plan moved</span><span>{record.replan.line}</span><button type="button" className="yr-link" onClick={undoGrade}><Icon name="undo" size={14} />Undo</button></> : <span className="yr-faint">Grades shape your plan. Only checks make something Proven.</span>}
      </p>
    </div>
  )
}

// GAP: typed rows stay sample here: a typed row needs a grade before POST /record (RecordAdd requires grade, credits,
// result). The rules list is sample too. The transcript import is live when the record is: it uses the same client as
// onboarding (onboarding/v4/transcript.ts: POST /record/upload, then /record/confirm); only a sample view shows sample rows.
/** T205: a new term from a transcript, or typed. The file is read, then dropped; only confirmed rows are kept. */
function Import() {
  useTrack(record)
  const f = record.importFlow
  if (f.step === 'idle') return (
    <div className="yr-import idle">
      {!hideUnbuilt && (
        <button type="button" className="pill small matte" disabled data-tip="Reading a transcript file is coming. The rows it would show here are a preview, so it is switched off."><Icon name="plus" size={14} />Add a term from a transcript (coming)</button>
      )}
      <button type="button" className="yr-link" onClick={() => addTypedRow(record.term)}>Type a course instead</button>
    </div>
  )
  return (
    <div className="yr-import">
      {f.step === 'consent' && <>
        <p><b>Read your transcript?</b> The file goes to the AI model to be read, once. It isn’t stored. Plux shows you what it read, and only rows you confirm are kept.</p>
        {f.error && <p className="yr-faint" role="alert">{f.error}</p>}
        <span className="yr-prop-acts">
          {more.record.live ? (
            <label className="pill small matte accent" style={{ position: 'relative', cursor: 'pointer' }}>
              Choose a PDF or photo
              <input type="file" accept={ACCEPT} style={{ position: 'absolute', inset: 0, opacity: 0, cursor: 'pointer' }} aria-label="Transcript file" onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void importPick(file) }} />
            </label>
          ) : <button type="button" className="pill small matte accent" onClick={() => importStep('reading')}>Choose the PDF</button>}
          <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Not now</button>
        </span>
      </>}
      {f.step === 'reading' && <p><span className="ui-status" data-state="working">{more.record.live ? 'Reading your file' : 'Reading 2 pages'}</span></p>}
      {f.step === 'review' && more.record.live && <>
        <p><b>{f.edit.length} rows to look at.</b> <span className="yr-faint">Fix anything marked, then confirm. Nothing is saved before that.</span></p>
        <ul className="yr-import-rows">
          {f.edit.map((x) => (
            <li key={x.id} data-low={x.low || undefined}>
              <span>
                <select aria-label="Semester" value={x.term ?? ''} onChange={(e) => importEdit(x.id, { term: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">Sem ?</option>
                  {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => <option key={n} value={n}>Sem {n}</option>)}
                </select>{' '}
                <input aria-label="Course code" value={x.code} size={9} onChange={(e) => importEdit(x.id, { code: e.target.value })} />{' '}
                <input aria-label="Credits" type="number" min={0} step={0.5} style={{ width: 52 }} value={x.credits ?? ''} onChange={(e) => importEdit(x.id, { credits: e.target.value === '' ? null : Number(e.target.value) })} />
                {x.name && <span className="yr-faint"> {x.name}</span>}
              </span>
              <span className="yr-faint">{(x.notes.length ? x.notes : [problem(x)].filter(Boolean)).join(' ') || ' '}</span>
              <span className="yr-import-g">
                {x.noGrade ? <span className="yr-faint">Pass, no grade</span> : (
                  <select aria-label="Grade" value={x.grade} onChange={(e) => importEdit(x.id, { grade: e.target.value as EditRow['grade'] })}>
                    <option value="">{x.raw ? `Read ${x.raw}` : 'Grade'}</option>
                    {LETTERS.map((g) => <option key={g} value={g}>{g}</option>)}
                  </select>
                )}{' '}
                <button type="button" className="pill small ghosted" aria-label={`Drop ${x.code}`} onClick={() => importDrop(x.id)}>Drop</button>
              </span>
            </li>
          ))}
        </ul>
        {f.error && <p className="yr-faint" role="alert">{f.error}</p>}
        <span className="yr-prop-acts">
          <button type="button" className="pill small matte accent" disabled={!transcriptReady(f.edit)} onClick={importConfirm}>Confirm {f.edit.length} rows</button>
          <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Cancel</button>
        </span>
      </>}
      {f.step === 'review' && !more.record.live && <>
        <p><b>{f.rows.length} rows to look at.</b> <span className="yr-faint">The rest matched what you have.</span></p>
        <ul className="yr-import-rows">
          {f.rows.map((x) => (
            <li key={x.code}>
              <span><b>{x.code}</b> {x.t}</span>
              <span className="yr-faint">{x.note === 'changed' ? `Was ${x.was}` : x.note === 'unsure' ? 'Plux isn’t sure it read this right' : 'New'}</span>
              <span className="yr-import-g">
                {(['AA', 'AB', 'BB', 'BC', 'CC'] as Grade[]).map((g) => (
                  <button key={g} type="button" className={cx('pill small ghosted', (f.fixed[x.code] ?? x.grade) === g && 'picked')} onClick={() => importFix(x.code, g)}>{g}</button>
                ))}
              </span>
            </li>
          ))}
        </ul>
        <span className="yr-prop-acts">
          <button type="button" className="pill small matte accent" onClick={importConfirm}>Confirm {f.rows.length} rows</button>
          <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Cancel</button>
        </span>
      </>}
      {f.step === 'done' && <p className="yr-still done"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Saved {f.saved} rows. The file isn’t kept. <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Done</button></p>}
    </div>
  )
}

/** the two numbers the record comes to: the CGPA you have (the projection kept apart from it), and the credits */
function Standing() {
  useTrack(record, more)
  const c = cgpa()
  const [typed, setTyped] = useState('')
  const [cgpaErr, setCgpaErr] = useState<string | null>(null)
  // live: credits done from credits_done_by_term. GAP: the total and the terms ahead have no student route (sample).
  const done = more.record.creditsDone ?? CREDITS.done
  const left = CREDITS.total - done
  const terms = CREDITS.perTermAhead.length + 1
  const need = c == null ? null : Math.max(0, (RECORD.target * (done + left) - c * done) / left)
  return (
    <div className="yr-figs">
      <div className="yr-figbox">
        <span className="yr-h">CGPA so far</span>
        {c != null ? <>
          <p className="yr-figrow"><b className="num">{c.toFixed(2)}</b></p>
          <p className="yr-faint">
            {need != null && need <= 10
              ? <>Projection: about <span className="num yr-ink-soft">{need.toFixed(2)}</span> a term reaches {RECORD.target.toFixed(1)} by Sem 8.</>
              : <>A {RECORD.target.toFixed(1)} isn’t reachable now. Plux plans for the cut-off instead.</>}
          </p>
          <span className="yr-acts"><button type="button" className="yr-link" onClick={() => (record.cgpaKnown = false, record.cgpaTyped = null)}>I don’t know mine</button></span>
        </> : (
          <form className="yr-ask" onSubmit={(e) => { e.preventDefault(); const n = Number(typed); if (!(n > 0 && n <= 10)) return
            /* live: the CGPA shows only once the server took it; a sample record keeps it local and sends nothing */
            if (!more.record.live) { record.cgpaTyped = n; return }
            void saveCgpa(n).then((ok) => { if (ok) { record.cgpaTyped = n; setCgpaErr(null) } else setCgpaErr('Couldn’t save your CGPA. Nothing changed; try again.') })
          }}>
            <p><b>What’s your CGPA so far?</b> <span className="yr-faint">Plux won’t guess. Until you say, the plan leaves the cut-off out.</span></p>
            <span className="yr-prop-acts">
              <input className="yr-input num" inputMode="decimal" placeholder="7.7" value={typed} onChange={(e) => setTyped(e.target.value)} aria-label="Your CGPA" />
              <button type="submit" className="pill small matte accent">Save</button>
              <button type="button" className="yr-link" onClick={() => (record.cgpaKnown = true)}>Use the record</button>
            </span>
            {cgpaErr && <p className="yr-receipt" role="alert">{cgpaErr}</p>}
          </form>
        )}
      </div>
      <div className="yr-figbox">
        <span className="yr-h">Credits</span>
        {hideUnbuilt ? <p className="yr-figrow"><b className="num">{done}</b><span className="yr-of">done</span></p> : <>
        <p className="yr-figrow"><b className="num">{done}</b><span className="yr-of num" data-tip="The degree total is a preview figure: no route gives it yet.">of {CREDITS.total} (preview)</span></p>
        <span className="yr-bar" style={{ '--v': done / CREDITS.total } as CSSProperties}><i /></span>
        <p className="yr-faint num">{left} left over {terms} terms, {nowTerm()} included. Preview: the total and the terms ahead aren’t from your record yet.</p>
        </>}
      </div>
    </div>
  )
}

/** the rules the plan follows, each with where it comes from */
function Rules() {
  return (
    <section className="yr-sub" aria-labelledby="yr-rules-h">
      <h3 id="yr-rules-h" className="yr-h">Rules your plan follows</h3>
      <ul className="yr-rules">
        {RULES.map((r) => (
          <li key={r.t}>
            <span>{r.t}</span>
            <b className="num">{r.value}</b>
            <span className="yr-faint">{r.source}{r.verified ? '' : ' · not checked yet'}</span>
          </li>
        ))}
      </ul>
      <p className="yr-elsewhere"><span className="yr-faint">Every change to your plan is kept in</span><a className="yr-link" href="/riffs/plan/v1?d=degree">Plan history<Icon name="arrow" size={13} /></a></p>
    </section>
  )
}

/** nothing on file: enter a CGPA and term rows by hand, saved through the record route (a grade is required there) */
function FirstEntry() {
  const [term, setTerm] = useState('1')
  const [code, setCode] = useState('')
  const [credits, setCredits] = useState('')
  const [grade, setGrade] = useState('')
  const [cg, setCg] = useState('')
  const [msg, setMsg] = useState<string | null>(null)
  const [saved, setSaved] = useState(0)
  const [busy, setBusy] = useState(false)
  const add = async (e: FormEvent) => {
    e.preventDefault()
    const cr = Number(credits)
    if (!code.trim()) return setMsg('Add the course code.')
    if (!(cr >= 0) || credits === '') return setMsg('Add the credits.')
    if (!grade) return setMsg('Pick a grade. A row needs one to be saved.')
    setBusy(true)
    const err = await addRecordRow({ term: Number(term), code, credits: cr, grade: grade as Grade })
    setBusy(false)
    if (err) return setMsg(err)
    setMsg(null); setSaved((n) => n + 1); setCode(''); setCredits(''); setGrade('')
    await reloadRecord()
  }
  const saveCg = async () => {
    const n = Number(cg)
    if (!(n > 0 && n <= 10)) return setMsg('Your CGPA is a number up to 10.')
    setMsg((await saveCgpa(n, true)) ? 'Saved your CGPA.' : 'Couldn’t save your CGPA. Nothing changed; try again.')
  }
  return (
    <div className="yr-import">
      <p><b>Add what you have.</b> <span className="yr-faint">One row per course. Plux won’t guess a grade.</span></p>
      <form className="yr-ask" onSubmit={(e) => void add(e)}>
        <span className="yr-prop-acts">
          <select aria-label="Semester" value={term} onChange={(e) => setTerm(e.target.value)}>{[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => <option key={n} value={n}>Sem {n}</option>)}</select>
          <input className="yr-input" aria-label="Course code" placeholder="CS 101" size={9} value={code} onChange={(e) => setCode(e.target.value)} />
          <input className="yr-input num" aria-label="Credits" type="number" min={0} step={0.5} placeholder="Credits" style={{ width: 72 }} value={credits} onChange={(e) => setCredits(e.target.value)} />
          <select aria-label="Grade" value={grade} onChange={(e) => setGrade(e.target.value)}><option value="">Grade</option>{GRADES.map((g) => <option key={g} value={g}>{g}</option>)}</select>
          <button type="submit" className="pill small matte accent" disabled={busy}>Add course</button>
        </span>
      </form>
      <span className="yr-prop-acts">
        <input className="yr-input num" inputMode="decimal" placeholder="CGPA, e.g. 7.7" aria-label="Your CGPA" value={cg} onChange={(e) => setCg(e.target.value)} />
        <button type="button" className="pill small ghosted" onClick={() => void saveCg()}>Save CGPA</button>
      </span>
      {saved > 0 && <p className="yr-faint" aria-live="polite">{saved} saved.</p>}
      {msg && <p className="yr-receipt" role="alert">{msg}</p>}
    </div>
  )
}

export default function Record() {
  useTrack(more)
  useEffect(() => { if (!underTest()) void reloadRecord() }, [])
  /* no rows from the server yet: the sample record (CGPA 7.99, CS 299 AA) is not this student's, so the demo build shows none */
  if (hideUnbuilt && !more.record.live) return <><p className="yr-still">No grades on file yet. Your record shows here once a term’s grades are in.</p>{!underTest() && <FirstEntry />}</>
  return (
    <div className="yr-record">
      <Standing />
      <div className="yr-record-main">
        <Terms />
        <Courses />
        <Import />
      </div>
      {!hideUnbuilt && <Rules />}
    </div>
  )
}
