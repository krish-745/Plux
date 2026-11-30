/**
 * One question and its answers, for the opener and rapid fire. A tap marks the tile and moves on after a beat, so the
 * student sees their pick land; keys 1 to 4 answer too. No right or wrong shows here: feedback comes at the end.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import { DONT, type Q } from './bank'

const BEAT = 200 // ms the picked tile holds before the next question

export default function Options({ q, onPick, look, lead }: { q: Q; onPick: (pick: string) => void; look?: (el: Element) => void; lead?: string }) {
  const [picked, setPicked] = useState('')
  const timer = useRef(0)
  const pickRef = useRef<(o: string, el?: Element | null) => void>(() => {})
  pickRef.current = (o, el) => {
    if (picked) return
    setPicked(o)
    if (el && look) look(el)
    timer.current = window.setTimeout(() => onPick(o), matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : BEAT)
  }
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const n = Number(e.key)
      if (!n || n > q.options.length) return
      e.preventDefault()
      pickRef.current(q.options[n - 1]!, document.querySelector(`[data-opt="${n}"]`))
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      clearTimeout(timer.current)
    }
  }, [q])
  const real = q.options.filter((o) => o !== DONT)
  const long = real.join('').length > 34
  return (
    <div className="tj-q">
      {lead && <p className="tj-lead">{lead}</p>}
      <h2 className="tj-ask">{q.ask}</h2>
      {q.code && (
        <pre className="tj-code">
          <code>{q.code}</code>
        </pre>
      )}
      <div className={cx('tj-opts', { long })} role="group" aria-label="Answers">
        {real.map((o, i) => (
          <button key={o} type="button" data-opt={i + 1} className={cx('pick short tj-opt', { on: picked === o })} style={{ '--i': i } as CSSProperties} disabled={!!picked && picked !== o} onClick={(e) => pickRef.current(o, e.currentTarget)}>
            <kbd aria-hidden="true">{i + 1}</kbd>
            <b>{o}</b>
          </button>
        ))}
      </div>
      <button type="button" data-opt={q.options.indexOf(DONT) + 1} className={cx('tj-dont', { on: picked === DONT })} disabled={!!picked && picked !== DONT} onClick={(e) => pickRef.current(DONT, e.currentTarget)}>
        {DONT}
        <kbd aria-hidden="true">{q.options.indexOf(DONT) + 1}</kbd>
      </button>
    </div>
  )
}
