'use client'
/**
 * Arena v2's copy of the kit's roster (src/base/arena/Roster.tsx, shared with v1): each row leads with the room's own scene
 * (src/base/cards roomArt) instead of an icon in a tint, so a room is a place, never a skill's or a task's picture.
 *
 * Arena kit v2: the roster, a quiet list of who you can face. Each row is the opponent's icon in its own tint, its
 * name, a lean mark and its minutes. The lean mark is the tape in miniature: one small cell per axis of the goal,
 * amber where this opponent pushes past the student's level. So the list answers "where will it lean on me?" before
 * a pick, in the same grammar the stage uses after one. No cards: the stage carries the match, the list only chooses.
 *
 * One radio group: arrows move the pick, the picked row is the loudest (filled, full ink). Groups keep their order
 * (up next, picked for you, also, on request) with a faint word over each.
 */
import { EmptyState } from '@/base/motion/EmptyState'
import { useRef, type CSSProperties, type KeyboardEvent } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { roomArt } from '@/base/cards'
import type { Axis, Opponent } from '@/base/arena'
import '@/base/arena/arena-kit.css'

export interface RosterGroup { word: string; items: Opponent[] }

const TINT = (t: Opponent['tint']) => (t === 'paper' ? 'var(--note)' : `var(--c-${t})`)

export function LeanMark({ axes }: { axes: Axis[] }) {
  return (
    <span className="ak-lean" aria-hidden="true">
      {axes.map((a) => <i key={a.k} data-gap={a.push > a.you ? '' : undefined} data-on={a.push > 0 ? '' : undefined} />)}
    </span>
  )
}

export function Roster({ groups, sel, onPick, axes, more, label = 'Who you face' }: {
  groups: RosterGroup[]
  sel: string
  onPick: (id: string) => void
  /** the opponent's push laid on the student's levels, for the lean mark */
  axes: (o: Opponent) => Axis[]
  /** a fold at the end: the rooms only offered on request */
  more?: { n: number; open: boolean; onToggle: () => void }
  label?: string
}) {
  const box = useRef<HTMLDivElement>(null)
  const flat = groups.flatMap((g) => g.items)
  const key = (e: KeyboardEvent) => {
    const d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0
    if (!d || !(e.target as HTMLElement).closest('[role=radio]')) return
    e.preventDefault()
    const i = flat.findIndex((o) => o.id === sel)
    const next = flat[(i + d + flat.length) % flat.length]!
    onPick(next.id)
    box.current?.querySelector<HTMLElement>(`[data-id="${next.id}"]`)?.focus()
  }
  if (!flat.length) return <EmptyState scene="deck" title="No one to face yet">Pick a goal and its rooms show up here.</EmptyState>
  return (
    <div ref={box} className="ak-roster" onKeyDown={key}>
      <div role="radiogroup" aria-label={label} className="ak-roster-list">
        {groups.map((g) => (
          <div key={g.word} className="ak-roster-group" role="presentation">
            <span className="ak-roster-word">{g.word}</span>
            {g.items.map((o) => {
              const on = o.id === sel
              const ax = axes(o)
              const gaps = ax.filter((a) => a.push > a.you).map((a) => a.k.toLowerCase())
              return (
                <button
                  key={o.id}
                  type="button"
                  role="radio"
                  aria-checked={on}
                  tabIndex={on ? 0 : -1}
                  data-id={o.id}
                  className={cx('ak-who', on && 'on')}
                  style={{ '--ak-tint': TINT(o.tint) } as CSSProperties}
                  data-tip={gaps.length ? `Leans on ${gaps.slice(0, 2).join(' and ')}${gaps.length > 2 ? `, +${gaps.length - 2}` : ''}` : 'Nothing past you'}
                  onClick={() => onPick(o.id)}
                >
                  <span className="ak-who-ic ar2-scene"><img src={roomArt(o.id)} alt="" draggable={false} /></span>
                  <b>{o.title}</b>
                  <LeanMark axes={ax} />
                  <small>{o.mins} min</small>
                </button>
              )
            })}
          </div>
        ))}
      </div>
      {more && (
        <button type="button" className="pill small ghosted ak-roster-more" aria-expanded={more.open} onClick={more.onToggle}>
          {more.open ? 'Fewer' : `${more.n} more, on request`}
          <Icon name="chev" size={14} style={{ rotate: more.open ? '-90deg' : '90deg' }} />
        </button>
      )}
    </div>
  )
}
