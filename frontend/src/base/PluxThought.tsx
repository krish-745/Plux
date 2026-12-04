/**
 * What Plux is thinking, in a bubble off its upper right, styled as its name tag (dark matte, a hairline, Allo).
 * For when Plux is large on screen (the diagnostic, a lesson); in the chat its words are messages instead.
 * Two small beads run from the bubble back down to the face, so it reads as a thought, not a speech balloon.
 * A new line swaps in with the enter primitive (rise, blur, 96%); the bubble grows from the corner nearest Plux.
 */
import { useLayoutEffect, useRef, type CSSProperties } from 'react'
import './plux-tag.css'

export default function PluxThought({ text, side = 'right', style, className }: {
  text: string
  /** Which side of Plux the bubble sits on; the beads trail back towards it. */
  side?: 'right' | 'left'
  style?: CSSProperties
  className?: string
}) {
  /* A wrapped line leaves the box at its max width with a ragged gap on the right. Measure the widest line the text
     actually breaks into and size the box to that, so the bubble always hugs its words. */
  const p = useRef<HTMLParagraphElement>(null)
  useLayoutEffect(() => {
    const el = p.current
    if (!el) return
    el.style.width = ''
    const r = document.createRange()
    r.selectNodeContents(el)
    /* Rects come back scaled while the bubble grows in (it starts at 60%): undo that against the layout width. */
    const k = el.offsetWidth ? el.getBoundingClientRect().width / el.offsetWidth : 1
    const widest = Math.max(0, ...[...r.getClientRects()].map((b) => b.width)) / (k || 1)
    if (widest) el.style.width = `${Math.ceil(widest) + 1}px`
  }, [text])
  return (
    <div className={['plux-thought', className].filter(Boolean).join(' ')} data-side={side} style={style} aria-live="polite">
      <p key={text} ref={p}>{text}</p>
      <i aria-hidden="true" />
      <i aria-hidden="true" />
    </div>
  )
}
