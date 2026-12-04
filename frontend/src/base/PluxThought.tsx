/**
 * What Plux is thinking, in a bubble off its upper right, styled as its name tag (dark matte, a hairline, Allo).
 * For when Plux is large on screen (the diagnostic, a lesson); in the chat its words are messages instead.
 * Two small beads run from the bubble back down to the face, so it reads as a thought, not a speech balloon.
 * A new line swaps in with the enter primitive (rise, blur, 96%); the bubble grows from the corner nearest Plux.
 */
import type { CSSProperties } from 'react'
import './plux-tag.css'

export default function PluxThought({ text, side = 'right', style, className }: {
  text: string
  /** Which side of Plux the bubble sits on; the beads trail back towards it. */
  side?: 'right' | 'left'
  style?: CSSProperties
  className?: string
}) {
  return (
    <div className={['plux-thought', className].filter(Boolean).join(' ')} data-side={side} style={style} aria-live="polite">
      <p key={text}>{text}</p>
      <i aria-hidden="true" />
      <i aria-hidden="true" />
    </div>
  )
}
