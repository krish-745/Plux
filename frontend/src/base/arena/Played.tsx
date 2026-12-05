'use client'
/**
 * The record: every match played, as the card it was against, put back on the table. A played card is dimmed with a
 * filter (never opacity, taste.md) and wears one mark at its corner, the way Today's wheel marks a done card: a tick
 * when it counted toward proof, a ring when it was practice, a split when the gradings disagreed and it didn't count.
 * The headline waits in a hover tip; a click opens the report.
 */
import { useState } from 'react'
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

/**
 * The record as cells, the way the tape and the question cells draw a level: one cell per match, oldest first, the
 * newest at the right edge. A counted match is paper with a tick, practice is an open ring, a split grading is the
 * amber edge, a grading still running is a dashed outline. A click opens the report. The same grammar as the proof
 * graph on You, so the record reads at a glance, not as a shelf.
 *
 * `say` puts a line under the cells that reads the record out: the newest match at rest, and whichever cell the
 * pointer or focus is on (its state, when, what it was, its headline). The cells stop being a code to crack.
 */
export function Record({ matches, onOpen, from, to = 'Today', say }: { matches: PlayedMatch[]; onOpen: (m: PlayedMatch) => void; from?: string; to?: string; say?: boolean }) {
  const counted = matches.filter((m) => m.state === 'counted').length
  const [on, setOn] = useState<string | null>(null)
  const shown = matches.find((m) => m.id === on) ?? matches[matches.length - 1]
  return (
    <figure className={cx('ak-record', say && 'is-say')} onPointerLeave={() => setOn(null)} onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOn(null)}>
      <ol className="ak-record-cells" aria-label={`${matches.length} matches played, ${counted} counted`}>
        {matches.map((m) => (
          <li key={m.id}>
            <button
              type="button"
              className="ak-rec"
              data-state={m.state}
              data-on={say && shown?.id === m.id ? '' : undefined}
              data-tip={say ? undefined : `${m.o.title}, ${m.when.toLowerCase()}. ${m.headline}`}
              aria-label={`${m.o.title}, ${m.when}: ${MARK[m.state].word}. ${m.headline}`}
              onPointerEnter={() => setOn(m.id)}
              onFocus={() => setOn(m.id)}
              onClick={() => onOpen(m)}
            >
              {MARK[m.state].icon && m.state !== 'practice' && <Icon name={MARK[m.state].icon!} size={11} />}
            </button>
          </li>
        ))}
      </ol>
      {say && shown ? (
        <figcaption className="ak-record-say" aria-hidden="true">
          <span className="ak-record-when" data-state={shown.state}>{MARK[shown.state].word.split(',')[0]} · {shown.when}</span>
          <b key={shown.id}>{shown.o.title}</b>
          <span key={`h-${shown.id}`} className="ak-record-head">{shown.headline}</span>
        </figcaption>
      ) : (
        <figcaption className="ak-record-cap">
          <span>{from ?? matches[0]?.when}</span>
          <span>{to}</span>
        </figcaption>
      )}
    </figure>
  )
}

export const RECORD_KEY: { state: PlayedState; word: string }[] = (['counted', 'practice', 'split'] as const).map((s) => ({ state: s, word: MARK[s].word.split(',')[0]! }))
