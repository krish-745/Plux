/**
 * Plux's name tag: the pill that sits under the mascot (the "Dot" reference), with the braced {plux} wordmark in it.
 * While the agent works, the tag morphs into what it's doing ("Reading", "Thinking"), the way a terminal agent names
 * its step: the pill's width springs to the new content, the wordmark blurs out, the status rises in with the ASCII
 * spinner from ui.css (`ui-status` working). When the work ends it morphs back to the wordmark.
 *
 * Use it under any mascot: `<PluxTag status={busy ? 'Reading' : null} />`. `PluxWithTag` is the mascot and tag together.
 */
import { useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import Logo from './Logo'
import Face from './Face'
import type { MoodId } from './moods'
import './plux-tag.css'

/** Verbs for a status, in the product's voice: plain words, and one wink. */
export const PLUX_STEPS = ['Reading', 'Thinking', 'Noting it', 'Sorting', 'Combobulating'] as const

export function PluxTag({ status = null, size = 32, className }: {
  /** What Plux is doing, or null for its name. */
  status?: string | null
  /** Pill height in px; the wordmark and type scale with it. */
  size?: number
  className?: string
}) {
  const name = useRef<HTMLSpanElement>(null)
  const word = useRef<HTMLSpanElement>(null)
  const [w, setW] = useState<number | null>(null)
  /* The status stays drawn while it fades out, so the morph back has something to leave. */
  const [shown, setShown] = useState(status)
  if (status && status !== shown) setShown(status)

  useLayoutEffect(() => {
    const el = status ? word.current : name.current
    if (!el) return
    setW(el.offsetWidth)
    /* The wordmark can lay out after the first measure (fonts, a parent's scale settling), which left the pill short
       of "{plux}". Keep the width true to whatever the live layer measures now. */
    if (typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => setW(el.offsetWidth))
    ro.observe(el)
    return () => ro.disconnect()
  }, [status, shown, size])

  return (
    <span
      className={['plux-tag', className].filter(Boolean).join(' ')}
      data-busy={status ? '' : undefined}
      style={{ '--tag-h': `${size}px`, width: w ? `calc(${w}px + var(--tag-h) * 0.88)` : undefined } as CSSProperties}
      role="status"
      aria-label={status ? `Plux: ${status}` : 'Plux'}
    >
      <span ref={name} className="plux-tag-name" aria-hidden="true">
        <Logo variant="braced" height={Math.round(size * 0.52)} />
      </span>
      <span ref={word} className="plux-tag-word" aria-hidden="true" key={shown ?? ''}>
        {shown}
      </span>
    </span>
  )
}

/** The mascot with its tag under it, the tag's top tucked just under the face. */
export function PluxWithTag({ mood = 'rest', size = 96, status = null, tone = 'Paper' }: {
  mood?: MoodId
  size?: number
  status?: string | null
  tone?: string
}) {
  return (
    <span className="plux-with-tag" style={{ '--plux': `${size}px` } as CSSProperties}>
      <Face mood={mood} size={size} tone={tone} />
      <PluxTag status={status} size={Math.round(size / 3)} />
    </span>
  )
}
