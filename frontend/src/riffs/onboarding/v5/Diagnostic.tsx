/**
 * One question at a time, Plux large on the left (Flow's avatar, parked there). No right or wrong is shown mid-way:
 * mistakes cost nothing during the check and the result comes after (design skill, "Sessions have a shape").
 * Tiles answer on tap, or on A to D (1 to 4); "Don't know" is a real answer, not a skip. After the last answer the
 * feedback holds (feedbackHoldMs) with a Continue the student can press, or Enter.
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
  /** The run is over: the last answer stays picked, Plux's feedback reads, and Continue (or Enter) moves on. */
  end?: boolean
  /** v5: a "pick all that apply" question (msq): tiles toggle and Answer sends them together. */
  multi?: boolean
}

export default function Diagnostic({ view, onAnswer, onContinue }: { view: DiagView; onAnswer: (pick: string, sure: boolean, picks?: string[]) => void; onContinue: () => void }) {
  const [picked, setPicked] = useState<string | null>(null)
  const [guess, setGuess] = useState(false)
  const [typed, setTyped] = useState('')
  const [many, setMany] = useState<string[]>([])
  const first = useRef<HTMLButtonElement>(null)
  const opts = view.q.options.filter((o) => o !== DONT)

  useEffect(() => {
    setPicked(null)
    setGuess(false)
    setTyped('')
    setMany([])
    first.current?.focus({ preventScroll: true })
  }, [view.q])

  function send() {
    if (picked || !many.length) return
    const set = opts.filter((o) => many.includes(o))
    setPicked(set.join(', '))
    setTimeout(() => onAnswer(set.join(', '), !guess, set), 420)
  }

  function pick(o: string) {
    if (picked) return
    /* msq: a tile toggles; Answer (below) sends the set. Don't know still answers at once. */
    if (view.multi && o !== DONT) return setMany((m) => (m.includes(o) ? m.filter((x) => x !== o) : [...m, o]))
    setPicked(o)
    setTimeout(() => onAnswer(o, o !== DONT && !guess), 420)
  }

  /* Keys: A to D (or 1 to 4) answer (toggle, for msq, and Enter sends), Enter continues at the end. Never while typing in a field or with a modifier. */
  const keys = useRef({ pick, send, opts, end: view.end, multi: view.multi, onContinue })
  keys.current = { pick, send, opts, end: view.end, multi: view.multi, onContinue }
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
      /* msq: the letters toggle, Enter sends the set */
      if (k.multi && e.key === 'Enter') return (e.preventDefault(), k.send())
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
        <h2>{view.q.ask}</h2>
        {view.q.code && <pre className="v2-diag-code">{view.q.code}</pre>}
        {/* v5: a number question from the backend has no options; it's typed, and Enter answers */}
        {opts.length === 0 && !view.end && (
          <form className="v2-row" onSubmit={(e) => (e.preventDefault(), typed.trim() && pick(typed.trim()))}>
            <input className="pill matte" inputMode="decimal" aria-label="Your answer" value={typed} disabled={!!picked} onChange={(e) => setTyped(e.target.value)} autoFocus />
            <button type="submit" className="pill accent matte" disabled={!typed.trim() || !!picked}>Answer</button>
          </form>
        )}
        <div className="v2-diag-opts" role="group" aria-label="Answers">
          {opts.map((o, i) => (
            <button
              key={o}
              ref={i === 0 ? first : undefined}
              type="button"
              className="v2-tile"
              aria-pressed={view.multi ? many.includes(o) : undefined}
              data-picked={(view.multi ? many.includes(o) : picked === o) || undefined}
              data-dim={(picked && !(view.multi ? many.includes(o) : picked === o)) || undefined}
              style={{ '--i': i } as CSSProperties}
              onClick={() => pick(o)}
            >
              <kbd>{'ABCD'[i]}</kbd>
              <span>{o}</span>
            </button>
          ))}
        </div>
        {view.multi && !view.end && (
          <div className="v2-row">
            <button type="button" className="pill accent matte" disabled={!many.length || !!picked} onClick={send}>Answer</button>
          </div>
        )}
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
