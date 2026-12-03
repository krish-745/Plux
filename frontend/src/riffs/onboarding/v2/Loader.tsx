/**
 * The wait between the last answer and Today. Each line is a real step and names what it is doing (design skill:
 * "A loading state names the step it's on"). One wink, on the last line only (copy-voice: one wink per wait).
 */
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'

export default function Loader({ steps, onDone }: { steps: string[]; onDone: () => void }) {
  const [at, setAt] = useState(0)
  useEffect(() => {
    if (at >= steps.length) {
      const t = setTimeout(onDone, 380)
      return () => clearTimeout(t)
    }
    const t = setTimeout(() => setAt((a) => a + 1), 620)
    return () => clearTimeout(t)
  }, [at, steps.length, onDone])

  return (
    <ol className="v2-load" aria-live="polite">
      {steps.map((s, i) => (
        <li key={s} data-state={i < at ? 'done' : i === at ? 'now' : 'next'}>
          <span className="v2-load-mark">{i < at ? <Icon name="check" size={14} /> : <i />}</span>
          {s}
        </li>
      ))}
    </ol>
  )
}
