'use client'
/*
 * Funda's motion for a number or a short label that changes in place: the glass kit's letter motion (each new
 * character comes out of a blur and the dark, glass-layer.tsx), applied only to the characters that changed. A timer
 * going 4:10 to 4:09 moves one digit; "3d" to "Today" re-forms the word. Nothing plays on the first paint, and under
 * reduced motion the kit's CSS turns it into a plain swap. The whole value is read once by assistive tech.
 */
import { type CSSProperties, useRef } from 'react'
import { GlassStyles } from './glass-layer'

export function GlassTicker({ value, className }: { value: string | number; className?: string }) {
  const text = String(value)
  const seen = useRef<string | null>(null)
  const turn = useRef(0)
  const keys = useRef<string[]>([])
  const before = seen.current
  if (before !== text) {
    // A character keeps its key (and so stays still) while it and its place from the right are unchanged.
    const old = keys.current
    const next: string[] = []
    if (before !== null) turn.current += 1
    for (let i = 0; i < text.length; i++) {
      const fromEnd = text.length - i
      const j = (before?.length ?? 0) - fromEnd
      next.push(before !== null && j >= 0 && before[j] === text[i] && old[j] ? old[j]! : `${turn.current}-${i}`)
    }
    keys.current = next
    seen.current = text
  }
  const first = before === null && turn.current === 0
  return (
    <span className={className} style={{ fontVariantNumeric: 'tabular-nums' }}>
      <GlassStyles />
      <span aria-hidden>
        {Array.from(text, (ch, i) =>
          first || keys.current[i]!.startsWith('0-') ? (
            <span key={keys.current[i]}>{ch}</span>
          ) : (
            <span key={keys.current[i]} data-glass-letter="" style={{ display: 'inline-block', whiteSpace: 'pre', '--glass-c': i } as CSSProperties}>
              {ch}
            </span>
          )
        )}
      </span>
      <span className="tw:sr-only">{text}</span>
    </span>
  )
}

export default GlassTicker
