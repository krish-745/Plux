/**
 * One question at a time, Plux large on the left (Flow's avatar, parked there). No right or wrong is shown mid-way:
 * mistakes cost nothing during the check and the result comes after (design skill, "Sessions have a shape").
 * Tiles answer on tap, or on A to D (1 to 4); "Don't know" is a real answer, not a skip. After the last answer the
 * feedback holds (feedbackHoldMs) with a Continue the student can press, or Enter.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { DONT, type Q } from '@/mvp/onboard'
import PluxThought from '@/base/PluxThought'
import MathText from '@/base/MathText'
import { packPicks } from './api'
import type { ItemFormat } from './script'

export interface DiagView {
  q: Q & { format?: ItemFormat }
  /** "Recursion · 2 of 3", or "Warm-up · 4" in rapid fire. */
  where: string
  /** What Plux is thinking, in the bubble off its upper right, for this part of the check. */
  say: string
  /** The run is over: the last answer stays picked, Plux's feedback reads, and Continue (or Enter) moves on. */
  end?: boolean
}

export default function Diagnostic({ view, onAnswer, onContinue }: { view: DiagView; onAnswer: (pick: string, sure: boolean) => void; onContinue: () => void }) {
  const [picked, setPicked] = useState<string | null>(null)
  const [guess, setGuess] = useState(false)
  const [multi, setMulti] = useState<string[]>([])
  const [typed, setTyped] = useState('')
  const first = useRef<HTMLButtonElement>(null)
  const field = useRef<HTMLInputElement>(null)
  const opts = view.q.options.filter((o) => o !== DONT)
  const format = view.q.format ?? 'mcq'

  useEffect(() => {
    setPicked(null)
    setGuess(false)
    setMulti([])
    setTyped('')
    ;(format === 'numeric' ? field.current : first.current)?.focus({ preventScroll: true })
  }, [view.q, format])

  function pick(o: string) {
    if (picked) return
    if (format === 'msq' && o !== DONT) return setMulti((m) => (m.includes(o) ? m.filter((x) => x !== o) : [...m, o]))
    if (format === 'numeric' && o !== DONT) return
    setPicked(o)
    setTimeout(() => onAnswer(o, o !== DONT && !guess), 420)
  }
  /** numeric and msq send on Submit: the typed text, or the chosen options in the order shown. */
  function submit() {
    if (picked) return
    const value = format === 'numeric' ? typed.trim() : packPicks(opts.filter((o) => multi.includes(o)))
    if (format === 'numeric' ? !value : !multi.length) return
    setPicked(value)
    setTimeout(() => onAnswer(value, !guess), 420)
  }
  const ready = format === 'numeric' ? Boolean(typed.trim()) : multi.length > 0

  /* Keys: A to D (or 1 to 4) answer, Enter continues at the end. Never while typing in a field or with a modifier. */
  const keys = useRef({ pick, opts, end: view.end, onContinue })
  keys.current = { pick, opts, end: view.end, onContinue }
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return
      const el = e.target as HTMLElement | null
      if (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))) return
      const k = keys.current
      if (k.end) {
        if (e.key === 'Enter') (e.preventDefault(), k.onContinue())
        return
      }
      const n = 'abcd'.indexOf(e.key.toLowerCase()) >= 0 ? 'abcd'.indexOf(e.key.toLowerCase()) : '1234'.indexOf(e.key)
      const o = n >= 0 ? k.opts[n] : undefined
      if (o) (e.preventDefault(), k.pick(o))
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [])

  return (
    <div className="v2-diag">
      <PluxThought text={view.say} className="v2-diag-think" />
      <section className="v2-diag-q" key={view.q.ask} aria-live="polite">
        <span className="v2-diag-where">{view.where}</span>
        <h2><MathText text={view.q.ask} /></h2>
        {view.q.code && <pre className="v2-diag-code"><MathText text={view.q.code} /></pre>}
        {format === 'numeric' ? (
          <form className="v2-diag-num" onSubmit={(e) => (e.preventDefault(), submit())}>
            <input
              ref={field}
              className="v2-diag-input"
              type="text"
              inputMode="decimal"
              autoComplete="off"
              aria-label="Your answer"
              placeholder="Type your answer"
              value={typed}
              disabled={!!picked}
              onChange={(e) => setTyped(e.target.value)}
            />
            <button type="submit" className="pill matte accent" disabled={!ready || !!picked}>Submit</button>
          </form>
        ) : (<>
        {format === 'msq' && <span className="v2-diag-hint">Pick all that apply</span>}
        <div className="v2-diag-opts" role="group" aria-label="Answers">
          {opts.map((o, i) => (
            <button
              key={o}
              ref={i === 0 ? first : undefined}
              type="button"
              className="v2-tile"
              aria-pressed={format === 'msq' ? multi.includes(o) : undefined}
              data-picked={(format === 'msq' ? multi.includes(o) : picked === o) || undefined}
              data-dim={(format !== 'msq' && picked && picked !== o) || undefined}
              style={{ '--i': i } as CSSProperties}
              onClick={() => pick(o)}
            >
              <kbd>{'ABCD'[i]}</kbd>
              <span><MathText text={o} /></span>
            </button>
          ))}
        </div>
        {format === 'msq' && <button type="button" className="pill matte accent v2-diag-submit" disabled={!ready || !!picked} onClick={submit}>Submit</button>}
        </>)}
        <div className="v2-diag-foot">
          {view.end ? (
            <button type="button" className="pill matte accent v2-diag-go" onClick={onContinue} autoFocus>
              Continue<kbd className="ui-kbd">Enter</kbd>
            </button>
          ) : (<>
          <button type="button" className="pill ghosted matte v2-guess" aria-pressed={guess} disabled={!!picked} onClick={() => setGuess((g) => !g)}>
            <span className="tick" data-on={guess || undefined} aria-hidden="true">
              <svg viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" /></svg>
            </span>
            Just a guess
          </button>
          <button type="button" className="pill ghosted matte" data-picked={picked === DONT || undefined} disabled={!!picked} onClick={() => pick(DONT)}>
            {DONT}
          </button>
          </>)}
        </div>
      </section>
    </div>
  )
}
