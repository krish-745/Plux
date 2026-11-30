/** A segmented control with the transitions.dev sliding pill. */
import { useEffect, useLayoutEffect, useRef } from 'react'
import { cx } from './cx'

export default function Tabs({ options, value, onChange, label, quiet }: { options: { id: string; label: string }[]; value: string; onChange: (id: string) => void; label: string; quiet?: boolean }) {
  const bar = useRef<HTMLDivElement>(null)
  const pill = useRef<HTMLSpanElement>(null)
  const mounted = useRef(false)

  const place = (animate: boolean) => {
    const p = pill.current
    const on = bar.current?.querySelector<HTMLElement>('[aria-selected="true"]')
    if (!p || !on) return
    if (!animate) p.style.transition = 'none'
    p.style.transform = `translateX(${on.offsetLeft}px)`
    p.style.width = `${on.offsetWidth}px`
    if (!animate) {
      void p.offsetWidth
      p.style.transition = ''
    }
  }

  useLayoutEffect(() => {
    place(mounted.current)
    mounted.current = true
  }, [value])

  useEffect(() => {
    const still = () => place(false)
    void document.fonts?.ready.then(still)
    window.addEventListener('resize', still)
    return () => window.removeEventListener('resize', still)
  }, [])

  return (
    <div ref={bar} className={cx('t-tabs', { quiet })} role="tablist" aria-label={label}>
      <span ref={pill} className="t-tabs-pill" aria-hidden="true" />
      {options.map((o) => (
        <button key={o.id} type="button" className="t-tab" role="tab" aria-selected={value === o.id ? 'true' : 'false'} onClick={() => onChange(o.id)}>
          {o.label}
        </button>
      ))}
    </div>
  )
}
