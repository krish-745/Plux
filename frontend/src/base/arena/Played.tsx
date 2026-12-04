'use client'
/**
 * The record: every match played, as the card it was against, put back on the table. A played card is dimmed with a
 * filter (never opacity, taste.md) and wears one mark at its corner, the way Today's wheel marks a done card: a tick
 * when it counted toward proof, a ring when it was practice, a split when the gradings disagreed and it didn't count.
 * The headline waits in a hover tip; a click opens the report.
 */
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { MiniCard } from './MatchCard'
import type { Opponent } from './types'
import './arena-kit.css'

export type PlayedState = 'counted' | 'practice' | 'split' | 'grading'
export interface PlayedMatch { id: string; o: Pick<Opponent, 'art' | 'tint' | 'title'>; when: string; state: PlayedState; headline: string }

const MARK: Record<PlayedState, { icon: string | null; word: string }> = {
  counted: { icon: 'check', word: 'Counted' },
  practice: { icon: null, word: 'Practice' },
  split: { icon: 'alert', word: 'Split, not counted' },
  grading: { icon: 'clock', word: 'Grading' },
}

export function Played({ matches, onOpen }: { matches: PlayedMatch[]; onOpen: (m: PlayedMatch) => void }) {
  return (
    <ol className="ak-played" aria-label="Matches played">
      {matches.map((m) => (
        <li key={m.id}>
          <button type="button" className={cx('ak-played-card', `is-${m.state}`)} data-tip={`${MARK[m.state].word}. ${m.headline}`} onClick={() => onOpen(m)}>
            <span className="ak-played-face">
              <MiniCard o={m.o} w={64} />
              <span className="ak-mark" data-state={m.state} aria-hidden="true">{MARK[m.state].icon && <Icon name={MARK[m.state].icon!} size={11} />}</span>
            </span>
            <span className="ak-slot-cap"><b>{m.o.title}</b><small>{m.when}</small></span>
          </button>
        </li>
      ))}
    </ol>
  )
}
