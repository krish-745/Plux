'use client'
/*
 * Find in the conversation: a bar over the thread with the query, "2 of 5", ↑↓ (or Enter, Shift Enter) to step and
 * Esc to close. `Marked` draws a message's words with its matches marked and the current one lit; `useFind` keeps the
 * query, the matches and where you are.
 */
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import Icon from '@/base/Icon'
import { findMatches, type Match } from './words'
import type { FindMessage } from './types'

export function useFind(msgs: readonly FindMessage[], initial = '') {
  const [query, setQuery] = useState(initial)
  const [index, setIndex] = useState(0)
  const matches = useMemo(() => findMatches(msgs, query), [msgs, query])
  useEffect(() => setIndex(0), [query])
  const step = (d: 1 | -1) => setIndex((i) => (matches.length ? (i + d + matches.length) % matches.length : 0))
  return { query, setQuery, matches, index: matches.length ? Math.min(index, matches.length - 1) : -1, step }
}

export function FindBar({ query, onQuery, count, index, onStep, onClose }: { query: string; onQuery: (q: string) => void; count: number; index: number; onStep: (d: 1 | -1) => void; onClose?: () => void }) {
  const has = query.trim().length > 0
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      onStep(e.key === 'ArrowUp' || (e.key === 'Enter' && e.shiftKey) ? -1 : 1)
    } else if (e.key === 'Escape' && onClose) {
      e.preventDefault()
      onClose()
    }
  }
  return (
    <div className="cht-pt cht-find" role="search" aria-label="Find in this chat">
      <label className="cht-search cht-find-field">
        <Icon name="magnifier" size={15} />
        <input aria-label="Find in this chat" placeholder="Find in this chat" value={query} onChange={(e) => onQuery(e.target.value)} onKeyDown={onKey} />
        {has && (
          <span className="cht-find-count" aria-live="polite">
            {count ? `${index + 1} of ${count}` : 'No matches'}
          </span>
        )}
      </label>
      <button type="button" className="ghost cht-ghost-sm" aria-label="Previous match" disabled={!count} onClick={() => onStep(-1)}>
        <Icon name="chev" size={15} className="cht-rot-up" />
      </button>
      <button type="button" className="ghost cht-ghost-sm" aria-label="Next match" disabled={!count} onClick={() => onStep(1)}>
        <Icon name="chev" size={15} className="cht-rot-down" />
      </button>
      {onClose && (
        <button type="button" className="ghost cht-ghost-sm" aria-label="Close find" onClick={onClose}>
          <Icon name="close" size={14} />
        </button>
      )}
    </div>
  )
}

/** A message's text with every match marked; the current one is lit and scrolled into view. */
export function Marked({ msg, matches, current }: { msg: FindMessage; matches: readonly Match[]; current?: Match }) {
  const mine = matches.filter((m) => m.msg === msg.id)
  const ref = useRef<HTMLElement>(null)
  useEffect(() => {
    if (current?.msg === msg.id) ref.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' })
  }, [current, msg.id])
  if (!mine.length) return <>{msg.text}</>
  const out: React.ReactNode[] = []
  let at = 0
  mine.forEach((m, i) => {
    if (m.start > at) out.push(msg.text.slice(at, m.start))
    const on = current === m
    out.push(
      <mark key={i} ref={on ? ref : undefined} className="cht-mark" data-current={on || undefined}>
        {msg.text.slice(m.start, m.end)}
      </mark>
    )
    at = m.end
  })
  if (at < msg.text.length) out.push(msg.text.slice(at))
  return <>{out}</>
}
