'use client'
/**
 * The roster as a rack of cards (the wall-of-decks ref): every opponent is a small card standing on a ledge. Hover tips
 * one toward you and plays its art; the picked one stands taller and outlined, the loudest thing on the ledge. Groups
 * keep their order (up next, picked for you, also, on request) with a quiet word over each. One radio group under the
 * hood, so arrows move the pick and the rack reads as a choice, not a row of links.
 */
import { useRef, type KeyboardEvent } from 'react'
import { cx } from '@/base/cx'
import { MiniCard } from './MatchCard'
import type { Opponent } from './types'
import './arena-kit.css'

export interface RackGroup { word: string; items: Opponent[] }

export function Rack({ groups, sel, onPick, more, label = 'Who you face' }: {
  groups: RackGroup[]
  sel: string
  onPick: (id: string) => void
  /** a fold at the end: the rooms only offered on request */
  more?: { n: number; open: boolean; onToggle: () => void }
  label?: string
}) {
  const box = useRef<HTMLDivElement>(null)
  const flat = groups.flatMap((g) => g.items)
  const key = (e: KeyboardEvent) => {
    const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
    if (!d) return
    e.preventDefault()
    const i = flat.findIndex((o) => o.id === sel)
    const next = flat[(i + d + flat.length) % flat.length]!
    onPick(next.id)
    box.current?.querySelector<HTMLElement>(`[data-id="${next.id}"]`)?.focus()
  }
  return (
    <div ref={box} className="ak-rack" role="radiogroup" aria-label={label} onKeyDown={key}>
      {groups.map((g) => (
        <div key={g.word} className="ak-rack-group">
          <span className="ak-rack-word">{g.word}</span>
          <div className="ak-ledge">
            {g.items.map((o) => {
              const on = o.id === sel
              return (
                <button key={o.id} type="button" role="radio" aria-checked={on} tabIndex={on ? 0 : -1} data-id={o.id} className={cx('ak-slot', on && 'on')} onClick={() => onPick(o.id)}>
                  <span className="ak-slot-card"><MiniCard o={o} /></span>
                  <span className="ak-slot-cap"><b>{o.title}</b><small>{o.mins} min</small></span>
                </button>
              )
            })}
          </div>
        </div>
      ))}
      {more && (
        <div className="ak-rack-group">
          <span className="ak-rack-word" aria-hidden="true">&nbsp;</span>
          <div className="ak-ledge">
            <button type="button" className="ak-slot ak-more" aria-expanded={more.open} onClick={more.onToggle}>
              <span className="ak-slot-card"><span className="ak-more-stack" aria-hidden="true"><i /><i /><i /></span></span>
              <span className="ak-slot-cap"><b>{more.open ? 'Fewer' : `${more.n} more`}</b><small>{more.open ? 'Fold them' : 'On request'}</small></span>
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
