/**
 * Today's one number (NAV-07, ECO-04, R-196): proofs this week, inside a ring of the week's target days. A kept day
 * fills one arc; days past the target show as dots. It sits where the top bar's meters sit on other places, since
 * Today shows no other meter (R-227). A tap opens the target: 2 to 7 days, 4 by default. Never a missed-day count.
 */
import { useEffect, useRef, useState } from 'react'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { week } from './rules'
import { proofsThisWeek, today } from './store'

const R = 19
const C = 2 * Math.PI * R
const GAP = 3.2 // px of track between arcs

export default function WeekRing() {
  useTrack(today)
  const w = week(today.days, today.target)
  const n = proofsThisWeek()
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const close = (e: PointerEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === 'Escape' : !box.current?.contains(e.target as Node)) setOpen(false)
    }
    window.addEventListener('pointerdown', close)
    window.addEventListener('keydown', close)
    return () => {
      window.removeEventListener('pointerdown', close)
      window.removeEventListener('keydown', close)
    }
  }, [open])
  const seg = C / w.target
  const extra = Math.max(0, w.kept - w.target)
  return (
    <div ref={box} className={cx('wr', { done: w.done })} data-req="ECO-04">
      <button type="button" className="wr-btn" aria-expanded={open} aria-controls="wr-pop" aria-label={`${n} proofs this week. ${w.kept} of ${w.target} days kept`} onClick={() => setOpen((v) => !v)}>
        <svg className="wr-ring" viewBox="0 0 48 48" aria-hidden="true">
          {Array.from({ length: w.target }, (_, i) => (
            <circle
              key={i}
              className={cx('wr-arc', { on: i < w.kept })}
              cx="24"
              cy="24"
              r={R}
              style={{ strokeDasharray: `${seg - GAP} ${C - seg + GAP}`, strokeDashoffset: -i * seg - GAP / 2, transitionDelay: `${i * 40}ms` }}
            />
          ))}
        </svg>
        <b className="wr-n">{n}</b>
        <span className="wr-copy">
          <span>proofs this week</span>
          <small>
            {w.done ? 'Week kept' : `${w.kept} of ${w.target} days`}
            {extra > 0 && <i aria-hidden="true">{' ·'.repeat(Math.min(extra, 3))}</i>}
          </small>
        </span>
      </button>
      {open && (
        <div id="wr-pop" className="wr-pop" role="group" aria-label="Your week">
          <p>A week counts with {w.target} proof-days. One check, one review or one puzzle makes a day.</p>
          <div className="wr-set">
            <span id="wr-set-l">Days a week</span>
            <button type="button" aria-label="One fewer day" disabled={w.target <= 2} onClick={() => (today.target = Math.max(2, w.target - 1))}>
              −
            </button>
            <output aria-labelledby="wr-set-l" aria-live="polite">
              {w.target}
            </output>
            <button type="button" aria-label="One more day" disabled={w.target >= 7} onClick={() => (today.target = Math.min(7, w.target + 1))}>
              +
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
