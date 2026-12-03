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
  useExternalStoreRuntime,
  type AddToolResultOptions,
  type AppendMessage,
  type ThreadMessageLike
} from '@assistant-ui/react'
import { pendingAsk } from './script'
import type { Answer, AskSpec, Beat, ChatFile, ChatMsg, Input, Part, Script, ToolName, ToolPart } from './types'

let seq = 0
const newId = (p: string) => `${p}${++seq}`

/** How long Plux "types" before a beat lands (ms): a short line reads as quick, a long one as a beat longer. */
export function typingFor(beat: Beat, pace = 1) {
  if ('wait' in beat) return beat.wait * pace
  if ('say' in beat) return Math.round((360 + Math.min(beat.say.length * 7, 520)) * pace)
  return Math.round(280 * pace)
}

/** Our message, in the shape assistant-ui renders. Tool cards carry their args and, once answered, their result. */
export function toThreadMessage(m: ChatMsg): ThreadMessageLike {
  return {
    id: m.id,
    role: m.role,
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
    if (p?.type === 'tool' && p.result !== undefined) return { kind: 'answer', tool: p.name, id: String(p.args.id ?? p.id), value: p.result }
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
}

const Ctx = createContext<ChatController | null>(null)

export function useChat(): ChatController {
  const c = useContext(Ctx)
  if (!c) throw new Error('useChat() needs a <ChatProvider> above it')
  return c
}

const opening = (script: Script): ChatMsg[] => {
  const parts: Part[] = []
  for (const b of script.open) {
    if ('say' in b) parts.push({ type: 'text', text: b.say })
    else if ('tool' in b) parts.push({ type: 'tool', id: newId('t'), name: b.tool, args: b.args })
  }
  return parts.length ? [{ id: newId('m'), role: 'assistant', parts }] : []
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

  const play = useCallback(
    async (beats: Beat[]) => {
      const mine = ++turn.current
      const id = newId('m')
      let made = false
      setRunning(true)
      const sleep = (ms: number) => new Promise<void>((r) => (ms > 0 ? window.setTimeout(r, ms) : r()))
      for (const b of beats) {
        const isWait = 'wait' in b
        if (!isWait) setTyping(true)
        await sleep(typingFor(b, pace))
        if (mine !== turn.current) return
        if (isWait) continue
        setTyping(false)
        const part: Part = 'say' in b ? { type: 'text', text: b.say } : { type: 'tool', id: newId('t'), name: b.tool, args: b.args }
        const cur = live.current
        commit(made ? cur.map((m) => (m.id === id ? { ...m, parts: [...m.parts, part] } : m)) : [...cur, { id, role: 'assistant', parts: [part] }])
        made = true
      }
      setTyping(false)
      setRunning(false)
    },
    [commit, pace]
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
      void reply({ kind: 'answer', tool: h.name as ToolName, id: String(h.args.id ?? h.id), value })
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
    setRunning(false)
    setTyping(false)
    commit(opening(script))
  }, [commit, script])

  const runtime = useExternalStoreRuntime<ChatMsg>({
    messages: msgs,
    isRunning: running,
    convertMessage: toThreadMessage,
    suggestions: script.suggestions?.(msgs) ?? [],
    adapters: { attachments },
    onNew: async (m) => {
      const { text, files } = fromAppend(m)
      commit([...live.current, { id: newId('m'), role: 'user', parts: [{ type: 'text', text }], files: files.length ? files : undefined }])
      await reply({ kind: 'text', text, files })
    },
    onEdit: async (m) => {
      const { text, files } = fromAppend(m)
      const at = m.parentId ? live.current.findIndex((x) => x.id === m.parentId) + 1 : 0
      commit([...live.current.slice(0, at), { id: newId('m'), role: 'user', parts: [{ type: 'text', text }], files: files.length ? files : undefined }])
      await reply({ kind: 'text', text, files })
    },
    onReload: async (parentId) => {
      const at = parentId ? live.current.findIndex((x) => x.id === parentId) + 1 : 0
      const input = inputBefore(live.current, at)
      commit(live.current.slice(0, at))
      if (input) await reply(input)
    },
    onCancel: async () => {
      turn.current++
      setRunning(false)
      setTyping(false)
    },
    onAddToolResult: (o: AddToolResultOptions) => resolve(o.toolCallId, o.result)
  })

  const ctl = useMemo<ChatController>(() => ({ msgs, running, typing, ask: open && !running ? open.spec : null, answer, resolve, play, restart, pace }), [msgs, running, typing, open, answer, resolve, play, restart, pace])

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Ctx.Provider value={ctl}>{children}</Ctx.Provider>
    </AssistantRuntimeProvider>
  )
}
