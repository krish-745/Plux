'use client'
/**
 * Arena kit v2: Studio's shell (PRD 03g §2, R-355). Every workspace (Sheet, Canvas, Pad, Talk, Game) is the same frame:
 *
 *   StudioBar     Leave on the left; in the middle one sunk strip with the workspace (its icon and word) and the code
 *                 checks as cells, paper when the check passes right now; on the right whatever the room needs (a clock)
 *                 and Hand it in. Under it, the brief in one line.
 *   Pin           a numbered mark on the artefact itself: the place a check refers to (STU-05). Paper when it passes,
 *                 amber when it doesn't, a dashed ring while it hasn't been tried.
 *   StudioReport  the report card (STU-05): the artefact as handed in with its pins, beside it what code checked (pass
 *                 or fail, each keyed to its pin), what code marked with its feedback (Practised when that's all there
 *                 is, E8), one next step, and where it was saved.
 *
 * The workspace in the middle is each room's own, drawn as the real tool it is (a spreadsheet, a design canvas, a page).
 */
import type { ReactNode } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import './arena-kit.css'

/** One thing code checks on the artefact. `where` names the place on it, the pin's number is its order. */
export interface StudioCheck { id: string; label: string; pass: boolean; note?: string; tried?: boolean }

export function CheckCells({ checks }: { checks: StudioCheck[] }) {
  const n = checks.filter((c) => c.pass).length
  return (
    <span className="ak-checks" role="img" aria-label={`${n} of ${checks.length} checks pass`}>
      {checks.map((c, i) => (
        <i key={c.id} data-state={c.pass ? 'pass' : c.tried === false ? 'blank' : 'fail'} data-tip={`${i + 1}. ${c.label}${c.note ? `: ${c.note}` : ''}`} />
      ))}
      <b>{n} of {checks.length}</b>
    </span>
  )
}

export function StudioBar({ icon, word, brief, checks, onLeave, onHand, hand = 'Hand it in', end, ready }: {
  icon: string
  word: string
  /** the one-line brief, under the bar */
  brief: ReactNode
  checks?: StudioCheck[]
  onLeave: () => void
  onHand?: () => void
  hand?: string
  /** on the right, before Hand it in (a clock, a status) */
  end?: ReactNode
  /** every check passes: Hand it in takes the accent */
  ready?: boolean
}) {
  return (
    <div className="ak-studio-top">
      <header className="ak-studio-bar">
        <button type="button" className="pill small ghosted" onClick={onLeave}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ak-studio-mid">
          <span className="ak-studio-ws"><Icon name={icon} size={15} /> {word}</span>
          {checks && <CheckCells checks={checks} />}
        </div>
        <div className="ak-studio-end">
          {end}
          {onHand && <button type="button" className={cx('pill small', ready ? 'accent' : 'matte')} onClick={onHand}>{hand}</button>}
        </div>
      </header>
      <p className="ak-studio-brief">{brief}</p>
    </div>
  )
}

/** A numbered pin on the artefact, at the place a check refers to. Position it with `style` (left/top) or in flow. */
export function Pin({ n, state, className, style, label }: { n: number; state: 'pass' | 'fail' | 'blank'; className?: string; style?: React.CSSProperties; label?: string }) {
  return <span className={cx('ak-pin', className)} data-state={state} style={style} data-tip={label} aria-label={label ? `${n}. ${label}` : undefined}>{n}</span>
}

export function StudioReport({ title, sub, artefact, checks, marked, next, saved = 'Saved to your Notebook', acts, onLeave }: {
  title: ReactNode
  sub?: ReactNode
  /** the artefact as handed in, with its pins */
  artefact?: ReactNode
  checks: StudioCheck[]
  /** what code marked, each with a level of 4 and the feedback that came after the score (E8) */
  marked?: { label: string; level: number; quote?: string; feedback: string; practised?: boolean }[]
  next: ReactNode
  saved?: string
  acts?: ReactNode
  onLeave: () => void
}) {
  const n = checks.filter((c) => c.pass).length
  return (
    <section className="ak-report" aria-label="Report card">
      <header className="ak-report-head">
        <span className="ak-report-tag"><Icon name="check" size={13} /> {n} of {checks.length} checks pass</span>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </header>
      <div className={cx('ak-report-body', !artefact && 'is-bare')}>
        {artefact && <figure className="ak-report-art">{artefact}</figure>}
        <div className="ak-report-side">
          <h2>What code checked</h2>
          <ol className="ak-report-checks">
            {checks.map((c, i) => (
              <li key={c.id} data-pass={c.pass ? '' : undefined}>
                <Pin n={i + 1} state={c.pass ? 'pass' : 'fail'} />
                <span><b>{c.label}</b>{c.note && <small>{c.note}</small>}</span>
                <em>{c.pass ? 'Pass' : 'Not yet'}</em>
              </li>
            ))}
          </ol>
          {marked && marked.length > 0 && (
            <>
              <h2>What code marked</h2>
              <ul className="ak-report-marked">
                {marked.map((m) => (
                  <li key={m.label}>
                    <div className="ak-report-mk">
                      <b>{m.label}</b>
                      <span className="ak-report-lv" aria-label={`Level ${m.level} of 4`}>{[1, 2, 3, 4].map((k) => <i key={k} data-on={k <= m.level ? '' : undefined} />)}</span>
                      {m.practised && <span className="ui-status" data-state="idle">Practised</span>}
                    </div>
                    {m.quote && <q>{m.quote}</q>}
                    <p>{m.feedback}</p>
                  </li>
                ))}
              </ul>
            </>
          )}
          <h2>Next</h2>
          <p className="ak-report-next">{next}</p>
          <div className="ak-report-acts">
            {acts}
            <button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button>
          </div>
          <span className="ui-status ak-report-saved" data-state="done">{saved}</span>
        </div>
      </div>
    </section>
  )
}
