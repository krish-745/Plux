'use client'
/*
 * Inline citations: a small number inside Plux's words. Hover or focus it and a matte card opens with the source's
 * title, the line Plux leaned on and where it lives. `CitedText` turns "… by how much [1]." into words and markers.
 */
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@ui-sdk/react/hover-card'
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

/** Plux's words with their `[n]` markers drawn as citations. A number with no source still shows, marked missing. */
export function CitedText({ text, sources, className = 'cht-text' }: { text: string; sources: readonly Source[]; className?: string }) {
  return (
    <div className={className}>
      {splitCitations(text).map((p, i) =>
        'text' in p ? (
          <span key={i}>{p.text}</span>
        ) : (
          <span key={i} className="cht-cites">
            {p.cite.map((n) => (
              <Cite key={n} n={n} source={sources.find((s) => s.n === n)} />
            ))}
          </span>
        )
      )}
    </div>
  )
}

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
