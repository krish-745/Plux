/** transitions.dev text swap: the old text leaves up, the new text arrives from below. */
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { GlassStyles, GlassSwap } from './glass/glass-layer'
import { useMvp } from '@/mvp/edition'

export default function SwapText({ text }: { text: string }) {
  // /mvp: a label re-forms letter by letter out of a blur, as in every glass button. / keeps the slide.
  if (useMvp())
    return (
      <span className="t-text-swap">
        <GlassStyles />
        <GlassSwap>{text}</GlassSwap>
      </span>
    )
  return <SlideText text={text} />
}

function SlideText({ text }: { text: string }) {
  const [shown, setShown] = useState(text)
  const el = useRef<HTMLSpanElement>(null)
  const timer = useRef(0)
  const entering = useRef(false)
  const current = useRef(text)
  current.current = shown

  useEffect(() => {
    if (text === shown && !timer.current) return
    const e = el.current
    if (!e) {
      setShown(text)
      return
    }
    clearTimeout(timer.current)
    e.classList.add('is-exit')
    const dur = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--text-swap-dur')) || 150
    timer.current = window.setTimeout(() => {
      timer.current = 0
      e.classList.remove('is-exit')
      // Back to the text already shown (A, B, A inside one swap): React skips the render, so the
      // layout effect below never runs. Bring the same words back in place instead of from below.
      if (text === current.current) return
      e.classList.add('is-enter-start')
      entering.current = true
      setShown(text)
    }, dur)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text])

  // After the new text is in the DOM: drop the start class so it slides in.
  useLayoutEffect(() => {
    const e = el.current
    if (!e || !entering.current) return
    entering.current = false
    void e.offsetWidth
    e.classList.remove('is-enter-start')
  }, [shown])

  useEffect(() => () => clearTimeout(timer.current), [])
  return (
    <span ref={el} className="t-text-swap">
      {shown}
    </span>
  )
}
