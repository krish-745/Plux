'use client'
/*
 * Inline citations: a small number inside Plux's words. Hover or focus it and a matte card opens with the source's
 * title, the line Plux leaned on and where it lives. `CitedText` turns "… by how much [1]." into StreamingText's words
 * with the markers among them.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@ui-sdk/react/hover-card'
import { cx } from '@/base/cx'
import { STREAM_MS, STREAM_WORDS } from '../runtime'
import Icon from '@/base/Icon'
import { splitCitations, KIND } from './words'
import type { Source } from './types'

export function Cite({ source, n }: { source?: Source; n: number }) {
  if (!source)
    return (
      <span className="cht-cite is-missing" aria-label={`Source ${n} is missing`}>
        {n}
      </span>
    )
  return (
    <HoverCard delay={250} closeDelay={120}>
      <HoverCardTrigger render={<button type="button" />} className="cht-cite" aria-label={`Source ${n}: ${source.title}`}>
        {n}
      </HoverCardTrigger>
      <HoverCardContent className="ui-pop cht-pt cht-cite-pop" side="top" sideOffset={8}>
        <p className="cht-cite-title">{source.title}</p>
        <blockquote className="cht-cite-snip">{source.snippet}</blockquote>
        <p className="cht-cite-from">
          <Icon name={KIND[source.kind].icon} size={13} />
          {source.where}
        </p>
      </HoverCardContent>
    </HoverCard>
  )
}

/**
 * Plux's words with their `[n]` markers drawn as citations, in StreamingText's own markup (Chat.tsx): the same
 * `cht-text cht-said` line, each word out of a soft blur 22 ms apart, the caret while `live`, and with `reveal` the
 * line streams in STREAM_WORDS words every STREAM_MS. A marker lands with the word before it. A number with no source
 * still shows, marked missing. Screen readers get the line whole (without the numbers) and each citation by name.
 */
export function CitedText({ text, sources, live = false, reveal = false, className }: { text: string; sources: readonly Source[]; live?: boolean; reveal?: boolean; className?: string }) {
  const pieces = splitCitations(text)
  type Tok = { w: string } | { cite: number[] }
  const tokens: Tok[] = pieces.flatMap((p): Tok[] => ('text' in p ? p.text.split(/(\s+)/).filter(Boolean).map((w) => ({ w })) : [p]))
  const total = tokens.filter((t) => 'w' in t && !/^\s+$/.test(t.w)).length
  const [upTo, setUpTo] = useState(() => (reveal && !reducedMotion() ? Math.min(STREAM_WORDS, total) : Infinity))
  useEffect(() => {
    if (upTo >= total) return
    const t = window.setTimeout(() => setUpTo((n) => n + STREAM_WORDS), STREAM_MS)
    return () => window.clearTimeout(t)
  }, [upTo, total])
  const revealing = upTo < total
  let seen = 0
  const shown = tokens.filter((t) => ('cite' in t ? seen <= upTo && seen > 0 : /^\s+$/.test(t.w) ? seen < upTo : ++seen <= upTo))
  const first = useRef<number | null>(null)
  if (first.current === null) first.current = shown.length
  const plain = pieces.map((p) => ('text' in p ? p.text : '')).join('').replace(/\s+([.,;:])/g, '$1')
  let n = 0
  return (
    <div className={cx('cht-text cht-said cht-cited', className, { live: live || revealing })}>
      <span className="tw:sr-only">{plain}</span>
      {shown.map((t, i) => {
        const w = { '--w': i < first.current! ? n++ : 0 } as CSSProperties
        if ('cite' in t)
          return (
            <span key={i} className="cht-cites" style={w}>
              {t.cite.map((c) => (
                <Cite key={c} n={c} source={sources.find((s) => s.n === c)} />
              ))}
            </span>
          )
        return /^\s+$/.test(t.w) ? (
          t.w
        ) : (
          <span key={i} aria-hidden="true" style={w}>
            {t.w}
          </span>
        )
      })}
      {(live || revealing) && <i className="cht-caret-live" aria-hidden="true" />}
    </div>
  )
}

const reducedMotion = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** The sources under a cited answer, numbered as in the text: one quiet line each. */
export function SourceList({ sources }: { sources: readonly Source[] }) {
  if (!sources.length) return null
  return (
    <ol className="cht-sources" aria-label="Sources">
      {sources.map((s) => (
        <li key={s.id}>
          <span className="cht-cite is-still" aria-hidden="true">
            {s.n}
          </span>
          <span className="cht-sources-title">{s.title}</span>
          <span className="cht-sources-where">{s.where}</span>
        </li>
      ))}
    </ol>
  )
}
