/** transitions.dev streaming text: each word resolves through a soft blur, in order. */
import { Fragment, useEffect, useRef } from 'react'

export default function Stream({ text }: { text: string }) {
  const words = text.trim().split(/\s+/)
  const box = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    let timer = 0
    const spans = [...(box.current?.querySelectorAll<HTMLElement>('.t-stream-w') ?? [])]
    spans.forEach((s) => {
      s.style.transition = 'none'
      s.classList.remove('is-in')
    })
    void box.current?.offsetWidth
    spans.forEach((s) => (s.style.transition = ''))
    const gap = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--stream-gap')) || 60
    const next = (n: number) => {
      if (n >= spans.length) return
      spans[n]!.classList.add('is-in')
      timer = window.setTimeout(() => next(n + 1), gap)
    }
    next(0)
    return () => clearTimeout(timer)
  }, [text])
  return (
    <span ref={box} className="t-stream">
      {words.map((w, i) => (
        <Fragment key={`${text}-${i}`}>
          <span className="t-stream-w">{w}</span>{' '}
        </Fragment>
      ))}
    </span>
  )
}
