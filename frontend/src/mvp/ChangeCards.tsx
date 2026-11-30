/**
 * HOME-02: up to three change cards. Funda's own changes show Undo, proposals show Approve and Not this.
 * "Not this" asks for the reason in one tap and offers the best valid alternative (CHG-06).
 * Paper, like the Plan's change toast: on this app, paper means "Funda changed something".
 */
import { useState } from 'react'
import Drift from '@/base/Drift'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { TransitionGroup } from '@/base/Transition'
import { useTrack } from '@/base/store'
import { feel } from '@/base/theme'
import { FACTOR_WORD, NOT_THIS, TIER_WORD, approve, decline, keep, log, openChanges, undo, type Change } from './log'
import './screens-b.css'

/** `titled` is off on Today's changes subpage, whose page title already says it (review H3). */
export default function ChangeCards({ titled = true }: { titled?: boolean }) {
  useTrack(log)
  const list = openChanges()
  return (
    <section className="mv-changes" aria-label="Changes" data-req="HOME-02">
      {titled ? (
        <h2>
          Changes <small>{list.length ? `${list.length} to look at` : 'All seen'}</small>
        </h2>
      ) : (
        <p className="mv-sub-note">{list.length ? `${list.length} to look at` : 'All seen'}</p>
      )}
      {list.length === 0 && <Drift id="empty-drift-route" loop={false} className="empty-drift" />}
      {list.length === 0 && <p className="mv-empty">Nothing new. When I move something in your plan, it shows up here first.</p>}
      <TransitionGroup tag="div" name="forget" className="mv-change-list">
        {list.map((c) => (
          <ChangeCard key={c.id} c={c} />
        ))}
      </TransitionGroup>
    </section>
  )
}

/** One change, decided in place. `compact` is Today's peek: one reason line and no source. */
export function ChangeCard({ c, compact = false }: { c: Change; compact?: boolean }) {
  const [asking, setAsking] = useState(false)
  const proposed = c.state === 'proposed'
  return (
    <article className={cx('mv-change', { compact })} data-tier={c.tier}>
      <small className="mv-tier">
        {TIER_WORD[c.tier]} · {proposed ? 'Proposed' : 'Done'}
      </small>
      <b>{c.title}</b>
      {/* R-014: before and after in plain words, and the factor that moved (R-254) */}
      {c.before && c.after && (
        <p className="b-diff" aria-label={`Before: ${c.before}. After: ${c.after}.`}>
          <s>{c.before}</s>
          <Icon name="arrow" size={14} />
          <b>{c.after}</b>
        </p>
      )}
      <p>{c.why}</p>
      {c.factor && <small className="b-factor">Moved by: {FACTOR_WORD[c.factor].toLowerCase()}</small>}
      {!compact && <small className="mv-src">Based on: {c.source}</small>}
      {asking ? (
        <div className="mv-why" role="group" aria-label="Why not?">
          <span>Why not?</span>
          {NOT_THIS.map((r) => (
            <button
              key={r}
              className="pill small"
              onClick={(e) => {
                decline(c.id, r)
                feel('replan', e.currentTarget)
              }}
            >
              {r}
            </button>
          ))}
        </div>
      ) : (
        <div className="mv-acts">
          {proposed ? (
            <>
              <button className="pill small" onClick={(e) => (approve(c.id), feel('right', e.currentTarget))}>
                <Icon name="check" size={14} /> Approve
              </button>
              <button className="pill small mv-quiet" onClick={() => setAsking(true)}>
                Not this
              </button>
            </>
          ) : (
            <>
              <button className="pill small" onClick={(e) => (undo(c.id), feel('replan', e.currentTarget))}>
                <Icon name="undo" size={14} /> Undo
              </button>
              <button className="pill small mv-quiet" onClick={() => keep(c.id)}>
                Keep it
              </button>
            </>
          )}
          {c.href && !compact && (
            <a className="mv-see" href={c.href}>
              See it
            </a>
          )}
        </div>
      )}
    </article>
  )
}
