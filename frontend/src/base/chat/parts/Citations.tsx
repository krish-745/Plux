'use client'
/*
 * Inline citations: a small number inside Plux's words. Hover or focus it and a matte card opens with the source's
 * title, the line Plux leaned on and where it lives.
 */
import { StreamingText } from '../Chat'
import { Cite } from './Cite'
import type { Source } from './types'

/** Plux's words with their `[n]` markers drawn as citations: StreamingText (Chat.tsx) with a `cite` renderer. A number
 * with no source still shows, marked missing. */
export function CitedText({ text, sources, live = false, reveal = false, className }: { text: string; sources: readonly Source[]; live?: boolean; reveal?: boolean; className?: string }) {
  return <StreamingText text={text} live={live} reveal={reveal} className={className} cite={(ns) => ns.map((c) => <Cite key={c} n={c} source={sources.find((s) => s.n === c)} />)} />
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
