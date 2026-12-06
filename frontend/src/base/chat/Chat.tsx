'use client'
/*
 * The conversation, on assistant-ui's primitives, in Plux's look: the agent sidebar's bubbles (Plux's replies are its
 * words alone, no face beside them; the mascot lives in the screen's header), matte card
 * stock for cards and the composer, glass only on what you press (.pill), Allo throughout. The composer is the one
 * moving part: when Plux asks something, it becomes a form (Ask.tsx) and goes back once answered (MOTION.md).
 *
 *   <ChatProvider script={…}>
 *     <ChatThread placeholder="Reply to Plux" empty="Ask about anything on the page." />
 *   </ChatProvider>
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { ActionBarPrimitive, AttachmentPrimitive, ComposerPrimitive, MessagePrimitive, QueueItemPrimitive, SuggestionPrimitive, ThreadPrimitive, useAuiState, useThreadViewport, useThreadViewportStore } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassSwap } from '@/base/glass/glass-layer'
import { GlassButton, GlassDialog, GlassDialogClose, GlassDialogContent, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle } from '@/base/glass'
import { AskBody, type Foot } from './Ask'
import { splitCitations } from './parts/words'
import { TOOL_CARDS } from './cards'
import { PART_CARDS } from './parts/ToolCards'
import { Cite } from './parts/Cite'
import { RichText, isRich } from './parts/RichText'
import type { Source } from './parts/types'
import { ToolCall, ToolGroup } from './tools'
import { STREAM_MS, STREAM_WORDS, useChat, useChatMaybe } from './runtime'
import type { AskSpec } from './types'
import { arrivedWords, elapsedWords, keyGesture, shouldReattach, waitStage, type Gesture, type Seen } from './wait'
import './chat.css'

const reducedMotion = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** MOTION.md: the dock's surface resizes in MORPH_MS; the old body is gone in OUT_MS; the new one rises in after. */
export const MORPH_MS = 380
export const OUT_MS = 140

/** `files={false}` drops the add-a-file key and its note, for a room where the student only talks or types (an interview). */
export function ChatThread({ placeholder = 'Reply to Plux', empty, className, files = true }: { placeholder?: string; empty?: ReactNode; className?: string; files?: boolean }) {
  return (
    <ThreadPrimitive.Root className={cx('cht', className)}>
      <ThreadPrimitive.Viewport className="cht-log" aria-label="Conversation with Plux">
        <ThreadPrimitive.Empty>{empty && <p className="cht-empty">{empty}</p>}</ThreadPrimitive.Empty>
        <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage, UserEditComposer: EditComposer }} />
        <Typing />
        <LineBand />
        <JumpToLatest />
      </ThreadPrimitive.Viewport>
      <div className="cht-foot-area">
        <Suggestions />
        <Dock placeholder={placeholder} files={files} />
      </div>
    </ThreadPrimitive.Root>
  )
}

/**
 * The reader's own gestures decide when they have left the end (assistant-ui stops following on any upward scroll).
 * Coming back is by position: a reader scrolling down who comes within one line of the end is followed again
 * (wait.ts). A `scroll` event only measures; it never says who moved the page.
 */
export function LineBand() {
  const el = useThreadViewport((s) => s.element.viewport)
  const store = useThreadViewportStore()
  useEffect(() => {
    if (!el) return
    let gesture: Gesture = null
    let lastY: number | null = null
    let lastTop = el.scrollTop
    let dragging = false
    const wheel = (e: WheelEvent) => (gesture = e.deltaY < 0 ? 'up' : e.deltaY > 0 ? 'down' : gesture)
    const touchstart = (e: TouchEvent) => (lastY = e.touches[0]?.clientY ?? null)
    const touchmove = (e: TouchEvent) => {
      const y = e.touches[0]?.clientY ?? null
      if (y !== null && lastY !== null && y !== lastY) gesture = y > lastY ? 'up' : 'down'
      lastY = y
    }
    const keydown = (e: KeyboardEvent) => {
      if ((e.target as Element | null)?.closest?.('input, textarea, select, [contenteditable]')) return
      gesture = keyGesture(e.key, e.shiftKey) ?? gesture
    }
    /* The scrollbar: a press on the viewport itself, its direction read off the scroll that follows. */
    const pointerdown = (e: PointerEvent) => (dragging = e.target === el)
    const pointerup = () => (dragging = false)
    const scroll = () => {
      const top = el.scrollTop
      if (dragging && top !== lastTop) gesture = top > lastTop ? 'down' : 'up'
      lastTop = top
      const s = store.getState()
      if (s.isAtBottom) return
      if (shouldReattach(el.scrollHeight - top - el.clientHeight, gesture)) {
        gesture = null
        s.scrollToBottom({ behavior: 'instant' })
      }
    }
    el.addEventListener('wheel', wheel, { passive: true })
    el.addEventListener('touchstart', touchstart, { passive: true })
    el.addEventListener('touchmove', touchmove, { passive: true })
    el.addEventListener('keydown', keydown)
    el.addEventListener('pointerdown', pointerdown)
    addEventListener('pointerup', pointerup)
    el.addEventListener('scroll', scroll, { passive: true })
    return () => {
      el.removeEventListener('wheel', wheel)
      el.removeEventListener('touchstart', touchstart)
      el.removeEventListener('touchmove', touchmove)
      el.removeEventListener('keydown', keydown)
      el.removeEventListener('pointerdown', pointerdown)
      removeEventListener('pointerup', pointerup)
      el.removeEventListener('scroll', scroll)
    }
  }, [el, store])
  return null
}

/**
 * Jump to latest: only when something arrived below the reader since they left the end, just above the composer,
 * saying what arrived ("Plux is still writing", "New message"), never a bare arrow. It rides on a zero-height sticky
 * rail, so it never changes what counts as the bottom.
 */
export function JumpToLatest() {
  const atBottom = useThreadViewport((s) => s.isAtBottom)
  const toBottom = useThreadViewport((s) => s.scrollToBottom)
  const count = useAuiState((s) => s.thread.messages.length)
  const last = useAuiState((s) => s.thread.messages.at(-1)?.content.reduce((n, p) => n + (p.type === 'text' ? p.text.length : 1), 0) ?? 0)
  const writing = useAuiState((s) => s.thread.isRunning)
  const [left, setLeft] = useState<Seen | null>(null)
  useEffect(() => setLeft(atBottom ? null : (l) => l ?? { count, last }), [atBottom]) // eslint-disable-line react-hooks/exhaustive-deps
  const words = left && !atBottom ? arrivedWords(left, { count, last, writing }) : null
  return (
    <span className="cht-jump-rail">
      {words && (
        <button type="button" className="pill small cht-jump" onClick={() => toBottom({ behavior: 'instant' })}>
          <span>{words}</span>
          <Icon name="arrow" size={12} className="cht-jump-ic" />
        </button>
      )}
    </span>
  )
}

/** Time since `on` turned true (ms), read off `performance.now()`; the interval only decides how often the clock is looked at. */
function useWaited(on: boolean) {
  const [ms, setMs] = useState(0)
  useEffect(() => {
    setMs(0)
    if (!on) return
    const t0 = performance.now()
    const id = window.setInterval(() => setMs(performance.now() - t0), 250)
    return () => window.clearInterval(id)
  }, [on])
  return ms
}

/**
 * Plux's dots, while it is about to say something. No face: Plux's replies are its words alone (the mascot lives in
 * the screen's header, never beside each message). Named for assistive tech. Nothing for the first 400 ms (a quick
 * beat needs no loader); past 4 s the dots name the step and show the time it has taken. Reduced motion stills the
 * dots; the time keeps running, because it is information.
 */
export function TypingDots({ show = true, step = 'Writing' }: { show?: boolean; step?: string }) {
  const ms = useWaited(show)
  const stage = show ? waitStage(ms) : 'none'
  if (stage === 'none') return null
  return (
    <div className="cht-msg cht-a cht-typing" role="status" aria-label={`Plux is ${step.toLowerCase()}`}>
      <span className="cht-dots" aria-hidden="true">
        <i />
        <i />
        <i />
      </span>
      {stage === 'elapsed' && (
        <span className="cht-waited" aria-hidden="true">
          {step} · {elapsedWords(ms)}
        </span>
      )}
    </div>
  )
}

function Typing() {
  const { typing } = useChat()
  return <TypingDots show={typing} />
}

/** The student's side of a message pair: their words in a bubble, the time and Edit under it on hover. */
export function UserMessage() {
  return (
    <MessagePrimitive.Root className="cht-msg cht-u">
      <MessagePrimitive.Attachments components={{ Attachment: FileChip }} />
      <div className="cht-bubble">
        <MessagePrimitive.Parts components={{ Text: TextPart }} />
      </div>
      {/* Beside the bubble, not under it: it fades in on hover and takes no room, so nothing moves. */}
      <ActionBarPrimitive.Root className="cht-acts cht-acts-side" hideWhenRunning autohide="never">
        <MessageTime />
        <ActionBarPrimitive.Edit className="cht-act" aria-label="Edit">
          <Icon name="pen" size={14} />
          <span>Edit</span>
        </ActionBarPrimitive.Edit>
      </ActionBarPrimitive.Root>
    </MessagePrimitive.Root>
  )
}

/**
 * Plux's side of a message pair: its words, streamed, then the cards and tool calls it used, then the action bar
 * (copy, again, helpful / not right, the time). No mascot face beside it.
 */
const CARDS = { ...TOOL_CARDS, ...PART_CARDS }
const NO_SOURCES: Source[] = []

export function AssistantMessage() {
  return (
    <MessagePrimitive.Root className="cht-msg cht-a">
      <div className="cht-a-body">
        <MessagePrimitive.Parts components={{ Text: SaidPart, tools: { by_name: CARDS, Fallback: ToolCall }, ToolGroup }} />
        <ReplyActions />
      </div>
    </MessagePrimitive.Root>
  )
}

/** The reply's action bar. Not right opens the feedback dialog, so the student can say what was off. */
export function ReplyActions() {
  const [asking, setAsking] = useState(false)
  const id = useAuiState((s) => s.message.id)
  const last = useAuiState((s) => s.message.isLast)
  const can = useAuiState((s) => s.thread.capabilities)
  const slot = useRef<HTMLSpanElement>(null)
  const [called, setCalled] = useState(false)
  /* Hover never shows the bar: it sits under the newest reply once that reply is done, and an earlier reply calls it
     up with a right-click, floating over the gap below so nothing moves. Esc or a click elsewhere puts it away. */
  useEffect(() => {
    const msg = slot.current?.closest('.cht-msg')
    if (!msg || last) return setCalled(false)
    const open = (e: Event) => {
      if (window.getSelection()?.toString()) return
      e.preventDefault()
      setCalled(true)
    }
    msg.addEventListener('contextmenu', open)
    return () => msg.removeEventListener('contextmenu', open)
  }, [last])
  useEffect(() => {
    if (!called) return
    const away = (e: Event) => !slot.current?.contains(e.target as Node) && setCalled(false)
    const key = (e: KeyboardEvent) => e.key === 'Escape' && setCalled(false)
    document.addEventListener('pointerdown', away, true)
    document.addEventListener('keydown', key)
    return () => (document.removeEventListener('pointerdown', away, true), document.removeEventListener('keydown', key))
  }, [called])
  if (!last && !called && !asking) return <span ref={slot} className="cht-acts-slot" hidden />
  return (
    <span ref={slot} className={cx('cht-acts-slot', { float: !last })}>
      <ActionBarPrimitive.Root className="cht-acts" hideWhenRunning autohide="never">
        <ActionBarPrimitive.Copy className="cht-act" aria-label="Copy">
          <CopyLabel />
        </ActionBarPrimitive.Copy>
        {can.reload && (
          <ActionBarPrimitive.Reload className="cht-act" aria-label="Try again">
            <Icon name="cycle" size={14} />
            <span>Again</span>
          </ActionBarPrimitive.Reload>
        )}
        {can.feedback && (
          <>
        <ActionBarPrimitive.FeedbackPositive className="cht-act cht-rate" aria-label="Helpful">
          <Icon name="check" size={14} />
          <span>Helpful</span>
        </ActionBarPrimitive.FeedbackPositive>
        <ActionBarPrimitive.FeedbackNegative className="cht-act cht-rate" aria-label="Not right" onClick={() => setAsking(true)}>
          <Icon name="flag" size={14} />
          <span>Not right</span>
        </ActionBarPrimitive.FeedbackNegative>
          </>
        )}
        <MessageTime />
      </ActionBarPrimitive.Root>
      <FeedbackDialog messageId={id} open={asking} onOpenChange={setAsking} />
    </span>
  )
}

const REASONS = ['Wrong', 'Not what I asked', 'Too long', 'Hard to follow', 'Not about my course']

/** What was off about a reply: a few reasons to tap and a line to type. Sent with the reply's feedback; nothing leaves the device. */
export function FeedbackDialog({ messageId, open, onOpenChange }: { messageId: string; open: boolean; onOpenChange: (o: boolean) => void }) {
  const rate = useChatMaybe()?.rate ?? (() => {})
  const [picked, setPicked] = useState<string[]>([])
  const [note, setNote] = useState('')
  useEffect(() => {
    if (!open) return
    setPicked([])
    setNote('')
  }, [open])
  const flip = (r: string) => setPicked((p) => (p.includes(r) ? p.filter((x) => x !== r) : [...p, r]))
  return (
    <GlassDialog open={open} onOpenChange={onOpenChange}>
      <GlassDialogContent className="cht-fb">
        <GlassDialogTitle>What was off?</GlassDialogTitle>
        <GlassDialogDescription>Plux reads this to answer better next time.</GlassDialogDescription>
        <div className="cht-chips cht-fb-reasons" role="group" aria-label="Reasons">
          {REASONS.map((r) => (
            <button key={r} type="button" className={cx('pill small', { ghosted: !picked.includes(r) })} aria-pressed={picked.includes(r)} onClick={() => flip(r)}>
              {r}
            </button>
          ))}
        </div>
        <label className="cht-label" htmlFor={`cht-fb-${messageId}`}>
          Anything else
        </label>
        <textarea id={`cht-fb-${messageId}`} className="cht-fb-note" rows={3} value={note} placeholder="What should it have said?" onChange={(e) => setNote(e.target.value)} />
        <GlassDialogFooter>
          <GlassDialogClose>Cancel</GlassDialogClose>
          <GlassDialogClose variant="solid" onClick={() => rate(messageId, { type: 'negative', reasons: picked, comment: note.trim() || undefined })}>
            Send
          </GlassDialogClose>
        </GlassDialogFooter>
      </GlassDialogContent>
    </GlassDialog>
  )
}

const clock = new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit' })

/** When the message was sent, as the clock read ("3:08 pm"); the full date on hover. Nothing if the message has no time. */
export function MessageTime() {
  const at = useAuiState((s) => s.message.createdAt)
  if (!at) return null
  const d = new Date(at)
  return (
    <time className="cht-time" dateTime={d.toISOString()} title={d.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}>
      {clock.format(d).toLowerCase()}
    </time>
  )
}

/** "Copy" becomes "Copied" by the glass letter swap, and back. */
function CopyLabel() {
  const copied = useAuiState((s) => s.message.isCopied)
  return (
    <>
      <Icon name={copied ? 'check' : 'notes'} size={14} />
      <span>
        <GlassSwap>{copied ? 'Copied' : 'Copy'}</GlassSwap>
      </span>
    </>
  )
}

function TextPart({ text }: { text: string }) {
  return <p className="cht-text">{text}</p>
}

/** SaidPart, read from assistant-ui: the message streaming now gets the caret. */
function SaidPart({ text }: { text: string }) {
  const id = useAuiState((s) => s.message.id)
  const streaming = useChatMaybe()?.streaming
  /* The reply's sources (runtime.tsx puts them on the message): its `[n]` markers draw as citations. */
  const sources = useAuiState((s) => (s.message.metadata?.custom?.sources as Source[] | undefined) ?? NO_SOURCES)
  return <StreamingText text={text} live={streaming === id} cite={sources.length ? (ns) => ns.map((n) => <Cite key={n} n={n} source={sources.find((s) => s.n === n)} />) : undefined} />
}

/**
 * Plux's words for a screen whose store hands over each line whole (the onboarding): the line streams in on the
 * client, a few words at a time, the first time it shows.
 */
export function RevealedPart({ text }: { text: string }) {
  return <StreamingText text={text} reveal />
}

/**
 * Streaming text. Plux's words arrive as they're written: each new word comes out of a soft blur where it lands, the
 * words already there stay put, and a caret sits at the end while the line is still coming. A line that arrives whole
 * staggers its words in instead (22 ms apart, capped). Screen readers get the line whole, once.
 *
 * With `cite`, the `[n]` markers in the text draw as citations among the words (each lands with the word before it).
 * Screen readers then get the line without the numbers, and each citation by its name.
 */
export function StreamingText({ text, live = false, reveal = false, className, cite }: { text: string; live?: boolean; reveal?: boolean; className?: string; cite?: (ns: number[]) => ReactNode }) {
  type Tok = { w: string } | { cite: number[] }
  const pieces = cite ? splitCitations(text) : [{ text }]
  const isSpace = (t: Tok) => 'w' in t && /^\s+$/.test(t.w)
  /* A citation hugs the word before it: the space between them goes. */
  const tokens: Tok[] = pieces
    .flatMap((p): Tok[] => ('text' in p ? p.text.split(/(\s+)/).filter(Boolean).map((w) => ({ w })) : [p]))
    .filter((t, i, all) => !(isSpace(t) && all[i + 1] && 'cite' in all[i + 1]!))
  const total = tokens.filter((t) => 'w' in t && !isSpace(t)).length
  /* `reveal`: the whole line is here, but it streams in on the client, STREAM_WORDS words every STREAM_MS. */
  const [upTo, setUpTo] = useState(() => (reveal && !reducedMotion() ? Math.min(STREAM_WORDS, total) : Infinity))
  useEffect(() => {
    if (upTo >= total) return
    const t = window.setTimeout(() => setUpTo((n) => n + STREAM_WORDS), STREAM_MS)
    return () => window.clearTimeout(t)
  }, [upTo, total])
  const revealing = upTo < total
  let seen = 0
  const shown = tokens.filter((t) => ('cite' in t ? seen > 0 && seen <= upTo : isSpace(t) ? seen < upTo : ++seen <= upTo))
  /* Words in the first render stagger in; words that stream in later land at once, as they arrive. */
  const first = useRef<number | null>(null)
  if (first.current === null) first.current = shown.length
  const plain = pieces.map((p) => ('text' in p ? p.text : '')).join('').replace(/\s+([.,;:])/g, '$1')
  /* a reply with lines, lists, bold or code keeps its shape: paragraphs and lists, not one run of words */
  if (!cite && isRich(text)) return <RichText text={text} className={className} live={live || revealing} />
  const Line = cite ? 'div' : 'p'
  let n = 0
  return (
    <Line className={cx('cht-text cht-said', className, { live: live || revealing, 'cht-cited': !!cite })}>
      <span className="tw:sr-only">{plain}</span>
      {shown.map((t, i) => {
        const w = { '--w': i < first.current! ? n++ : 0 } as CSSProperties
        if ('cite' in t)
          return (
            <span key={i} className="cht-cites" style={w}>
              {cite!(t.cite)}
            </span>
          )
        return isSpace(t) ? (
          t.w
        ) : (
          <span key={i} aria-hidden="true" style={w}>
            {t.w}
          </span>
        )
      })}
      {(live || revealing) && <i className="cht-caret-live" aria-hidden="true" />}
    </Line>
  )
}

/** A file on a sent message. */
function FileChip() {
  return <FileBody removable={false} />
}

/** A file in the composer, with Remove. */
function ComposerFile() {
  return <FileBody removable />
}

function FileBody({ removable }: { removable: boolean }) {
  const kind = useAuiState((s) => s.attachment.type)
  return (
    <AttachmentPrimitive.Root className="cht-file">
      <Icon name={kind === 'image' ? 'camera' : 'notes'} size={16} />
      <span className="cht-file-name">
        <AttachmentPrimitive.Name />
      </span>
      {removable && (
        <AttachmentPrimitive.Remove className="cht-file-x" aria-label="Remove file">
          <Icon name="close" size={12} />
        </AttachmentPrimitive.Remove>
      )}
    </AttachmentPrimitive.Root>
  )
}

function Suggestions() {
  const { ask, running } = useChat()
  if (ask || running) return null
  return (
    <div className="cht-suggest">
      <ThreadPrimitive.Suggestions components={{ Suggestion: SuggestionChip }} />
    </div>
  )
}

function SuggestionChip() {
  return (
    <SuggestionPrimitive.Trigger send className="pill small cht-suggestion">
      <SuggestionPrimitive.Title />
    </SuggestionPrimitive.Trigger>
  )
}

export function EditComposer() {
  return (
    <ComposerPrimitive.Root className="cht-msg cht-u cht-edit">
      <label className="mv-sr" htmlFor="cht-edit-input">
        Edit your message
      </label>
      <ComposerPrimitive.Input id="cht-edit-input" className="cht-edit-input" autoFocus />
      <div className="cht-edit-acts">
        <ComposerPrimitive.Cancel className="pill small ghosted">Cancel</ComposerPrimitive.Cancel>
        <ComposerPrimitive.Send className="pill small accent">Send</ComposerPrimitive.Send>
      </div>
    </ComposerPrimitive.Root>
  )
}

/* ---------- The dock: one surface that is the composer, or the form Plux asked for ---------- */

/** What is leaving the dock: the composer, or the form that was just answered, with its foot as it last stood. */
type Leaving = { key: string; spec: AskSpec | null; foot: Foot | null }

const noop = () => {}

/**
 * The composer and the forms share one matte surface. When Plux asks, the surface resizes to the form (MORPH_MS,
 * ease-settle) while the composer's body leaves (OUT_MS, a blur, no travel) and the form's rows rise in behind it; the
 * page leans in towards the dock and a ripple runs out of it (glass-gather), the glass kit's own arrival. Answered, it
 * goes back the same way. Reduced motion: a cross-fade, no resize, no ripple.
 */
function Dock({ placeholder, files }: { placeholder: string; files: boolean }) {
  const { ask, answer } = useChat()
  const key = ask ? ask.id : 'compose'
  const surface = useRef<HTMLDivElement>(null)
  const last = useRef<{ key: string; h: number } | null>(null)
  const [foot, setFoot] = useState<Foot | null>(null)
  const go = useRef<() => void>(noop)

  const onFoot = useCallback((f: Foot) => {
    go.current = f.go
    setFoot((p) => (p && p.label === f.label && p.ready === f.ready && p.hint === f.hint && p.keys === f.keys ? p : f))
  }, [])

  /* The layer that was live a moment ago stays OUT_MS, still drawn as it was, so it can fade where it stood. */
  const [shown, setShown] = useState<{ key: string; spec: AskSpec | null }>({ key, spec: ask })
  const [leaving, setLeaving] = useState<Leaving | null>(null)
  if (shown.key !== key) {
    setLeaving({ key: shown.key, spec: shown.spec, foot })
    setShown({ key, spec: ask })
    setFoot(null)
  }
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
    if (!was || was.key === key || reducedMotion()) return
    if (Math.abs(was.h - h) > 1) el.animate([{ height: `${was.h}px` }, { height: `${h}px` }], { duration: MORPH_MS, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
  }, [key])
  /* Keep the height current as a form grows (a search filtering, a step with more rows), so the next morph starts true. */
  useEffect(() => {
    const el = surface.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => {
      const live = el.querySelector<HTMLElement>('.cht-layer:not(.leaving)')
      if (last.current && live) last.current.h = live.offsetHeight
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const draw = (spec: AskSpec | null, f: Foot | null, out: boolean) =>
    spec ? <AskLayer spec={spec} onFoot={out ? noop : onFoot} onAnswer={out ? noop : answer} foot={f} go={out ? noop : () => go.current()} /> : <Compose placeholder={placeholder} files={files} />

  return (
    <div ref={surface} className={cx('cht-dock', { asking: !!ask })} data-kind={ask?.kind ?? 'compose'}>
      {leaving && (
        <div key={leaving.key} className="cht-layer leaving" inert aria-hidden="true">
          {draw(leaving.spec, leaving.foot, true)}
        </div>
      )}
      <div key={key} className="cht-layer">
        {draw(ask, foot, false)}
      </div>
    </div>
  )
}

function Compose({ placeholder, files }: { placeholder: string; files: boolean }) {
  return (
    <ComposerPrimitive.Root className="cht-compose">
      <MessageQueue />
      {files && <ComposerPrimitive.Attachments components={{ Attachment: ComposerFile }} />}
      <label className="mv-sr" htmlFor="cht-input">
        {placeholder}
      </label>
      <ComposerPrimitive.Input id="cht-input" className="cht-input-text" placeholder={placeholder} rows={1} autoFocus={false} />
      <div className="cht-bar">
        {files && (
          <ComposerPrimitive.AddAttachment className="cht-icon" aria-label="Add a file" data-tip="Add a file">
            <Icon name="plus" size={18} />
          </ComposerPrimitive.AddAttachment>
        )}
        {files ? <ComposerNote /> : <span className="cht-bar-note" />}
        <SendKey />
      </div>
    </ComposerPrimitive.Root>
  )
}

function ComposerNote() {
  const { running } = useChat()
  return <span className="cht-bar-note">{running ? '' : 'Files stay on this device'}</span>
}

/**
 * The composer's key: the design system's tinted GlassButton, round, in the primary colour. While Plux is mid-turn
 * and the composer is empty it is Stop; with words in it, it still sends, into the queue.
 */
export function SendKey({ disabled, stop = true }: { disabled?: boolean; stop?: boolean }) {
  const running = useAuiState((s) => s.thread.isRunning)
  const empty = useAuiState((s) => s.composer.isEmpty)
  if (stop && running && empty)
    return (
      <ComposerPrimitive.Cancel asChild>
        <GlassButton material="tinted" size="sm" className="cht-key cht-key-round" aria-label="Stop" icon={<Icon name="pause" size={16} />} />
      </ComposerPrimitive.Cancel>
    )
  return (
    <ComposerPrimitive.Send asChild disabled={disabled}>
      <GlassButton material="tinted" size="sm" className="cht-key cht-key-round" aria-label={running ? 'Queue' : 'Send'} icon={<Icon name="send" size={16} />} />
    </ComposerPrimitive.Send>
  )
}

/**
 * The message queue (assistant-ui's own): what the student sent while Plux was mid-turn, waiting in order above the
 * input. Each one can go next or be taken back.
 */
export function MessageQueue() {
  return (
    <ComposerPrimitive.Queue>
      {() => (
        <div className="cht-queued">
          <Icon name="clock" size={13} className="cht-queued-icon" />
          <span className="cht-queued-text">
            <QueueItemPrimitive.Text />
          </span>
          <QueueItemPrimitive.Steer className="cht-act" aria-label="Send next">
            <span>Next</span>
          </QueueItemPrimitive.Steer>
          <QueueItemPrimitive.Remove className="cht-file-x" aria-label="Take back">
            <Icon name="close" size={12} />
          </QueueItemPrimitive.Remove>
        </div>
      )}
    </ComposerPrimitive.Queue>
  )
}

function AskLayer({ spec, onFoot, onAnswer, foot, go }: { spec: AskSpec; onFoot: (f: Foot) => void; onAnswer: (a: import('./types').Answer) => void; foot: Foot | null; go: () => void }) {
  /* Esc skips a form that can be skipped. */
  useEffect(() => {
    if (!spec.skip) return
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onAnswer({ skipped: true })
    addEventListener('keydown', k)
    return () => removeEventListener('keydown', k)
  }, [spec.skip, onAnswer])
  return (
    <div className="cht-ask-wrap" role="group" aria-label={`Plux asks: ${spec.title}`}>
      <AskBody spec={spec} onFoot={onFoot} onAnswer={onAnswer} />
      <div className="cht-bar">
        {foot?.keys ? (
          <span className="cht-keys" aria-hidden="true">
            <kbd>↑</kbd>
            <kbd>↓</kbd> to move
          </span>
        ) : (
          <span className="cht-bar-note">{foot?.hint}</span>
        )}
        {spec.skip && (
          <button type="button" className="pill small ghosted" onClick={() => onAnswer({ skipped: true })}>
            Skip
          </button>
        )}
        <GlassButton material="tinted" size="sm" className="cht-key" disabled={!foot?.ready} onClick={go}>
          {foot?.label ?? 'Send'}
        </GlassButton>
      </div>
    </div>
  )
}
