/**
 * The rows read off a transcript, for the student to check before Confirm (T205). Shared by onboarding's grades
 * step (Cards.tsx Review) and You -> Record's import, so both screens look and behave the same.
 *
 * One card per course: its title and the code printed on the transcript, then semester, credits and grade as
 * labelled fields, then what needs checking. A row matched to our course list keeps our code (sent on Confirm)
 * and shows the printed one; an unmatched or flagged row's code stays editable (a wrong match can be fixed). Styles: transcript.css, fields from ui.css.
 */
import { LETTERS, problem, type EditRow } from './transcript'
import './transcript.css'

const TERMS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
const num = (v: string) => (v === '' || Number.isNaN(Number(v)) ? null : Number(v))

export function TranscriptReview({ rows, onEdit, onDrop }: {
  rows: EditRow[]
  onEdit: (id: number, patch: Partial<EditRow>) => void
  onDrop: (id: number) => void
}) {
  return (
    <ul className="tr-rows">
      {rows.map((r) => {
        const notes = r.notes.length ? r.notes : [problem(r)].filter(Boolean) as string[]
        const flagged = r.low || notes.length > 0
        return (
          <li key={r.id} className="tr-row" data-low={flagged || undefined}>
            <div className="tr-head">
              <b className="tr-title">{r.name || r.printed || 'Course'}</b>
              <button type="button" className="pill ghosted matte tr-drop" aria-label={`Drop ${r.printed || r.name || 'this row'}`} onClick={() => onDrop(r.id)}>Drop</button>
              {r.matched && !flagged
                ? <span className="tr-code">{r.printed}</span>
                : (
                  <label className="tr-field tr-code-field">
                    <span className="tr-label">Code</span>
                    <input className="ui-input" value={r.code} onChange={(e) => onEdit(r.id, { code: e.target.value })} autoCapitalize="characters" spellCheck={false} />
                  </label>
                )}
            </div>
            <div className="tr-fields">
              <label className="tr-field">
                <span className="tr-label">Semester</span>
                <select className="ui-input" value={r.term ?? ''} onChange={(e) => onEdit(r.id, { term: num(e.target.value) })}>
                  <option value="">Pick</option>
                  {TERMS.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </label>
              {r.noGrade ? <span className="tr-pass">Pass, no grade</span> : <>
                <label className="tr-field">
                  <span className="tr-label">Credits</span>
                  <input className="ui-input" type="number" inputMode="decimal" min={0} step={0.5} value={r.credits ?? ''} onChange={(e) => onEdit(r.id, { credits: num(e.target.value) })} />
                </label>
                <label className="tr-field">
                  <span className="tr-label">Grade</span>
                  <select className="ui-input" value={r.grade} onChange={(e) => onEdit(r.id, { grade: e.target.value as EditRow['grade'] })}>
                    <option value="">{r.raw ? `Read ${r.raw}` : 'Pick'}</option>
                    {LETTERS.map((l) => <option key={l} value={l}>{l}</option>)}
                  </select>
                </label>
              </>}
            </div>
            {notes.length > 0 && <ul className="tr-notes">{notes.map((n) => <li key={n}>{n}</li>)}</ul>}
          </li>
        )
      })}
    </ul>
  )
}
