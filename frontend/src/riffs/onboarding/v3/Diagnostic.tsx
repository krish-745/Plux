/**
 * One question at a time, Plux large on the left (Flow's avatar, parked there). No right or wrong is shown mid-way:
 * mistakes cost nothing during the check and the result comes after (design skill, "Sessions have a shape").
 * Tiles answer on tap; "Don't know" is a real answer, not a skip.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { DONT, type Q } from '@/mvp/onboard'
import PluxThought from '@/base/PluxThought'

export interface DiagView {
  q: Q
  /** "Recursion · 2 of 3", or "Warm-up · 4" in rapid fire. */
  where: string
  /** What Plux is thinking, in the bubble off its upper right, for this part of the check. */
  say: string
}

export default function Diagnostic({ view, onAnswer }: { view: DiagView; onAnswer: (pick: string, sure: boolean) => void }) {
  const [picked, setPicked] = useState<string | null>(null)
  const [guess, setGuess] = useState(false)
  const first = useRef<HTMLButtonElement>(null)
  const opts = view.q.options.filter((o) => o !== DONT)

  useEffect(() => {
    setPicked(null)
    setGuess(false)
    first.current?.focus({ preventScroll: true })
  }, [view.q])

  function pick(o: string) {
    if (picked) return
    setPicked(o)
    setTimeout(() => onAnswer(o, o !== DONT && !guess), 420)
  }

  return (
    <div className="v2-diag">
      <PluxThought text={view.say} className="v2-diag-think" />
      <section className="v2-diag-q" key={view.q.ask} aria-live="polite">
        <span className="v2-diag-where">{view.where}</span>
        <h2>{view.q.ask}</h2>
        {view.q.code && <pre className="v2-diag-code">{view.q.code}</pre>}
        <div className="v2-diag-opts" role="group" aria-label="Answers">
          {opts.map((o, i) => (
            <button
              key={o}
              ref={i === 0 ? first : undefined}
              type="button"
              className="v2-tile"
              data-picked={picked === o || undefined}
              data-dim={(picked && picked !== o) || undefined}
              style={{ '--i': i } as CSSProperties}
              onClick={() => pick(o)}
            >
              <kbd>{'ABCD'[i]}</kbd>
              <span>{o}</span>
            </button>
          ))}
        </div>
        <div className="v2-diag-foot">
          <button type="button" className="pill ghosted matte v2-guess" aria-pressed={guess} disabled={!!picked} onClick={() => setGuess((g) => !g)}>
            <span className="tick" data-on={guess || undefined} aria-hidden="true">
              <svg viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" /></svg>
            </span>
            Just a guess
          </button>
          <button type="button" className="pill ghosted matte" data-picked={picked === DONT || undefined} disabled={!!picked} onClick={() => pick(DONT)}>
            {DONT}
          </button>
        </div>
      </section>
    </div>
  )
}
