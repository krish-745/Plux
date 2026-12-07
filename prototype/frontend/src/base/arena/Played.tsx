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
export interface PlayedMatch { id: string; o: Pick<Opponent, 'art' | 'tint' | 'title'> & { icon?: string }; when: string; state: PlayedState; headline: string }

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
 * The record, read at a glance (lead, 5 Dec: "there has to be a much better way"). Still Arena's grammar, cells, but
 * nothing to decode:
 * - the tally on top is the key: how many counted, were practice, split, are grading, each beside its own swatch;
 * - each cell wears what the match was (the opponent's icon), so the row says what you played, and its fill says
 *   whether it counted (paper: counted, open ring: practice, amber: split, dashed: still grading);
 * - a line under the cells runs from the first match to today;
 * - `say` reads one match out under it: the newest at rest, or whichever cell the pointer or focus is on.
 * A click opens the report.
 */
const ORDER: PlayedState[] = ['counted', 'practice', 'split', 'grading']
const TALLY_WORD: Record<PlayedState, string> = { counted: 'counted', practice: 'practice', split: 'split', grading: 'grading' }

export function Record({ matches, onOpen, from, to = 'Today', say }: { matches: PlayedMatch[]; onOpen: (m: PlayedMatch) => void; from?: string; to?: string; say?: boolean }) {
  const counted = matches.filter((m) => m.state === 'counted').length
  const [on, setOn] = useState<string | null>(null)
  const shown = matches.find((m) => m.id === on) ?? matches[matches.length - 1]
  const tally = ORDER.map((st) => ({ st, n: matches.filter((m) => m.state === st).length })).filter((t) => t.n > 0)
  return (
    <figure className={cx('ak-record', say && 'is-say')} onPointerLeave={() => setOn(null)} onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOn(null)}>
      <p className="ak-record-tally" aria-label={tally.map((t) => `${t.n} ${TALLY_WORD[t.st]}`).join(', ')}>
        {tally.map((t) => (
          <span key={t.st} className="ak-tally" data-state={t.st}>
            <i className="ak-rec-swatch" data-state={t.st} aria-hidden="true" />
            <b>{t.n}</b> {TALLY_WORD[t.st]}
          </span>
        ))}
      </p>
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
              {m.o.icon ? <Icon name={m.o.icon} size={13} /> : MARK[m.state].icon && <Icon name={MARK[m.state].icon!} size={11} />}
            </button>
          </li>
        ))}
      </ol>
      <figcaption className="ak-record-cap" aria-hidden="true">
        <span>{from ?? matches[0]?.when}</span>
        <span>{to}</span>
      </figcaption>
      {say && shown && (
        <p className="ak-record-say" aria-hidden="true">
          <span className="ak-record-when" data-state={shown.state}>{MARK[shown.state].word.split(',')[0]} · {shown.when}</span>
          <b key={shown.id}>{shown.o.title}</b>
          <span key={`h-${shown.id}`} className="ak-record-head">{shown.headline}</span>
        </p>
      )}
    </figure>
  )
}

export const RECORD_KEY: { state: PlayedState; word: string }[] = (['counted', 'practice', 'split'] as const).map((s) => ({ state: s, word: MARK[s].word.split(',')[0]! }))
