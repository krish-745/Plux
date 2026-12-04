/**
 * Stamps and chalk (03d, ECO-02/11/12, R-194, R-196): the week as the unit (weekly by default, never a daily guilt
 * count), the points you can spend apart from the lifetime total that sets your chalk, the marks you've earned (each
 * opens its day in Proof) and the shop: price, its limit, why it can't be bought yet, and where a buy shows.
 */
import { type CSSProperties, type JSX } from 'react'
import { toast } from '@/base/glass'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CHALK, CHALK_NAME, MARKS, SHOP, WEEKS, shortDay, tierOf } from '../data'
import { blockedReason, buy, record } from '../record'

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

/** the chalk you've earned: an actual stick on the Board's ledge, and what it takes to reach the next one */
function Chalk() {
  useTrack(record)
  const total = record.points + record.spent
  const t = tierOf(total)
  const from = 100 * t.tier * t.tier
  const toward = t.tier < 10 ? (total - from) / (total - from + t.toNext) : 1
  return (
    <section className="yr-slate" aria-label="Your chalk" style={{ '--yr-chalk': CHALK[t.tier], '--yr-next': CHALK[Math.min(10, t.tier + 1)] } as CSSProperties}>
      <div className="yr-ledge" aria-hidden>
        <span className="yr-stick3d"><i /></span>
        <span className="yr-dust" />
      </div>
      <div className="yr-slate-t">
        <span className="yr-h">Your chalk</span>
        <p className="yr-chalk-name">{CHALK_NAME[t.tier]}</p>
        <p className="yr-faint num">{total} points earned in all. Your Board writes in it.</p>
        {t.tier < 10 && <>
          <span className="yr-next" style={{ '--v': toward } as CSSProperties}><i /></span>
          <p className="yr-faint num">{t.toNext} more for {CHALK_NAME[t.tier + 1]}. Spending never lowers it.</p>
        </>}
      </div>
    </section>
  )
}

/** the two numbers that move week to week */
function Figures() {
  useTrack(record)
  const t = tierOf(record.points + record.spent)
  return (
    <div className="yr-figs">
      <div className="yr-figbox">
        <span className="yr-h">Weeks kept in a row</span>
        <p className="yr-figrow"><b className="num">{WEEKS.kept}</b><Tally n={WEEKS.kept} color={CHALK[t.tier]!} /></p>
        <p className="yr-faint num">{WEEKS.thisWeek} of {WEEKS.target} proof-days this week · best run {WEEKS.best} · {record.freezes} freeze held</p>
      </div>
      <div className="yr-figbox">
        <span className="yr-h">Points to spend</span>
        <p className="yr-figrow"><b className="num"><Count value={record.points} /></b></p>
        <p className="yr-faint">Earned by proof, never by time. Spend them in the shop below.</p>
      </div>
    </div>
  )
}

function Book() {
  useTrack(record)
  return (
    <div className="yr-book" role="list" aria-label="Your marks">
      {MARKS.filter((m) => m.count).map((m) => (
        <button
          key={m.id}
          type="button"
          role="listitem"
          className={cx('yr-mark', !m.count && 'none')}
          disabled={m.lastDay == null}
          data-tip={m.lastDay != null ? `Opens ${shortDay(m.lastDay)} in Proof` : m.line}
          onClick={() => { if (m.lastDay != null) { record.branch = 'All'; record.day = m.lastDay; record.jump = 'proof' } }}
        >
          <span className="yr-mark-ic"><Icon name={m.icon} size={20} /></span>
          <b>{m.t}</b>
          <span className="yr-faint">{m.line}</span>
          <span className="num">{m.count ? `×${m.count}` : 'Not yet'}</span>
        </button>
      ))}
      {MARKS.some((m) => !m.count) && <p className="yr-more">Not yet: {MARKS.filter((m) => !m.count).map((m) => m.t).join(', ')}</p>}
    </div>
  )
}

function Shop() {
  useTrack(record)
  return (
    <div className="yr-shop" role="list" aria-label="Shop">
      {SHOP.map((it) => {
        const why = blockedReason(it.id)
        const got = record.bought.includes(it.id)
        return (
          <div key={it.id} role="listitem" className={cx('yr-item', why && 'blocked')}>
            <b>{it.t}</b>
            <span className="yr-faint yr-item-limit">{got ? <>Shows on {it.where}: {it.effect.toLowerCase()}</> : it.limit ?? `Shows on ${it.where}`}</span>
            <button
              type="button"
              className="yr-link yr-price"
              disabled={!!why}
              data-tip={why ?? undefined}
              onClick={() => { if (buy(it.id)) toast(`Bought: ${it.t}`, { description: `${it.effect}. On ${it.where}.` }) }}
            >
              <span className="num yr-price-t">{it.price}</span> pts
            </button>
            <span className="yr-faint yr-item-why">{why ?? ''}</span>
          </div>
        )
      })}
      <p className="yr-faint yr-shop-note">Hints on cards your goal needs are always free.</p>
    </div>
  )
}

export default function Rewards() {
  return (
    <div className="yr-rewards">
      <Chalk />
      <Figures />
      <section className="yr-sub" aria-labelledby="yr-marks-h"><h3 id="yr-marks-h" className="yr-h">Marks you’ve earned</h3><Book /></section>
      <section className="yr-sub" aria-labelledby="yr-shop-h"><h3 id="yr-shop-h" className="yr-h">Shop</h3><Shop /></section>
    </div>
  )
}
