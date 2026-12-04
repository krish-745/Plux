'use client'
/**
 * The tale of the tape: the student's level and the opponent's push on the same axes, mirrored from a spine. Four
 * cells a side. Where the push runs past the student's level, the cells between are drawn open and amber: that is
 * where this match will lean on them. A new opponent scans its side in from the spine outwards (the storage-card ref:
 * a bar that fills cell by cell), so a swap reads as a measurement, not a re-render.
 *
 * Numbers stay off the cells; the row's label says them for a screen reader.
 */
import type { CSSProperties, ReactNode } from 'react'
import { cx } from '@/base/cx'
import type { Axis, Tint } from './types'
import './arena-kit.css'

const CELLS = 4

/** the axis it leans on hardest, past the student's level; null when the student is level everywhere */
export function hardest(axes: Axis[]): Axis | null {
  let best: Axis | null = null
  for (const a of axes) if (a.push > a.you && (!best || a.push - a.you > best.push - best.you)) best = a
  return best
}

/** `heads` names the two sides over their columns (the student, the opponent): a tale of the tape, read across. */
export function Tape({ axes, tint, scan, heads }: { axes: Axis[]; tint: Tint; scan: string; heads?: { you: ReactNode; them: ReactNode } }) {
  return (
    <div className="ak-tape" style={{ '--ak-tint': tint === 'paper' ? 'var(--note)' : `var(--c-${tint})` } as CSSProperties} data-tint={tint}>
      {heads && (
        <div className="ak-tape-head">
          <span className="is-you">{heads.you}</span>
          <span className="ak-axis" aria-hidden="true" />
          <span key={scan} className="is-them">{heads.them}</span>
        </div>
      )}
      <ul className="ak-tape-rows">
        {axes.map((a, r) => {
          const gap = a.push > a.you
          return (
            <li key={a.k} className={cx('ak-tape-row', gap && 'is-gap')} data-tip={a.why} aria-label={`${a.k}: you ${a.you} of ${CELLS}, it pushes ${a.push} of ${CELLS}${gap ? ', it leans on you here' : ''}`}>
              <span className="ak-cells is-you" aria-hidden="true">
                {Array.from({ length: CELLS }, (_, i) => {
                  const n = CELLS - i
                  return <i key={i} data-on={n <= a.you ? '' : undefined} data-gap={n > a.you && n <= a.push ? '' : undefined} />
                })}
              </span>
              <span className="ak-axis">{a.k}</span>
              {/* keyed by the opponent, so a swap remounts this side and its cells scan in again */}
              <span key={scan} className="ak-cells is-them" aria-hidden="true">
                {Array.from({ length: CELLS }, (_, i) => (
                  <i key={i} data-on={i < a.push ? '' : undefined} style={{ '--i': i + r * 0.6 } as CSSProperties} />
                ))}
              </span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
