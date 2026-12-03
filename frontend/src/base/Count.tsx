/** transitions.dev number pop-in. The last two digits ride in a beat behind the rest. */
import { useEffect, useRef } from 'react'
import { GlassTicker } from './glass/glass-ticker'
import { useMvp } from '@/mvp/edition'

export default function Count({ value }: { value: number | string }) {
  // /mvp: one motion for every changing number, the glass letter (GlassTicker). / keeps its pop-in.
  if (useMvp()) return <GlassTicker className="count" value={value} />
  return <PopCount value={value} />
}

function PopCount({ value }: { value: number | string }) {
  const digits = String(value).split('')
  const group = useRef<HTMLSpanElement>(null)
  const first = useRef(true)
  useEffect(() => {
    if (first.current) {
      first.current = false
      return
    }
    const g = group.current
    if (!g) return
    g.classList.remove('is-animating')
    void g.offsetHeight
    g.classList.add('is-animating')
  }, [value])
  const stagger = (i: number) => (i === digits.length - 2 ? '1' : i === digits.length - 1 ? '2' : undefined)
  return (
    <span ref={group} className="count t-digit-group is-animating">
      {digits.map((d, i) => (
        <span key={i} className="t-digit" data-stagger={stagger(i)}>
          {d}
        </span>
      ))}
    </span>
  )
}
