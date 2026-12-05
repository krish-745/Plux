/**
 * The conversation's surface: a centred hero ask first (one line from Plux and a big composer with suggestions), then,
 * once the student answers, the chat slides left and the lanyard takes the right. Talk only draws; Flow runs the
 * script. Plux's own avatar is Flow's, parked in this column's header.
 *
 * v4: the messages are the chat layer's own parts (src/base/chat): no mascot beside Plux's replies (it sits in the
 * header), lines that stream in, Plux's saves as tool calls you can open (request and result), times and feedback on
 * hover, and the design system's send key in both composers.
 *
 * v3: the chat column is the design system's chat layer (src/base/chat): assistant-ui's thread on an external store
 * fed by Flow's messages, in the cht- look. The one moving part is the dock: when Plux asks for something fixed
 * (a pick, a list, a slider), the composer morphs into that form and back once it's answered (MOTION.md timings,
 * the same resize, out-blur and row rise as ChatThread's dock). Free text stays in the composer.
 */
import { PluxTag, PLUX_STEPS } from '@/base/PluxTag'
import TypeOn from './TypeOn'
import { forwardRef, useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { AssistantRuntimeProvider, ComposerPrimitive, MessagePrimitive, ThreadPrimitive, useExternalStoreRuntime, type FeedbackAdapter, type ThreadMessageLike } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { GlassButton } from '@/base/glass'
import { EditComposer, JumpToLatest, LineBand, MORPH_MS, OUT_MS, ReplyActions, RevealedPart, SendKey, ToolCall, ToolGroup, TypingDots, UserMessage } from '@/base/chat'
import '@/base/chat/chat.css'

export interface Msg {
  id: string
  from: 'plux' | 'me'
  text?: string
  /** An inline card Flow draws (choices, a worked list, a review). */
  card?: string
  /** Something Plux did with what the student said (saved it to the pass, looked up a programme): a tool call. */
  tool?: { name: string; args: Record<string, unknown>; result?: unknown }
  /** When it was said (ms). */
  at?: number
  /** The student's answer to step n of the script: Edit on it rewinds there. */
  step?: number
}

export interface Composer {
  placeholder: string
  suggestions?: string[]
  /** Off while Plux is talking, or while a card wants a tap instead. */
  off?: boolean
  onSend: (text: string) => void
}

export default function Talk({ mode, hero, heroNote, msgs, typing, composer, renderCard, aside, tail, onEdit }: {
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
  /** Edit on an answer: rewinds the script to it with the new words. Absent while a check or the loader runs. */
  onEdit?: (id: string, text: string) => void
}) {
  const [text, setText] = useState('')
  /* The hero line types first; the prompt bar and suggestions wait for it. */
  const [typed, setTyped] = useState(false)
  const field = useRef<HTMLTextAreaElement>(null)
  const dock = useRef<HTMLDivElement>(null)
  const form = useRef<HTMLFormElement>(null)
  const was = useRef<DOMRect | null>(null)

  /* One composer, two homes. When the hero becomes the chat, the composer flies from the centre to the chat's foot
     (FLIP: measure where it was, where it is, play the difference). It leads; the chat column fades in around it. */
  useLayoutEffect(() => {
    if (mode === 'hero') {
      was.current = form.current?.getBoundingClientRect() ?? null
      return
    }
    const el = dock.current
    if (!el) return
    const now = el.getBoundingClientRect()
    const from = was.current
    if (!from || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const dx = from.left - now.left
    const dy = from.top - now.top
    const sx = from.width / now.width
    el.animate(
      [{ transform: `translate(${dx}px, ${dy}px) scale(${sx}, 1)`, transformOrigin: 'top left' }, { transform: 'none', transformOrigin: 'top left' }],
      { duration: 760, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
    )
  }, [mode])

  /* The open card, if Plux is waiting on one: it lives in the dock, not the thread. */
  const card = [...msgs].reverse().find((m) => m.card) ?? null
  const said = msgs.filter((m) => m.text || m.tool)
  const [rated, setRated] = useState<Record<string, 'positive' | 'negative'>>({})
  const feedback = useRef<FeedbackAdapter>({ submit: () => {} })
  feedback.current.submit = ({ message, type }) => setRated((r) => ({ ...r, [message.id]: type }))
  const runtime = useExternalStoreRuntime<Msg>({
    messages: said,
    isRunning: typing,
    convertMessage: (m) => toThread(m, rated[m.id]),
    adapters: { feedback: feedback.current },
    onNew: async (m) => {
      const t = m.content.map((c) => (c.type === 'text' ? c.text : '')).join('').trim()
      if (t && !composer.off) composer.onSend(t)
    },
    onEdit: onEdit
      ? async (m) => {
          const t = m.content.map((c) => (c.type === 'text' ? c.text : '')).join('').trim()
          const at = m.parentId ? said.findIndex((x) => x.id === m.parentId) + 1 : 0
          const target = said.slice(at).find((x) => x.from === 'me')
          if (t && target) onEdit(target.id, t)
        }
      : undefined
  })

  useEffect(() => {
    if (composer.off) return
    ;(mode === 'hero' ? field.current : dock.current?.querySelector<HTMLTextAreaElement>('textarea'))?.focus({ preventScroll: true })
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
      <GlassButton type="submit" material="tinted" className="cht-key cht-key-round v4-hero-key" disabled={!text.trim() || composer.off} aria-label="Send" icon={<Icon name="send" size={20} />} />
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
        {mode === 'split' && (
          <AssistantRuntimeProvider runtime={runtime}>
            <ThreadPrimitive.Root className="cht v3-thread">
              <ThreadPrimitive.Viewport className="cht-log" aria-label="Conversation with Plux">
                <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage, UserEditComposer: EditComposer }} />
                {tail}
                <TypingDots show={typing} />
                <LineBand />
                <JumpToLatest />
              </ThreadPrimitive.Viewport>
              <div className="cht-foot-area">
                {!card && composer.suggestions && !composer.off && (
                  <div className="cht-suggest">
                    {composer.suggestions.map((s) => (
                      <button key={s} type="button" className="pill small ghosted cht-suggestion" onClick={() => send(s)}>{s}</button>
                    ))}
                  </div>
                )}
                <Dock ref={dock} card={card} renderCard={renderCard} composer={composer} />
              </div>
            </ThreadPrimitive.Root>
          </AssistantRuntimeProvider>
        )}
      </section>

      <aside className="v2-aside" aria-label="Your pass">
        {aside}
      </aside>
    </div>
  )
}

const toThread = (m: Msg, rated?: 'positive' | 'negative'): ThreadMessageLike => ({
  id: m.id,
  role: m.from === 'me' ? 'user' : 'assistant',
  createdAt: m.at ? new Date(m.at) : undefined,
  ...(rated ? { metadata: { submittedFeedback: { type: rated } } } : {}),
  content: m.tool
    ? [{ type: 'tool-call', toolCallId: `${m.id}-t`, toolName: m.tool.name, args: m.tool.args as never, argsText: JSON.stringify(m.tool.args), result: m.tool.result }]
    : [{ type: 'text', text: m.text ?? '' }]
})

/** Plux's side, from the chat layer's parts: its words streaming in, a tool call that opens to what it saved, the action bar. No face. */
function AssistantMessage() {
  return (
    <MessagePrimitive.Root className="cht-msg cht-a">
      <div className="cht-a-body">
        <MessagePrimitive.Parts components={{ Text: RevealedPart, tools: { Fallback: ToolCall }, ToolGroup }} />
        <ReplyActions />
      </div>
    </MessagePrimitive.Root>
  )
}

const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * One matte surface that is the composer, or the card Plux is waiting on. On a swap the surface resizes (MORPH_MS,
 * ease-settle) while the old body blurs out where it stood (OUT_MS) and the new one's rows rise in. The leaving card
 * is drawn from the last frame it showed, since Flow forgets an answered card at once.
 */
const Dock = forwardRef<HTMLDivElement, { card: Msg | null; renderCard: (m: Msg) => ReactNode; composer: Composer }>(function Dock({ card, renderCard, composer }, ref) {
  const key = card ? card.id : 'compose'
  const surface = useRef<HTMLDivElement | null>(null)
  const last = useRef<{ key: string; h: number } | null>(null)
  const body = card ? renderCard(card) : null
  const shown = useRef<{ key: string; body: ReactNode }>({ key, body })
  const [leaving, setLeaving] = useState<{ key: string; body: ReactNode } | null>(null)
  if (shown.current.key !== key) {
    setLeaving(shown.current)
    shown.current = { key, body }
  } else shown.current.body = body
  useEffect(() => {
    if (!leaving) return
    const t = window.setTimeout(() => setLeaving(null), OUT_MS + 40)
    return () => window.clearTimeout(t)
  }, [leaving])

  useLayoutEffect(() => {
    const el = surface.current
    if (!el) return
    const live = el.querySelector<HTMLElement>('.cht-layer:not(.leaving)')
    const h = live ? live.offsetHeight : el.offsetHeight
    const was = last.current
    last.current = { key, h }
    if (!was || was.key === key || reduce()) return
    if (Math.abs(was.h - h) > 1) el.animate([{ height: `${was.h}px` }, { height: `${h}px` }], { duration: MORPH_MS, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
  }, [key])

  const setRef = useCallback(
    (el: HTMLDivElement | null) => {
      surface.current = el
      if (typeof ref === 'function') ref(el)
      else if (ref) ref.current = el
    },
    [ref]
  )

  const compose = (
      <ComposerPrimitive.Root className="cht-compose">
        <label className="v2-sr" htmlFor="v3-say">{composer.placeholder}</label>
        <ComposerPrimitive.Input id="v3-say" className="cht-input-text" placeholder={composer.placeholder} rows={1} disabled={composer.off} submitOnEnter />
        <div className="cht-bar">
          <span className="cht-bar-note">{composer.off ? 'Plux is writing' : 'Enter to send'}</span>
          <SendKey disabled={composer.off} stop={false} />
        </div>
      </ComposerPrimitive.Root>
  )
  const draw = (b: ReactNode, k: string) =>
    k === 'compose' ? (
      compose
    ) : (
      <>
        <div className="cht-ask-wrap v3-card" role="group" aria-label="Plux asks">{b}</div>
        {/* Some asks also take a typed answer: the composer stays under the card. */}
        {!composer.off && k === shown.current.key && compose}
      </>
    )

  return (
    <div ref={setRef} className={['cht-dock', card && 'asking'].filter(Boolean).join(' ')} data-kind={card ? 'card' : 'compose'}>
      {leaving && (
        <div key={leaving.key} className="cht-layer leaving" inert aria-hidden="true">
          {draw(leaving.body, leaving.key)}
        </div>
      )}
      <div key={key} className="cht-layer">
        {draw(body, key)}
      </div>
    </div>
  )
})
