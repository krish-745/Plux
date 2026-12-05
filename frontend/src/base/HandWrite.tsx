import { useEffect, useMemo, useState } from 'react'
import { type Face, loadFace, write } from './hand'

interface Props {
  text: string
  /** Letter height in px. */
  size?: number
  /** Wrap width in px. */
  width?: number
  /** Pen speed in px per second. A person writes at roughly 300 to 500. */
  speed?: number
  /** Changes the wobble, so the same words written twice don't look stamped. */
  seed?: number
  /** Draw at once, no pen. For text the student has already seen written. */
  still?: boolean
  className?: string
}

/** Pause between lifting the pen and the next stroke, in ms. */
const LIFT = 35

/** Text written on by a pen, one stroke at a time, in the EMS Tech hand. Reads as plain text to a screen reader. */
export function HandWrite({ text, size = 28, width, speed = 420, seed = 1, still, className }: Props) {
  const [face, setFace] = useState<Face>()
  useEffect(() => { let on = true; loadFace().then((f) => on && setFace(f)); return () => { on = false } }, [])
  const out = useMemo(() => (face ? write(face, text, { size, width, seed }) : null), [face, text, size, width, seed])

  if (!out) return <span className={`hand hand-wait ${className ?? ''}`} style={{ fontSize: size }}>{text}</span>
  let t = 0
  return (
    <svg className={`hand ${className ?? ''}`} role="img" aria-label={text} width={Math.ceil(out.width + out.weight * 2)}
      height={Math.ceil(out.height)} viewBox={`${-out.weight} 0 ${Math.ceil(out.width + out.weight * 2)} ${Math.ceil(out.height)}`}
      data-still={still || undefined} key={`${text}|${seed}`}>
      <g fill="none" stroke="currentColor" strokeWidth={out.weight} strokeLinecap="round" strokeLinejoin="round">
        {out.strokes.map((s, i) => {
          const dur = (s.len / speed) * 1000, delay = t
          t += dur + LIFT
          return <path key={i} d={s.d} pathLength={1} style={{ ['--hd' as string]: `${Math.max(dur, 16)}ms`, ['--hw' as string]: `${delay}ms` }} />
        })}
      </g>
    </svg>
  )
}
