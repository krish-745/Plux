/**
 * You → Stamps and chalk (`03d` §2, R-194): the chalk tier from the lifetime total (ECO-12), the stamp book (ECO-11)
 * and the shop with its limits (ECO-02). Rules in `economy.ts`.
 */
import { useState, type CSSProperties } from 'react'
import Icon from '@/base/Icon'
import { journey } from '@/base/journey'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CHALK, SHOP, STAMPS, buy, cantBuy, chalkName, economy, lifetime, tierOf } from './economy'
import { log } from './log'
import './rewards.css'

export default function Rewards() {
  useTrack(economy, journey, log)
  const [last, setLast] = useState('')
  const total = lifetime()
  const t = tierOf(total)
  const ink = CHALK[t.tier]!
  return (
    <div className="rw" data-req="R-194">
      <section className="rw-tier" aria-labelledby="rw-tier-h" data-req="ECO-12" style={{ '--chalk': ink, '--part': t.part } as CSSProperties}>
        <span className="rw-stroke" aria-hidden="true" />
        <div>
          <h3 id="rw-tier-h">
            Tier {t.tier}
            {t.stars > 0 && ` and ${t.stars} ${t.stars === 1 ? 'star' : 'stars'}`} · {chalkName[t.tier]} chalk
          </h3>
          <div className="rw-bar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(t.part * 100)} aria-label={`Toward ${t.tier < 10 ? `tier ${t.tier + 1}` : 'the next star'}`}>
            <i />
          </div>
          <p>
            {t.toNext} more to {t.tier < 10 ? `tier ${t.tier + 1}, ${chalkName[t.tier + 1]} chalk on your Board` : 'the next star'}. {total.toLocaleString('en-IN')} earned in all; spending never lowers it.
          </p>
        </div>
      </section>

      <section aria-labelledby="rw-stamps-h" data-req="ECO-11">
        <h3 id="rw-stamps-h">Stamp book</h3>
        <ol className="rw-stamps">
          {STAMPS.map((s, i) => {
            const n = economy.stamps[s.id] ?? 0
            return (
              <li key={s.id} className={cx('rw-stamp', { none: !n })} style={{ '--i': i } as CSSProperties}>
                <span className="stamp" data-stamp={s.id}>
                  {s.id}
                </span>
                <b>{n ? `× ${n}` : 'Not yet'}</b>
                <small>{s.line}</small>
              </li>
            )
          })}
        </ol>
        <p className="rw-note">Stamps pay nothing. They’re the moments worth keeping.</p>
      </section>

      <section aria-labelledby="rw-shop-h" data-req="ECO-02">
        <div className="rw-shop-head">
          <h3 id="rw-shop-h">Shop</h3>
          <span>
            <Icon name="bolt" size={16} /> {journey.points} to spend
          </span>
        </div>
        <ul className="rw-shop">
          {SHOP.map((item) => {
            const why = cantBuy(item, log.today)
            return (
              <li key={item.id} className="rw-item">
                <span className="rw-item-icon" aria-hidden="true">
                  <Icon name={item.icon} size={22} />
                </span>
                <b>{item.t}</b>
                {item.limit && <small>{item.id === 'freeze' ? `${item.limit}. You hold ${economy.freezes}` : item.limit}</small>}
                <button type="button" className="pill small ghosted" disabled={!!why} onClick={() => buy(item, log.today) && setLast(item.t)}>
                  {why ?? `Buy for ${item.price}`}
                </button>
              </li>
            )
          })}
        </ul>
        <p className="rw-note" role="status">
          {last ? `Bought: ${last.toLowerCase()}. Your tier stays where it was.` : 'Deeper cards are on your Plan’s branches. Nothing here is needed for your goal.'}
        </p>
      </section>
    </div>
  )
}
