/**
 * Your record (T198, T199, T205, OUT-14): the terms as a row of objects, the picked one's courses under it, each
 * grade editable in a popover with its revisions kept. An edit answers with what moved in the plan, and Undo.
 * Add a term reads a transcript (consent, reading, then only the new or changed rows) or takes typed rows.
 * Beside it the runway: credits, the rules with their sources, and the completed CGPA kept apart from the projection.
 * An unknown CGPA is asked for, never assumed. Grades shape the plan; only checks make something Proven.
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CREDITS, GRADES, GRADE_POINT, RECORD, RECORD_TERMS, RULES, TERMS, type Grade, type Row } from '../data'
import { addTypedRow, cgpa, importConfirm, importFix, importStep, record, reloadRecord, setGrade, undoGrade } from '../record'
import { more, saveCgpa, underTest } from '../api-more'

const termSpi = (term: string) => {
  const rows = record.rows.filter((r) => r.term === term && r.grade)
  const cr = rows.reduce((a, r) => a + r.cr, 0)
  return cr ? (rows.reduce((a, r) => a + GRADE_POINT[r.grade!] * r.cr, 0) / cr).toFixed(2) : null
}

function GradePick({ r }: { r: Row }) {
  const [open, setOpen] = useState(false)
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger className={cx('pill small ghosted yr-grade', !r.grade && 'empty')} aria-label={`${r.code} grade`}>{r.grade ?? 'Add'}</PopoverTrigger>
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
  useTrack(record, more)
  // live: a term has a record when the backend has rows for it
  const recordTerms: readonly string[] = more.record.live ? [...new Set(record.rows.map((r) => r.term))] : RECORD_TERMS
  return (
    <div className="yr-terms" role="tablist" aria-label="Terms">
      {TERMS.map((t) => {
        const has = recordTerms.includes(t.n)
        const spi = has ? termSpi(t.n) : null
        return (
          <button
            key={t.n}
            type="button"
            role="tab"
            aria-selected={record.term === t.n}
            disabled={!has && t.state !== 'now'}
            className={cx('yr-term', record.term === t.n && 'on', t.state)}
            onClick={() => (record.term = t.n)}
          >
            <b>{t.n}</b>
            <span className="num">{spi ?? (t.state === 'now' ? 'Now' : '—')}</span>
            <span className="yr-faint num">{t.credits} cr</span>
          </button>
        )
      })}
    </div>
  )
}

function Courses() {
  useTrack(record)
  const rows = record.rows.filter((r) => r.term === record.term)
  const now = record.term === 'Sem 5'
  return (
    <div className="yr-courses">
      {now ? <p className="yr-faint">Sem 5 is under way. Its grades land here when the term ends.</p> : (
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
      <p className="yr-replan" aria-live="polite">
        {record.replan ? <><span className="ui-status" data-state="needs">Plan moved</span><span>{record.replan.line}</span><button type="button" className="pill small ghosted" onClick={undoGrade}><Icon name="undo" size={14} />Undo</button></> : <span className="yr-faint">Grades shape your plan. Only checks make something Proven.</span>}
      </p>
    </div>
  )
}

// GAP: the transcript import and typed rows stay sample here: the read is POST /uploads (T205, another lane's screen) and a
// typed row needs a grade before POST /record (RecordAdd requires grade, credits, result). The rules list is sample too.
/** T205: a new term from a transcript, or typed. The file is read, then dropped; only confirmed rows are kept. */
function Import() {
  useTrack(record)
  const f = record.importFlow
  if (f.step === 'idle') return (
    <div className="yr-import idle">
      <button type="button" className="pill small matte" onClick={() => importStep('consent')}><Icon name="plus" size={14} />Add a term</button>
      <button type="button" className="pill small ghosted" onClick={() => addTypedRow(record.term)}>Type a course instead</button>
    </div>
  )
  return (
    <div className="yr-import">
      {f.step === 'consent' && <>
        <p><b>Read your transcript?</b> Plux reads the file once, shows you what’s new, then deletes the file. Only rows you confirm are kept.</p>
        <span className="yr-prop-acts">
          <button type="button" className="pill small matte accent" onClick={() => importStep('reading')}>Choose the PDF</button>
          <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Not now</button>
        </span>
      </>}
      {f.step === 'reading' && <p><span className="ui-status" data-state="working">Reading 2 pages</span></p>}
      {f.step === 'review' && <>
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
      {f.step === 'done' && <p className="yr-still done"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Saved {f.saved} rows. The file is deleted. <button type="button" className="pill small ghosted" onClick={() => importStep('idle')}>Done</button></p>}
    </div>
  )
}

/** the runway: credits, the rules with their sources, the CGPA you have and, apart from it, what's needed */
function Runway() {
  useTrack(record, more)
  const c = cgpa()
  const [typed, setTyped] = useState('')
  // live: credits done from credits_done_by_term. GAP: the total and the terms ahead have no student route (sample).
  const done = more.record.creditsDone ?? CREDITS.done
  const left = CREDITS.total - done
  const terms = CREDITS.perTermAhead.length + 1
  const need = c == null ? null : Math.max(0, (RECORD.target * (done + left) - c * done) / left)
  return (
    <aside className="yr-runway" aria-label="Your runway">
      <div className="yr-run-block">
        <span className="pill small ghosted ui-pill-meter yr-credits" style={{ '--v': done / CREDITS.total } as CSSProperties}>
          Credits <b className="num">{done} of {CREDITS.total}</b>
          <svg className="ui-pill-meter-ring" aria-hidden><rect pathLength="1" /></svg>
        </span>
        <p className="yr-faint num">{left} left over {terms} terms, Sem 5 included.</p>
      </div>
      <div className="yr-run-block">
        {c != null ? <>
          <p className="yr-cgpa"><b className="num">{c.toFixed(2)}</b><span>CGPA so far</span></p>
          <p className="yr-proj">
            <span className="yr-proj-tag">Projection</span>
            {need != null && need <= 10
              ? <>To reach <b className="num">{RECORD.target.toFixed(1)}</b> by Sem 8: about <b className="num">{need.toFixed(2)}</b> a term.</>
              : <>A {RECORD.target.toFixed(1)} isn’t reachable now. Plux plans for the cut-off instead.</>}
          </p>
          <button type="button" className="pill small ghosted" onClick={() => (record.cgpaKnown = false, record.cgpaTyped = null)}>Don’t know it</button>
        </> : (
          <form className="yr-ask" onSubmit={(e) => { e.preventDefault(); const n = Number(typed); if (n > 0 && n <= 10) { record.cgpaTyped = n; void saveCgpa(n) } }}>
            <p><b>What’s your CGPA so far?</b> <span className="yr-faint">Plux won’t guess. Until you say, the plan leaves the cut-off out.</span></p>
            <span className="yr-prop-acts">
              <input className="yr-input num" inputMode="decimal" placeholder="7.7" value={typed} onChange={(e) => setTyped(e.target.value)} aria-label="Your CGPA" />
              <button type="submit" className="pill small matte accent">Save</button>
              <button type="button" className="pill small ghosted" onClick={() => (record.cgpaKnown = true)}>Use the record</button>
            </span>
          </form>
        )}
      </div>
      <ul className="yr-rules" aria-label="Rules that apply">
        {RULES.map((r) => (
          <li key={r.t}>
            <span><b>{r.t}</b> <span className="num">{r.value}</span></span>
            <span className="yr-faint">{r.source}{r.verified ? '' : ' · not checked yet'}</span>
          </li>
        ))}
      </ul>
      <p className="yr-elsewhere"><span className="yr-faint">Every change to your plan is in Plan.</span><a className="pill small ghosted" href="/riffs/plan/v1?d=degree">Plan history<Icon name="arrow" size={14} /></a></p>
    </aside>
  )
}

export default function Record() {
  useEffect(() => { if (!underTest()) void reloadRecord() }, [])
  return (
    <div className="yr-record">
      <div className="yr-record-main">
        <Terms />
        <Courses />
        <Import />
      </div>
      <Runway />
    </div>
  )
}
