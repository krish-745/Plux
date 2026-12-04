'use client'
/*
 * The chat's runtime: assistant-ui's external store, fed by a Script. The messages live here, in React state; Plux's
 * turns are played beat by beat from the script (a pause shows the typing dots, then the line or the card lands).
 * Nothing is fetched and no model is called: the frontend never calls one. Files are read in the browser by
 * assistant-ui's own FileReader adapters and stay on the device.
 *
 *   <ChatProvider script={demoScript}>
 *     <ChatThread />            // Chat.tsx: the conversation and the composer that becomes a form
 *   </ChatProvider>
 *
 * useChat() gives the rest of the layer what assistant-ui doesn't model: the open form, its answer, the typing dots.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  CompositeAttachmentAdapter,
  SimpleImageAttachmentAdapter,
  SimpleTextAttachmentAdapter,
  createMessageQueue,
  useExternalStoreRuntime,
  type AddToolResultOptions,
  type FeedbackAdapter,
  type AppendMessage,
  type ThreadMessageLike
} from '@assistant-ui/react'
import { pendingAsk } from './script'
import type { Answer, AskSpec, Beat, ChatFile, ChatMsg, Feedback, Input, Part, Script, ToolPart } from './types'
import { TOOL_CARD_NAMES } from './tool-names'
import { STREAM_CADENCE } from './wait'

let seq = 0

/** Cards that wait for the student before the conversation can go on. */
const WAITS = new Set(['ask', 'calls', 'summary'])
/** The last message has a card still waiting for its answer. */
export const waiting = (msgs: readonly ChatMsg[]) => !!msgs.at(-1)?.parts.some((p) => p.type === 'tool' && WAITS.has(p.name) && p.result === undefined)
const newId = (p: string) => `${p}${++seq}`

/** A streamed line: one word every STREAM_MS (scaled by pace), an even cadence ahead of the eye (wait.ts). Words, never characters. */
export const STREAM_MS = STREAM_CADENCE
export const STREAM_WORDS = 1

/** A line split into the chunks it streams in: every chunk is `STREAM_WORDS` words with the space after them. */
export function streamChunks(text: string, per = STREAM_WORDS): string[] {
  const tokens = text.match(/\S+\s*/g) ?? []
  const out: string[] = []
  for (let i = 0; i < tokens.length; i += per) out.push(tokens.slice(i, i + per).join(''))
  return out
}

/** How long Plux "types" before a beat lands (ms): a short line reads as quick, a long one as a beat longer. */
export function typingFor(beat: Beat, pace = 1) {
  if ('wait' in beat) return beat.wait * pace
  if ('say' in beat) return Math.round((360 + Math.min(beat.say.length * 7, 520)) * pace)
  return Math.round(280 * pace)
}

/** A tool beat that isn't one of our cards: a plain tool call, run for its `ms`, then landed with its result. */
export const isPlainTool = (b: Beat): boolean => 'tool' in b && (!TOOL_CARD_NAMES.has(b.tool) || 'result' in b)

/** Our message, in the shape assistant-ui renders. Tool cards carry their args and, once answered, their result. */
export function toThreadMessage(m: ChatMsg): ThreadMessageLike {
  return {
    id: m.id,
    role: m.role,
    createdAt: m.at ? new Date(m.at) : undefined,
    ...(m.role === 'assistant'
      ? {
          metadata: {
            ...(m.feedback ? { submittedFeedback: { type: m.feedback.type } } : {}),
            custom: { sources: m.parts.flatMap((p) => (p.type === 'text' ? (p.sources ?? []) : [])) }
          }
        }
      : {}),
    content: m.parts.map((p) =>
      p.type === 'text' ? { type: 'text' as const, text: p.text } : { type: 'tool-call' as const, toolCallId: p.id, toolName: p.name, args: p.args as never, argsText: JSON.stringify(p.args), result: p.result }
    ),
    attachments: m.files?.map((f) => ({
      id: f.id,
      type: f.type,
      name: f.name,
      contentType: f.contentType,
      status: { type: 'complete' as const },
      content: f.type === 'image' && f.src ? [{ type: 'image' as const, image: f.src }] : [{ type: 'text' as const, text: f.text ?? '' }]
    }))
  }
}

/** What the student sent, back in our shape: the words, and the files assistant-ui read for us. */
export function fromAppend(m: AppendMessage): { text: string; files: ChatFile[] } {
  const text = m.content.map((p) => (p.type === 'text' ? p.text : '')).join('')
  const files = (m.attachments ?? []).map((a): ChatFile => {
    const img = a.content?.find((c) => c.type === 'image') as { image?: string } | undefined
    const txt = a.content?.find((c) => c.type === 'text') as { text?: string } | undefined
    return { id: a.id, name: a.name, type: a.type === 'image' ? 'image' : a.type === 'document' ? 'document' : 'file', contentType: a.contentType, src: img?.image, text: txt?.text }
  })
  return { text, files }
}

/** What the student did that led to the message at `index`: the line they typed, or the card they answered. */
export function inputBefore(msgs: readonly ChatMsg[], index: number): Input | null {
  const prev = msgs[index - 1]
  if (!prev) return null
  if (prev.role === 'user') return { kind: 'text', text: prev.parts.map((p) => (p.type === 'text' ? p.text : '')).join(''), files: prev.files }
  for (let i = prev.parts.length - 1; i >= 0; i--) {
    const p = prev.parts[i]
    if (p?.type === 'tool' && p.result !== undefined && TOOL_CARD_NAMES.has(p.name)) return { kind: 'answer', tool: p.name, id: String(p.args.id ?? p.id), value: p.result }
  }
  return null
}

export type ChatController = {
  msgs: readonly ChatMsg[]
  /** Plux is mid-turn. */
  running: boolean
  /** The dots: Plux is about to say something. */
  typing: boolean
  /** The form the composer has become, if any. */
  ask: AskSpec | null
  /** Answer the open form (or `{ skipped: true }`). */
  answer: (value: Answer) => void
  /** Answer any card by its part id (the summary card's Build). */
  resolve: (partId: string, value: unknown) => void
  /** Plux says something without being asked (the Studio's form buttons). */
  play: (beats: Beat[]) => Promise<void>
  /** Back to Plux's opening line. */
  restart: () => void
  /** The provider's pace: cards scale their own timing by it (0: everything at once). */
  pace: number
  /** The id of the message Plux is streaming into, while it streams. */
  streaming: string | null
  /** Add what the student said about a reply to its feedback (the feedback dialog). */
  rate: (messageId: string, feedback: Feedback) => void
}

const Ctx = createContext<ChatController | null>(null)

/** The controller, or null outside a ChatProvider (a screen that feeds assistant-ui its own store, like the onboarding). */
export function useChatMaybe(): ChatController | null {
  return useContext(Ctx)
}

export function useChat(): ChatController {
  const c = useContext(Ctx)
  if (!c) throw new Error('useChat() needs a <ChatProvider> above it')
  return c
}

const opening = (script: Script): ChatMsg[] => {
  const parts: Part[] = []
  for (const b of script.open) {
    if ('say' in b) parts.push({ type: 'text', text: b.say, sources: b.sources })
    else if ('tool' in b) parts.push({ type: 'tool', id: newId('t'), name: b.tool, args: b.args, result: 'result' in b ? b.result : undefined })
  }
  return parts.length ? [{ id: newId('m'), role: 'assistant', parts, at: Date.now() }] : []
}

const attachments = new CompositeAttachmentAdapter([new SimpleImageAttachmentAdapter(), new SimpleTextAttachmentAdapter()])

/**
 * `pace` scales every pause (1 is the measured feel; 0 lands each beat at once, for tests and reduced motion).
 */
export function ChatProvider({ script, pace = 1, children }: { script: Script; pace?: number; children: ReactNode }) {
  const [msgs, setMsgs] = useState<ChatMsg[]>(() => opening(script))
  const live = useRef(msgs)
  const [running, setRunning] = useState(false)
  const [typing, setTyping] = useState(false)
  const turn = useRef(0)

  const commit = useCallback((next: ChatMsg[]) => {
    live.current = next
    setMsgs(next)
  }, [])

  useEffect(() => () => void turn.current++, [])

  const [streaming, setStreaming] = useState<string | null>(null)
  /* assistant-ui's own message queue: what the student sends while Plux is mid-turn waits in the composer (each one
     shown, removable) and goes in, in order, when the turn ends. */
  const queueRef = useRef<ReturnType<typeof createMessageQueue> | null>(null)
  const onSend = useRef<(m: AppendMessage) => void>(() => {})
  if (!queueRef.current) queueRef.current = createMessageQueue({ run: (m) => onSend.current(m) })
  const queue = queueRef.current

  const play = useCallback(
    async (beats: Beat[]) => {
      const mine = ++turn.current
      const id = newId('m')
      let made = false
      setRunning(true)
      queue.notifyBusy()
      const sleep = (ms: number) => new Promise<void>((r) => (ms > 0 ? window.setTimeout(r, ms) : r()))
      const put = (part: Part) => {
        const cur = live.current
        commit(made ? cur.map((m) => (m.id === id ? { ...m, parts: [...m.parts, part] } : m)) : [...cur, { id, role: 'assistant', parts: [part], at: Date.now() }])
        made = true
      }
      const patch = (fn: (p: Part) => Part) => commit(live.current.map((m) => (m.id === id ? { ...m, parts: m.parts.map((p, i) => (i === m.parts.length - 1 ? fn(p) : p)) } : m)))
      const done = () => {
        setTyping(false)
        setStreaming(null)
        setRunning(false)
        /* A card still waiting on the student (a form, the work group, the summary) holds the queue: what's queued
           goes in once that card is answered and Plux's reply to it has played, not over it. */
        if (!waiting(live.current)) queue.notifyIdle()
      }
      for (const b of beats) {
        const isWait = 'wait' in b
        if (!isWait) setTyping(true)
        await sleep(typingFor(b, pace))
        if (mine !== turn.current) return
        if (isWait) continue
        setTyping(false)
        if ('say' in b) {
          /* The line streams in: the part grows a few words at a time, each new word fading in (SaidPart). */
          const chunks = pace > 0 ? streamChunks(b.say) : [b.say]
          put({ type: 'text', text: chunks[0] ?? '', sources: b.sources })
          setStreaming(id)
          for (const c of chunks.slice(1)) {
            await sleep(STREAM_MS * pace)
            if (mine !== turn.current) return
            patch((p) => (p.type === 'text' ? { ...p, text: p.text + c } : p))
          }
          setStreaming(null)
        } else if ('tool' in b && isPlainTool(b)) {
          /* A plain tool call: it shows as running for its ms, then its result lands. */
          const tid = newId('t')
          put({ type: 'tool', id: tid, name: b.tool, args: b.args })
          await sleep((b.ms ?? 700) * pace)
          if (mine !== turn.current) return
          patch((p) => (p.type === 'tool' && p.id === tid ? { ...p, result: b.result ?? { ok: true } } : p))
        } else if ('tool' in b) {
          put({ type: 'tool', id: newId('t'), name: b.tool, args: b.args })
        }
      }
      done()
    },
    [commit, pace, queue]
  )

  const reply = useCallback((input: Input) => play(script.reply(input, live.current)), [play, script])

  const resolve = useCallback(
    (partId: string, value: unknown) => {
      let hit: ToolPart | null = null
      const next = live.current.map((m) => ({
        ...m,
        parts: m.parts.map((p) => (p.type === 'tool' && p.id === partId && p.result === undefined ? (hit = { ...p, result: value }) : p))
      }))
      if (!hit) return
      commit(next)
      const h = hit as ToolPart
      void reply({ kind: 'answer', tool: h.name, id: String(h.args.id ?? h.id), value })
    },
    [commit, reply]
  )

  const open = pendingAsk(msgs)
  const answer = useCallback((value: Answer) => {
    const p = pendingAsk(live.current)
    if (p) resolve(p.part.id, value)
  }, [resolve])

  const restart = useCallback(() => {
    turn.current++
    queue.clear()
    setRunning(false)
    setTyping(false)
    setStreaming(null)
    queue.notifyIdle()
    commit(opening(script))
  }, [commit, script, queue])

  const send = useCallback(
    async (m: AppendMessage) => {
      queue.notifyBusy()
      const { text, files } = fromAppend(m)
      commit([...live.current, { id: newId('m'), role: 'user', parts: [{ type: 'text', text }], files: files.length ? files : undefined, at: Date.now() }])
      await reply({ kind: 'text', text, files })
    },
    [commit, reply, queue]
  )
  onSend.current = (m) => void send(m)

  const rate = useCallback((messageId: string, f: Feedback) => commit(live.current.map((m) => (m.id === messageId ? { ...m, feedback: { ...m.feedback, ...f } } : m))), [commit])
  const feedback = useMemo<FeedbackAdapter>(() => ({ submit: ({ message, type }) => rate(message.id, { type }) }), [rate])

  const runtime = useExternalStoreRuntime<ChatMsg>({
    messages: msgs,
    isRunning: running,
    convertMessage: toThreadMessage,
    suggestions: script.suggestions?.(msgs) ?? [],
    adapters: { attachments, feedback },
    queue: queue.adapter,
    onNew: send,
    onEdit: async (m) => {
      const { text, files } = fromAppend(m)
      const at = m.parentId ? live.current.findIndex((x) => x.id === m.parentId) + 1 : 0
      commit([...live.current.slice(0, at), { id: newId('m'), role: 'user', parts: [{ type: 'text', text }], files: files.length ? files : undefined, at: Date.now() }])
      await reply({ kind: 'text', text, files })
    },
    onReload: async (parentId) => {
      const at = parentId ? live.current.findIndex((x) => x.id === parentId) + 1 : 0
      const input = inputBefore(live.current, at)
      commit(live.current.slice(0, at))
      if (input) await reply(input)
    },
    onCancel: async () => {
      queue.notifyCancelled()
      turn.current++
      setRunning(false)
      setTyping(false)
      setStreaming(null)
      queue.notifyIdle()
    },
    onAddToolResult: (o: AddToolResultOptions) => resolve(o.toolCallId, o.result)
  })

  const ctl = useMemo<ChatController>(() => ({ msgs, running, typing, ask: open && !running ? open.spec : null, answer, resolve, play, restart, pace, streaming, rate }), [msgs, running, typing, open, answer, resolve, play, restart, pace, streaming, rate])

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Ctx.Provider value={ctl}>{children}</Ctx.Provider>
    </AssistantRuntimeProvider>
  )
}
