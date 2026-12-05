/**
 * Stamps and chalk (03d, ECO-02/11/12, R-194, R-196): the week as the unit (weekly by default, never a daily guilt
 * count), the points you can spend apart from the lifetime total that sets your chalk, the marks you've earned (each
 * opens its day in Proof). The shop is its own tab (Shop.tsx).
 */
import { useEffect, type CSSProperties, type JSX } from 'react'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CHALK, CHALK_NAME, MARKS, WEEKS, shortDay, tierOf } from '../data'
import { EmptyState } from '@/base/motion/EmptyState'
import { record, reloadRewards } from '../record'
import { loadProgress, more, underTest } from '../api-more'

/** the weeks kept, as chalk tally marks on the slate: four strokes and a gate, then the rest */
function Tally({ n, color }: { n: number; color: string }) {
  const marks: JSX.Element[] = []
  for (let i = 0; i < n; i++) {
    const g = Math.floor(i / 5)
    const k = i % 5
    const x = g * 46 + k * 9
    marks.push(k < 4
      ? <path key={i} d={`M${x + 4} 6 l${(i * 7) % 3 - 1} 28`} style={{ '--yr-d': `${i * 90}ms` } as CSSProperties} />
      : <path key={i} d={`M${g * 46} 28 L${g * 46 + 36} 10`} style={{ '--yr-d': `${i * 90}ms` } as CSSProperties} />)
  }
  return <svg className="yr-tally" viewBox={`0 0 ${Math.ceil(n / 5) * 46} 40`} width={Math.ceil(n / 5) * 46} height="40" aria-hidden style={{ '--yr-chalk': color } as CSSProperties}>{marks}</svg>
}

/** the chalk you've earned: the stick itself, lying tilted on the slate, its name in its own colour, and how far to the next */
function Chalk() {
  useTrack(record)
  const total = record.points + record.spent
  const t = tierOf(total)
  const from = 100 * t.tier * t.tier
  const toward = t.tier < 10 ? (total - from) / (total - from + t.toNext) : 1
  return (
    <section className="yr-slate" aria-label={`Your chalk: ${CHALK_NAME[t.tier]}`} data-tip={`${total} points earned in all. Spending never lowers it.`} style={{ '--yr-chalk': CHALK[t.tier], '--yr-next': CHALK[Math.min(10, t.tier + 1)] } as CSSProperties}>
      <span className="yr-stick3d" aria-hidden><i /></span>
      <div className="yr-slate-t">
        <p className="yr-chalk-name">{CHALK_NAME[t.tier]} chalk</p>
        {t.tier < 10 && <>
          <span className="yr-next" style={{ '--v': toward } as CSSProperties}><i /></span>
          <p className="yr-faint num">{t.toNext} points to {CHALK_NAME[t.tier + 1]}</p>
        </>}
      </div>
    </section>
  )
}

/** the two numbers that move week to week */
function Figures() {
  useTrack(record, more)
  const t = tierOf(record.points + record.spent)
  // live: rewards.streak (or this week's proof-days from /progress); GAP: no route gives the best run of weeks (WEEKS.best stays sample)
  const w = { thisWeek: more.week.thisWeek ?? WEEKS.thisWeek, target: more.week.target ?? WEEKS.target, kept: more.week.kept ?? WEEKS.kept }
  return (
    <div className="yr-figs">
      <div className="yr-figbox">
        <span className="yr-h">Weeks kept in a row</span>
        <p className="yr-figrow"><b className="num">{w.kept}</b><Tally n={w.kept} color={CHALK[t.tier]!} /></p>
        <p className="yr-faint num">{w.thisWeek} of {w.target} proof-days this week{more.week.kept == null ? ` · best run ${WEEKS.best} (preview)` : ''} · {record.freezes} freeze held</p>
      </div>
      <div className="yr-figbox">
        <span className="yr-h">Points to spend</span>
        <p className="yr-figrow"><b className="num"><Count value={record.points} /></b></p>
        <button type="button" className="yr-link yr-to-shop" onClick={() => (record.jump = 'shop')}>Open the shop<Icon name="chev" size={14} /></button>
      </div>
    </div>
  )
}

function Book() {
  useTrack(record, more)
  // live: counts from rewards.stamps (keyed by the mark's name). GAP: no route gives the day each mark was last earned,
  // so lastDay (which opens Proof) stays sample.
  const count = (m: (typeof MARKS)[number]) => more.rewards.stamps?.[m.t] ?? m.count
  if (!MARKS.some((m) => count(m))) return <EmptyState scene="results" title="No marks yet">Prove a card and your first mark lands here.</EmptyState>
  return (
    <div className="yr-book" role="list" aria-label="Your marks">
      {MARKS.filter((m) => count(m)).map((m) => (
        <button
          key={m.id}
          type="button"
          role="listitem"
          className={cx('yr-mark', !count(m) && 'none')}
          disabled={m.lastDay == null}
          data-tip={m.lastDay != null ? `Opens ${shortDay(m.lastDay)} in Proof` : m.line}
          onClick={() => { if (m.lastDay != null) { record.branch = 'All'; record.day = m.lastDay; record.jump = 'proof' } }}
        >
          <span className="yr-mark-ic"><Icon name={m.icon} size={20} /></span>
          <b>{m.t}</b>
          <span className="yr-faint">{m.line}</span>
          <span className="num">{count(m) ? `×${count(m)}` : 'Not yet'}</span>
        </button>
      ))}
      {MARKS.some((m) => !count(m)) && <p className="yr-more">Not yet: {MARKS.filter((m) => !count(m)).map((m) => m.t).join(', ')}</p>}
    </div>
  )
}

export default function Rewards() {
  useEffect(() => { if (!underTest()) void reloadRewards().then(() => loadProgress()) }, [])
  return (
    <div className="yr-rewards">
      <Chalk />
      <Figures />
      <section className="yr-sub" aria-labelledby="yr-marks-h"><h3 id="yr-marks-h" className="yr-h">Marks you’ve earned</h3><Book /></section>
    </div>
  )
}
