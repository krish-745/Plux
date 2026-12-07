'use client'
/**
 * Arena kit v2, inside a room. The same cells as the tape, so a room reads as the match it came from:
 *
 *   Clock     the time left as digits pressed into the page (sunk stock), rolling on each second. Calm until the last
 *             minute, amber in it, and it says "Time" when it runs out. Never red, never a pulse.
 *   Cells     one cell per question: blank, answered (paper), flagged (an amber edge), the current one outlined. Each
 *             cell is a way back to its question while the clock runs.
 *   FlagKey   "Flag it" for later, a quiet pill that holds its amber while on.
 *   Verdict   at the end the cells turn over one after another, right or wrong: the reveal of a timed mock.
 *   TapeMove  one row of the tape, the student's side only, with the level it had and the level it has now; the new
 *             cell inks in, the amber gap it closed goes out. What the match changed, as the thing that changed.
 */
import type { CSSProperties } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { RollingNumber } from '@/base/motion/RollingNumber'
import './arena-kit.css'

const pad = (n: number) => String(Math.max(0, n)).padStart(2, '0')

export function Clock({ left, total }: { left: number; total: number }) {
  const s = Math.max(0, Math.ceil(left))
  const zone = s === 0 ? 'over' : s <= 60 ? 'minute' : 'calm'
  return (
    <span className="ak-clock" data-zone={zone} role="timer" aria-label={s === 0 ? 'Time is up' : `${Math.floor(s / 60)} minutes ${s % 60} seconds left of ${Math.round(total / 60)}`}>
      <Icon name="clock" size={15} />
      {s === 0 ? <b>Time</b> : <b><RollingNumber value={pad(Math.floor(s / 60))} />:<RollingNumber value={pad(s % 60)} /></b>}
    </span>
  )
}

/** blank, answered and flagged in a mock; in practice: alone (done), with hints, shown (not counted), or wrong */
export type CellState = 'blank' | 'done' | 'flag' | 'hint' | 'shown' | 'wrong'
const CELL_WORD: Record<CellState, string> = { blank: '', done: ', answered', flag: ', flagged', hint: ', with a hint', shown: ', shown, not counted', wrong: ', not right' }
export function Cells({ cells, at, onGo, label = 'Questions' }: { cells: CellState[]; at: number; onGo?: (i: number) => void; label?: string }) {
  return (
    <ol className="ak-qcells" aria-label={label}>
      {cells.map((c, i) => (
        <li key={i}>
          <button type="button" className="ak-qcell" data-state={c} aria-current={i === at ? 'step' : undefined} aria-label={`Question ${i + 1}${CELL_WORD[c]}`} onClick={() => onGo?.(i)} disabled={!onGo} />
        </li>
      ))}
    </ol>
  )
}

export function FlagKey({ on, onToggle }: { on: boolean; onToggle: () => void }) {
  return (
    <button type="button" className={cx('pill small ghosted ak-flag', on && 'on')} aria-pressed={on} onClick={onToggle}>
      <Icon name="flag" size={14} />
      {on ? 'Flagged' : 'Flag it'}
    </button>
  )
}

export function Verdict({ marks, labels }: { marks: boolean[]; labels?: string[] }) {
  return (
    <ol className="ak-verdict" aria-label={`${marks.filter(Boolean).length} of ${marks.length} right`}>
      {marks.map((ok, i) => (
        <li key={i} className="ak-vcell" data-ok={ok ? '' : undefined} style={{ '--i': i } as CSSProperties} aria-label={`${labels?.[i] ?? `Question ${i + 1}`}: ${ok ? 'right' : 'wrong'}`}>
          <span className="ak-vcell-in">
            <span className="ak-vcell-front" aria-hidden="true" />
            <span className="ak-vcell-back" aria-hidden="true"><Icon name={ok ? 'check' : 'close'} size={18} /></span>
          </span>
          {labels?.[i] && <small>{labels[i]}</small>}
        </li>
      ))}
    </ol>
  )
}

export function TapeMove({ k, from, to }: { k: string; from: number; to: number }) {
  const up = to > from
  return (
    <div className="ak-tmove" aria-label={`${k}: ${from} to ${to} of 4`}>
      <span className="ak-cells is-you" aria-hidden="true">
        {Array.from({ length: 4 }, (_, i) => {
          const n = 4 - i
          const fresh = n > from && n <= to
          return <i key={i} data-on={n <= to ? '' : undefined} data-fresh={fresh ? '' : undefined} />
        })}
      </span>
      <span className="ak-axis">{k}</span>
      <span className="ak-tmove-word">{up ? `${from} → ${to}` : 'Holds'}</span>
    </div>
  )
}

const LEVEL_WORD = ['Not scored', 'Missing', 'Thin', 'Solid', 'Strong'] as const

/**
 * One criterion of a talk's report (M5: a fixed recipe scores it in code; the model's feedback comes after). The
 * level on the tape's own cells, the student's words quoted as they said them, and the reason in a line. The one to
 * fix opens its stronger version under it.
 */
export function RubricRow({ k, level, quote, why, better, fix }: { k: string; level: number; quote: string; why: string; better?: string; fix?: boolean }) {
  return (
    <li className={cx('ak-rrow', fix && 'is-fix')}>
      <div className="ak-rrow-head">
        <span className="ak-axis">{k}</span>
        <span className="ak-cells is-them" aria-hidden="true">
          {Array.from({ length: 4 }, (_, i) => <i key={i} data-on={i < level ? '' : undefined} style={{ '--i': i } as CSSProperties} />)}
        </span>
        <span className="ak-rrow-word">{LEVEL_WORD[level]}</span>
      </div>
      <blockquote className="ak-rrow-quote">“{quote}”</blockquote>
      <p className="ak-rrow-why">{why}</p>
      {better && (
        <div className="ak-rrow-better">
          <b>A stronger version</b>
          <p>{better}</p>
        </div>
      )}
    </li>
  )
}
