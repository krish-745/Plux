'use client'
/**
 * Arena kit v2: the hint ladder as a deck of slips (R-034, R-130). Hints are free, so the ladder is an object on the
 * table, not a menu: a short stack of paper slips with the next rung's name on top and the others' edges showing
 * under it. One tap turns the top slip over onto the list (it opens from its top edge, the way the opponent's card turns), and the
 * next rung is the new top. The last rung says, before it's taken, that taking it means this one won't count.
 *
 * The deck is one button; `H` takes the next rung when the room wires it. Locked once the question is answered.
 */
import type { CSSProperties, ReactNode } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import './arena-kit.css'

export interface Rung { label: string; body: ReactNode }

export function HintStack({ rungs, open, onOpen, locked, last = 'This one won’t count' }: { rungs: Rung[]; open: number; onOpen: () => void; locked?: boolean; last?: string }) {
  const left = rungs.length - open
  const top = rungs[open]
  return (
    <div className="ak-hints">
      {open > 0 && (
        <ol className="ak-hint-list" aria-label="Hints taken">
          {rungs.slice(0, open).map((r, i) => (
            <li key={r.label} className={cx('ak-slip is-open', i === rungs.length - 1 && 'is-show')} style={{ '--i': i } as CSSProperties}>
              <b>{r.label}</b>
              <div className="ak-slip-body">{r.body}</div>
            </li>
          ))}
        </ol>
      )}
      {top && (
        <button type="button" className="ak-deck" disabled={locked} onClick={onOpen} data-left={left} aria-label={`${top.label}. ${open === rungs.length - 1 ? last : 'Free'}. ${left} left`}>
          {Array.from({ length: left - 1 }, (_, i) => <span key={i} className="ak-deck-under" style={{ '--d': left - 1 - i } as CSSProperties} aria-hidden="true" />)}
          <span className="ak-slip is-top" aria-hidden="true">
            <span className="ak-slip-head">
              <b>{top.label}</b>
              <kbd className="ui-kbd">H</kbd>
            </span>
            <small>{open === rungs.length - 1 ? <><Icon name="alert" size={12} /> {last}</> : 'Free. Tap to turn it over'}</small>
          </span>
        </button>
      )}
    </div>
  )
}
