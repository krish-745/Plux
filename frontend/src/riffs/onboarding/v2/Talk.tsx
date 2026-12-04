/**
 * The conversation's surface: a centred hero ask first (one line from Plux and a big composer with suggestions), then,
 * once the student answers, the chat slides left and the lanyard takes the right. Talk only draws; Flow runs the
 * script. Plux's own avatar is Flow's, parked in this column's header.
 */
import { PluxTag, PLUX_STEPS } from '@/base/PluxTag'
import TypeOn from './TypeOn'
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import Icon from '@/base/Icon'

export interface Msg {
  id: string
  from: 'plux' | 'me'
  text?: string
  /** An inline card Flow draws (choices, a worked list, a review). */
  card?: string
}

export interface Composer {
  placeholder: string
  suggestions?: string[]
  /** Off while Plux is talking, or while a card wants a tap instead. */
  off?: boolean
  onSend: (text: string) => void
}

export default function Talk({ mode, hero, heroNote, msgs, typing, composer, renderCard, aside, tail }: {
  mode: 'hero' | 'split'
  /** Plux's opening line, shown big while in hero mode. */
  hero: string
  /** A short note under the hero composer, such as why a name didn't take. */
  heroNote?: string | null
  msgs: Msg[]
  typing: boolean
  composer: Composer
  renderCard: (m: Msg) => ReactNode
  aside?: ReactNode
  /** Drawn after the last message: the loader. */
  tail?: ReactNode
}) {
  const [text, setText] = useState('')
  /* The hero line types first; the prompt bar and suggestions wait for it. */
  const [typed, setTyped] = useState(false)
  const field = useRef<HTMLTextAreaElement>(null)
  const list = useRef<HTMLDivElement>(null)
  const form = useRef<HTMLFormElement>(null)
  const was = useRef<DOMRect | null>(null)

  /* One composer, two homes. When the hero becomes the chat, the composer flies from the centre to the chat's foot
     (FLIP: measure where it was, where it is, play the difference). It leads; the chat column fades in around it. */
  useLayoutEffect(() => {
    const el = form.current
    if (!el) return
    const now = el.getBoundingClientRect()
    const from = was.current
    was.current = now
    if (!from || mode !== 'split' || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const dx = from.left - now.left
    const dy = from.top - now.top
    const sx = from.width / now.width
    el.animate(
      [{ transform: `translate(${dx}px, ${dy}px) scale(${sx}, 1)`, transformOrigin: 'top left' }, { transform: 'none', transformOrigin: 'top left' }],
      { duration: 760, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
    )
  }, [mode])

  useLayoutEffect(() => {
    const el = list.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  }, [msgs.length, typing])

  useEffect(() => {
    if (!composer.off) field.current?.focus({ preventScroll: true })
  }, [composer.off, mode])

  function send(v = text) {
    const t = v.trim()
    if (!t || composer.off) return
    composer.onSend(t)
    setText('')
  }

  const bar = (
    <form ref={form} className="v2-composer" data-off={composer.off || undefined} onSubmit={(e) => (e.preventDefault(), send())}>
      <label className="v2-sr" htmlFor="v2-say">Reply to Plux</label>
      <textarea
        id="v2-say"
        ref={field}
        rows={1}
        value={text}
        placeholder={composer.placeholder}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            send()
          }
        }}
      />
      <button type="submit" className="v2-send" disabled={!text.trim() || composer.off} aria-label="Send">
        <Icon name="send" size={20} />
      </button>
    </form>
  )

  return (
    <div className="v2-talk" data-mode={mode}>
      <section className="v2-hero" aria-hidden={mode !== 'hero'} data-wait={typed ? undefined : ''}>
        <h1 className="v2-hero-line"><TypeOn text={hero} delay={260} onDone={() => setTyped(true)} /></h1>
        {mode === 'hero' && bar}
        {mode === 'hero' && heroNote && <p className="v2-hero-note" role="alert">{heroNote}</p>}
        {mode === 'hero' && composer.suggestions && (
          <ul className="v2-suggest">
            {composer.suggestions.map((s, i) => (
              <li key={s} style={{ '--i': i } as CSSProperties}>
                <button type="button" onClick={() => send(s)}>
                  <Icon name="arrow" size={16} />
                  <span>{s}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="v2-chat" aria-hidden={mode !== 'split'}>
        <header className="v2-chat-head">
          {/* Plux itself flies here from the hero (Flow's .v2-plux, data-at='chat') and sits above its name tag, which
              names what Plux is doing while it writes. */}
          <PluxTag status={typing ? PLUX_STEPS[msgs.length % PLUX_STEPS.length] : null} size={32} />
        </header>
        <div className="v2-msgs" ref={list} role="log" aria-live="polite">
          {msgs.map((m) => (
            <div key={m.id} className="v2-msg" data-from={m.from}>
              {m.text && <p>{m.text}</p>}
              {m.card && renderCard(m)}
            </div>
          ))}
          {tail}
          {typing && (
            <div className="v2-msg v2-typing" data-from="plux" aria-label="Plux is writing">
              <i />
              <i />
              <i />
            </div>
          )}
        </div>
        {mode === 'split' && (
          <div className="v2-chat-foot">
            {composer.suggestions && !composer.off && (
              <div className="v2-chips">
                {composer.suggestions.map((s) => (
                  <button key={s} type="button" onClick={() => send(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
            {bar}
          </div>
        )}
      </section>

      <aside className="v2-aside" aria-label="Your pass">
        {aside}
      </aside>
    </div>
  )
}
