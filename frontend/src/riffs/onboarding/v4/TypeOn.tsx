/**
 * Soft ASCII typing: each letter arrives as a dim glyph from the ASCII look's ramp, flickers once or twice, and settles
 * into the real letter, left to right. Spaces and punctuation go quicker, so the line types in phrases rather than at a
 * metronome's pace. The full line is laid out from the first frame (unrevealed letters are transparent), so nothing
 * reflows. Screen readers get the plain text. Reduced motion shows the line at once.
 */
import { useEffect, useRef, useState } from 'react'

const RAMP = '.:-=+*#%@'
/** ms between letters, by what the letter is. */
const GAP = (c: string) => (c === ' ' ? 18 : /[.,?!]/.test(c) ? 90 : 26)
/** How long a letter stays a glyph before it settles. */
const SETTLE = 120

export default function TypeOn({ text, onDone, delay = 0 }: { text: string; onDone?: () => void; delay?: number }) {
  const [now, setNow] = useState(-1)
  const done = useRef(onDone)
  done.current = onDone

  /* When each letter starts, from the start of the line. */
  const starts = useRef<number[]>([])
  if (starts.current.length !== text.length) {
    let at = 0
    starts.current = [...text].map((c) => {
      const s = at
      at += GAP(c)
      return s
    })
  }
  const end = (starts.current.at(-1) ?? 0) + SETTLE

  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setNow(Infinity)
      done.current?.()
      return
    }
    let raf = 0
    const t0 = performance.now() + delay
    const tick = (t: number) => {
      const e = t - t0
      setNow(e)
      if (e < end) raf = requestAnimationFrame(tick)
      else done.current?.()
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [text, delay, end])

  return (
    <>
      <span className="v2-sr">{text}</span>
      <span className="v2-type" aria-hidden="true">
        {[...text].map((c, i) => {
          const k = now - starts.current[i]!
          if (c === ' ') return ' '
          if (k < 0) return <span key={i} className="v2-type-wait">{c}</span>
          if (k < SETTLE) {
            /* Two or three glyph swaps on the way in, picked from the time so a re-render doesn't reshuffle them. */
            const g = RAMP[(i * 7 + Math.floor(k / 45) * 3) % RAMP.length]
            return <span key={i} className="v2-type-glyph" data-c={c}>{g}</span>
          }
          return <span key={i} className="v2-type-in">{c}</span>
        })}
      </span>
    </>
  )
}
