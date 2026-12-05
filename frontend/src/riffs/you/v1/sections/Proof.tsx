/**
 * Your proof (YOU-02): twelve weeks of days as one strip of marks, filtered by branch. A day off is a quiet outline,
 * never a miss. Pick a day and what was proven on it opens beside the strip, with what each proof was. The marks
 * you've earned sit under the strip; each opens the day it was earned on (the strip keeps its place).
 * One pages live in Notebook, so this links there instead of copying them.
 */
import { useEffect, type CSSProperties } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { BRANCHES, DAYS, MARKS, dayDate, dayLabel, shortDay } from '../data'
import { branchAt, heatAt, heatTotal, live, proofsAt } from '../state'
import { loadYou } from '../api'
import { record } from '../record'

const LEVEL = ['l0', 'l1', 'l2', 'l3', 'l4']

/** the strip: one column a week, Mon at the top; month names over the week they start */
function Strip() {
  useTrack(record, live)
  /* pad the start so the first column begins on a Monday */
  const lead = (dayDate(0).getDay() + 6) % 7
  const cells = [...Array.from({ length: lead }, () => -1), ...Array.from({ length: DAYS }, (_, i) => i)]
  const weeks = Math.ceil(cells.length / 7)
  const months = Array.from({ length: weeks }, (_, w) => {
    /* the week that holds the 1st carries the month's name; the first column names where the strip starts */
    const col = cells.slice(w * 7, w * 7 + 7).filter((i) => i >= 0)
    const first = col.find((i) => dayDate(i).getDate() === 1) ?? (w === 0 ? col[0] : undefined)
    return first != null ? dayDate(first).toLocaleDateString('en-GB', { month: 'short' }) : ''
  })
  return (
    <div className="yr-strip" style={{ '--yr-weeks': weeks } as CSSProperties}>
      <div className="yr-strip-months" aria-hidden>{months.map((m, w) => <span key={w}>{m}</span>)}</div>
      <div className="yr-strip-days" aria-hidden><span>Mon</span><span /><span>Wed</span><span /><span>Fri</span><span /><span /></div>
      <div className="yr-strip-grid" role="grid" aria-label="Proof by day, last 12 weeks">
        {cells.map((i, k) => {
          if (i < 0) return <span key={`pad${k}`} className="yr-cell pad" />
          const n = heatAt(i)
          const off = record.branch !== 'All' && branchAt(i) !== record.branch
          const wd = dayDate(i).getDay()
          const rest = n === 0 && (wd === 0 || wd === 6)
          return (
            <button
              key={i}
              type="button"
              role="gridcell"
              className={cx('yr-cell', LEVEL[n], rest && 'rest', off && 'off', record.day === i && 'on')}
              aria-label={`${dayLabel(i)}: ${n ? `${n} proof${n > 1 ? 's' : ''}` : rest ? 'a day off' : 'no proof'}`}
              onClick={() => (record.day = i)}
            />
          )
        })}
      </div>
    </div>
  )
}

/** the picked day, opened: what was proven, and how. A fixed slot so the strip never moves. */
function Day() {
  useTrack(record, live)
  const i = record.day
  if (i == null) return <aside className="yr-day"><p className="yr-faint">Pick a day to see what you proved on it.</p></aside>
  const all = proofsAt(i)
  const list = record.branch === 'All' ? all : all.filter((p) => p.branch === record.branch)
  const wd = dayDate(i).getDay()
  // GAP: marks are sample; no route returns earned marks by day (rewards lane / a marks route would)
  const marks = MARKS.filter((m) => m.lastDay === i)
  return (
    <aside className="yr-day" aria-live="polite">
      <header><h3>{dayLabel(i)}</h3><span className="yr-faint num">{all.length ? `${all.length} proof${all.length > 1 ? 's' : ''}` : ''}</span></header>
      {list.length ? (
        <ul className="yr-day-list">
          {list.map((p, k) => (
            <li key={k}>
              <span className="tick" aria-hidden><Icon name="check" size={12} /></span>
              <b>{p.skill}</b>
              <span className="yr-faint">{p.what}</span>
            </li>
          ))}
        </ul>
      ) : <p className="yr-faint">{wd === 0 || wd === 6 ? 'A day off.' : all.length ? `Nothing in ${record.branch} that day.` : 'No proof that day.'}</p>}
      {marks.length > 0 && <p className="yr-day-marks">{marks.map((m) => <span key={m.id}><Icon name={m.icon} size={15} />{m.t}</span>)}</p>}
    </aside>
  )
}

/** the marks: Plux icons with their counts; each opens the day it was last earned */
function Marks() {
  useTrack(record, live)
  return (
    <div className="yr-marks" role="list" aria-label="Marks you’ve earned">
      {MARKS.map((m) => (
        <button
          key={m.id}
          type="button"
          role="listitem"
          className={cx('yr-mark', !m.count && 'none', m.lastDay != null && record.day === m.lastDay && 'on')}
          disabled={m.lastDay == null}
          data-tip={m.lastDay != null ? `${m.line}. Last on ${shortDay(m.lastDay)}` : `${m.line}. Not yet`}
          onClick={() => { if (m.lastDay != null) { record.branch = 'All'; record.day = m.lastDay } }}
        >
          <span className="yr-mark-ic"><Icon name={m.icon} size={20} /></span>
          <b>{m.t}</b>
          <span className="num">{m.count ? `×${m.count}` : 'Not yet'}</span>
        </button>
      ))}
    </div>
  )
}

export default function Proof() {
  useTrack(record, live)
  useEffect(loadYou, [])
  return (
    <div className="yr-proof">
      <div className="yr-proof-top">
        <p className="yr-lead"><b className="num">{heatTotal()}</b> proofs in 12 weeks</p>
        <SegmentedControl className="ui-seg yr-branches" aria-label="Branch" value={record.branch} onValueChange={(v) => v && (record.branch = v as string)}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {['All', ...BRANCHES].map((b) => <SegmentedControlItem key={b} value={b} className="ui-seg-item">{b}</SegmentedControlItem>)}
        </SegmentedControl>
      </div>
      <div className="yr-proof-main">
        <Strip />
        <Day />
      </div>
      <Marks />
      <p className="yr-elsewhere">
        <span className="yr-faint">Exam one pages are made from this proof.</span>
        <a className="pill small ghosted" href="/riffs/notebook/v1">Open them in Notebook<Icon name="arrow" size={14} /></a>
      </p>
    </div>
  )
}
