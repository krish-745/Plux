/** A segmented control with the transitions.dev sliding pill. */
import { useEffect, useLayoutEffect, useRef } from 'react'
import { cx } from './cx'
import { GlassTabs } from './glass/glass-tabs'
import { useMvp } from '@/mvp/edition'

type TabsProps = { options: { id: string; label: string }[]; value: string; onChange: (id: string) => void; label: string; quiet?: boolean }

/** /mvp: the glass segmented control, like every other pick-one in the app. / keeps its sliding pill. */
export default function Tabs(props: TabsProps) {
  if (useMvp())
    return (
      <GlassTabs className={cx('t-tabs-glass', { quiet: props.quiet })} aria-label={props.label} size="sm" options={props.options.map((o) => ({ value: o.id, label: o.label }))} value={props.value} onValueChange={props.onChange} />
    )
  return <PillTabs {...props} />
}

function PillTabs({ options, value, onChange, label, quiet }: TabsProps) {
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
