/**
 * Stamps and chalk (03d, ECO-02/11/12, R-194, R-196): the week as the unit (weekly by default, never a daily guilt
 * count), the points you can spend apart from the lifetime total that sets your chalk, the marks you've earned (each
 * opens its day in Proof) and the shop: price, its limit, why it can't be bought yet, and where a buy shows.
 */
import { type CSSProperties } from 'react'
import { toast } from '@/base/glass'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CHALK, CHALK_NAME, MARKS, SHOP, WEEKS, shortDay, tierOf } from '../data'
import { blockedReason, buy, record } from '../record'

function Week() {
  return (
    <div className="yr-week">
      <span className="pill small ghosted ui-pill-meter" style={{ '--v': WEEKS.thisWeek / WEEKS.target } as CSSProperties}>
        This week <b className="num">{WEEKS.thisWeek}/{WEEKS.target}</b>
        <svg className="ui-pill-meter-ring" aria-hidden><rect pathLength="1" /></svg>
      </span>
      <p className="yr-big"><b className="num">{WEEKS.kept}</b><span>weeks kept in a row</span></p>
      <p className="yr-faint num">{record.freezes} freeze held · {WEEKS.comebacks} comeback · best run {WEEKS.best} weeks</p>
    </div>
  )
}

function Chalk() {
  useTrack(record)
  const total = record.points + record.spent
  const t = tierOf(total)
  return (
    <div className="yr-chalk">
      <div className="yr-wallet">
        <p className="yr-big"><b className="num"><Count value={record.points} /></b><span>points to spend</span></p>
        <p className="yr-faint num">{total} earned in all. Spending never lowers your chalk.</p>
      </div>
      <div className="yr-stick-row">
        <span className="yr-stick" style={{ '--yr-chalk': CHALK[t.tier] } as CSSProperties} aria-hidden />
        <span>
          <b>{CHALK_NAME[t.tier]} chalk</b>
          <span className="yr-faint num">{t.tier < 10 ? `${t.toNext} more for ${CHALK_NAME[t.tier + 1]}` : 'The last one'}</span>
        </span>
      </div>
      <p className="yr-faint">Your Board writes in it.</p>
    </div>
  )
}

function Book() {
  useTrack(record)
  return (
    <div className="yr-book" role="list" aria-label="Your marks">
      {MARKS.map((m) => (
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
            <span className="yr-item-ic"><Icon name={it.icon} size={20} /></span>
            <b>{it.t}</b>
            <span className="yr-faint yr-item-limit">{got ? <>Shows on {it.where}: {it.effect.toLowerCase()}</> : it.limit ?? `Shows on ${it.where}`}</span>
            <button
              type="button"
              className="pill small ghosted yr-price"
              disabled={!!why}
              data-tip={why ?? undefined}
              onClick={() => { if (buy(it.id)) toast(`Bought: ${it.t}`, { description: `${it.effect}. On ${it.where}.` }) }}
            >
              <span className="num">{it.price}</span> pts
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
      <div className="yr-rewards-top">
        <Week />
        <Chalk />
      </div>
      <section className="yr-sub" aria-labelledby="yr-marks-h"><h3 id="yr-marks-h">Marks</h3><Book /></section>
      <section className="yr-sub" aria-labelledby="yr-shop-h"><h3 id="yr-shop-h">Shop</h3><Shop /></section>
    </div>
  )
}
