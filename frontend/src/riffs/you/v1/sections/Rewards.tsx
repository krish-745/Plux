/**
 * Stamps and chalk (03d, ECO-02/11/12, R-194, R-196): the week as the unit (weekly by default, never a daily guilt
 * count), the points you can spend apart from the lifetime total that sets your chalk, the marks you've earned (each
 * opens its day in Proof) and the shop: price, its limit, why it can't be bought yet, and where a buy shows.
 */
import { useEffect, type CSSProperties } from 'react'
import { toast } from '@/base/glass'
import Icon from '@/base/Icon'
import Count from '@/base/Count'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CHALK, CHALK_NAME, MARKS, SHOP, WEEKS, shortDay, tierOf } from '../data'
import { blockedReason, buy, record, reloadRewards } from '../record'
import { loadProgress, more, underTest } from '../api-more'

function Week() {
  useTrack(record, more)
  // live: rewards.streak (or this week's proof-days from /progress); the rest stays sample until rewards answers.
  // GAP: no route gives the best run of weeks (WEEKS.best stays sample).
  const w = { thisWeek: more.week.thisWeek ?? WEEKS.thisWeek, target: more.week.target ?? WEEKS.target, kept: more.week.kept ?? WEEKS.kept, comebacks: more.week.comebacks ?? WEEKS.comebacks }
  return (
    <div className="yr-week">
      <span className="pill small ghosted ui-pill-meter" style={{ '--v': w.thisWeek / w.target } as CSSProperties}>
        This week <b className="num">{w.thisWeek}/{w.target}</b>
        <svg className="ui-pill-meter-ring" aria-hidden><rect pathLength="1" /></svg>
      </span>
      <p className="yr-big"><b className="num">{w.kept}</b><span>weeks kept in a row</span></p>
      <p className="yr-faint num">{record.freezes} freeze held · {w.comebacks} comeback · best run {WEEKS.best} weeks</p>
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
  useTrack(record, more)
  // live: counts from rewards.stamps (keyed by the mark's name). GAP: no route gives the day each mark was last earned,
  // so lastDay (which opens Proof) stays sample.
  const count = (m: (typeof MARKS)[number]) => more.rewards.stamps?.[m.t] ?? m.count
  return (
    <div className="yr-book" role="list" aria-label="Your marks">
      {MARKS.map((m) => (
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
  useEffect(() => { if (!underTest()) void reloadRewards().then(() => loadProgress()) }, [])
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
